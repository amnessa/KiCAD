// Digital protractor, step 1: show the rotation around X, Y and Z on the screen.
//
// Keep it still for about two seconds after power-on. Press ZERO to set all angles to 0.
#include <Arduino.h>
#include <U8g2lib.h>
#include <Wire.h>

#include "orientation.h"

// ---- Wiring (see build_notes.md)
const int PIN_SDA = 5;
const int PIN_SCL = 6;
const int PIN_ZERO = 3;  // button to GND: reads LOW while pressed

// ---- LSM6DS3 motion sensor. Addresses and values are from its datasheet.
const uint8_t IMU_ADDRESS = 0x6A;  // SA0 is connected to GND
const uint8_t REG_WHO_AM_I = 0x0F;
const uint8_t REG_CTRL1_XL = 0x10;
const uint8_t REG_CTRL2_G = 0x11;
const uint8_t REG_CTRL3_C = 0x12;
const uint8_t REG_STATUS = 0x1E;
const uint8_t REG_OUTX_L_G = 0x22;  // 6 gyroscope bytes, then 6 accelerometer bytes

const float G_PER_COUNT = 0.061f / 1000;  // accelerometer range +-2 g
const float DPS_PER_COUNT = 17.5f / 1000;  // gyroscope range +-500 degrees per second

// U8G2_R2 turns the picture by 180 degrees.
U8G2_SSD1306_72X40_ER_F_HW_I2C display(U8G2_R2, U8X8_PIN_NONE, PIN_SCL, PIN_SDA);

Orientation orientation;
Vec gyroOffset = {0, 0, 0};
Vec accel, gyro;
uint32_t lastSampleUs = 0;

// ------------------------------------------------------------------ screen
void showMessage(const char *line1, const char *line2) {
  display.clearBuffer();
  display.setFont(u8g2_font_7x13B_tf);
  display.drawStr(0, 16, line1);
  display.drawStr(0, 32, line2);
  display.sendBuffer();
}

// Shows tiny values as 0.0 instead of a flickering "-0.0".
float tidy(float angle) { return fabsf(angle) < 0.05f ? 0 : angle; }

void showAngles(const Vec &a) {
  const char names[] = {'X', 'Y', 'Z'};
  const float values[] = {a.x, a.y, a.z};
  display.clearBuffer();
  display.setFont(u8g2_font_7x13B_tf);
  for (int i = 0; i < 3; i++) {
    char text[16];
    snprintf(text, sizeof(text), "%c%7.1f\xB0", names[i], values[i]);  // \xB0 is the degree sign
    display.drawStr(4, 11 + 13 * i, text);
  }
  display.sendBuffer();
}

// ------------------------------------------------------------------ sensor
bool writeRegister(uint8_t reg, uint8_t value) {
  Wire.beginTransmission(IMU_ADDRESS);
  Wire.write(reg);
  Wire.write(value);
  return Wire.endTransmission() == 0;
}

bool readRegisters(uint8_t reg, uint8_t *data, size_t count) {
  Wire.beginTransmission(IMU_ADDRESS);
  Wire.write(reg);
  if (Wire.endTransmission(false) != 0) return false;
  if (Wire.requestFrom(IMU_ADDRESS, count) != count) return false;
  for (size_t i = 0; i < count; i++) data[i] = Wire.read();
  return true;
}

// Reads a new sample into accel (g) and gyro (degrees per second). False if there is none yet.
bool readSample() {
  uint8_t status;
  if (!readRegisters(REG_STATUS, &status, 1) || (status & 0x03) != 0x03) return false;
  uint8_t b[12];
  if (!readRegisters(REG_OUTX_L_G, b, sizeof(b))) return false;
  int16_t v[6];
  for (int i = 0; i < 6; i++) v[i] = int16_t(b[2 * i] | (b[2 * i + 1] << 8));
  gyro = {v[0] * DPS_PER_COUNT - gyroOffset.x, v[1] * DPS_PER_COUNT - gyroOffset.y,
          v[2] * DPS_PER_COUNT - gyroOffset.z};
  accel = {v[3] * G_PER_COUNT, v[4] * G_PER_COUNT, v[5] * G_PER_COUNT};
  return true;
}

// A gyroscope shows a small speed even when nothing moves. Average it for about 2 seconds, so it
// can be subtracted later. Returns false if the sensor moved or stopped answering.
bool measureGyroOffset() {
  const int SAMPLES = 200;
  const float MAX_MOVEMENT = 4;  // degrees per second, between the lowest and highest reading
  Vec sum = {0, 0, 0}, low = {1e9, 1e9, 1e9}, high = {-1e9, -1e9, -1e9};
  gyroOffset = {0, 0, 0};
  uint32_t start = millis();
  for (int n = 0; n < SAMPLES;) {
    if (millis() - start > 4000) return false;
    if (!readSample()) {
      delay(1);
      continue;
    }
    n++;
    sum = {sum.x + gyro.x, sum.y + gyro.y, sum.z + gyro.z};
    low = {min(low.x, gyro.x), min(low.y, gyro.y), min(low.z, gyro.z)};
    high = {max(high.x, gyro.x), max(high.y, gyro.y), max(high.z, gyro.z)};
  }
  Vec range = {high.x - low.x, high.y - low.y, high.z - low.z};
  Serial.printf("Movement while measuring: %.1f %.1f %.1f dps (limit %.1f)\n", range.x, range.y, range.z, MAX_MOVEMENT);
  if (range.x > MAX_MOVEMENT || range.y > MAX_MOVEMENT || range.z > MAX_MOVEMENT) return false;
  gyroOffset = {sum.x / SAMPLES, sum.y / SAMPLES, sum.z / SAMPLES};
  return true;
}

// Finds and starts the sensor. Keeps trying, so a loose wire can be fixed without a restart.
void startSensor() {
  while (true) {
    uint8_t id = 0;
    bool found = readRegisters(REG_WHO_AM_I, &id, 1);
    Serial.printf("IMU at 0x%02X: %s, ID 0x%02X\n", IMU_ADDRESS, found ? "found" : "NOT FOUND", id);
    if (found && writeRegister(REG_CTRL3_C, 0x44)      // don't mix old and new bytes in one reading
        && writeRegister(REG_CTRL1_XL, 0x40)           // accelerometer: 104 readings/s, +-2 g
        && writeRegister(REG_CTRL2_G, 0x44)) {         // gyroscope: 104 readings/s, +-500 dps
      showMessage("Hold", "still...");
      delay(300);  // the first readings after starting are not reliable
      if (measureGyroOffset()) break;
      Serial.println("It moved, trying again");
    } else {
      showMessage("No IMU", "check wire");
      delay(500);
    }
  }
  Serial.printf("Gyro offset: %.2f %.2f %.2f dps\n", gyroOffset.x, gyroOffset.y, gyroOffset.z);
  orientation.begin(accel);
  lastSampleUs = micros();
}

// ------------------------------------------------------------------ program
void setup() {
  Serial.begin(115200);
  pinMode(PIN_ZERO, INPUT_PULLUP);
  display.setBusClock(400000);
  display.begin();  // also starts the I2C bus (Wire), so don't call Wire.begin() here
  startSensor();
}

void loop() {
  if (readSample()) {
    uint32_t now = micros();
    orientation.update(gyro, accel, (now - lastSampleUs) / 1e6f);
    lastSampleUs = now;
  } else if (micros() - lastSampleUs > 500000) {
    startSensor();  // no data for half a second: a wire came loose
  }

  if (digitalRead(PIN_ZERO) == LOW) orientation.setZero();

  static uint32_t lastShownMs = 0;
  if (millis() - lastShownMs >= 100) {
    lastShownMs = millis();
    Vec a = orientation.angles();
    a = {tidy(a.x), tidy(a.y), tidy(a.z)};
    showAngles(a);
    Serial.printf("angle %7.1f %7.1f %7.1f | accel %6.3f %6.3f %6.3f g | gyro %6.1f %6.1f %6.1f dps | button %s\n",
                  a.x, a.y, a.z, accel.x, accel.y, accel.z, gyro.x, gyro.y, gyro.z,
                  digitalRead(PIN_ZERO) == LOW ? "pressed" : "-");
  }
}
