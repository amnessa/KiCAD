# Digital protractor: build notes

Last updated 2027-01-02. Wiring: `digital_protractor.kicad_sch` (PDF copy: `digital_protractor_wiring.pdf`). Box: `enclosure/`.

## Shopping list

Prices include 20 % KDV, no shipping. Checked 2026-12-30.

| Part | Shop | Price | Stock |
|---|---|---|---|
| ESP32-C3 0.42" OLED board (HW675) | [Direnc.net](https://www.direnc.net/esp32-c3-oled-wifi-bluetooth-board) | 369 TL | yes |
| same board | [Motorobit](https://www.motorobit.com/esp32-c3-042-oled-wifible-gelistirme-karti) | 485 TL | yes |
| same board | [Robo90](https://www.robo90.com/esp32-c3-042-inc-oled-modulu-wifi-bluetooth-esp32-gelistirme-karti) | 309 TL | **no** |
| LiPo 3.7 V 590 mAh, 5.2 x 30 x 40 mm | [Direnc.net](https://www.direnc.net/37v-590-mah-li-polymer-pil) | 236 TL | yes |
| LSM6DS3 module, 13 x 18 mm | [Motorobit](https://www.motorobit.com/lsm6ds3-ivmeolcer-ve-gyro-sensoru) | 167 TL | yes |
| TP4056 USB-C charger **with OUT+/OUT-** | [Motorobit](https://www.motorobit.com/tp4056-37v-sarj-devresi-korumali-mod-type-c) | 32 TL | yes |

Small parts, any shop: 3-pin slide switch with ears, 6x6 mm tact switch (total height 6 or 7 mm), 1N5819 diode, 4.7k 0603 resistor, 2x 100k, 1x 100 nF, 8 magnets 6 x 3 mm, thin wire.

Screws: M2 socket head. 4x M2x8 for the lid (6 to 10 mm also fits), 2x M2x6 for the IMU (5 mm also fits, longer does not), with M2 washers if you have them.

Parts chosen on 2027-01-02:

| Ref | Part | Notes | Status |
|---|---|---|---|
| D1 | 1N5819 | the stripe goes to V5. **Fit it before the battery is connected** | have it |
| SW1 | slide switch with ears | body 10.66 x 5.90 x 5.6 mm, 19.7 mm over the ears. Goes in from outside, ears glued to the wall | have it |
| SW2 | 6x6 tact switch | goes in from inside | have it |
| R1, R2 | 100k | any equal pair from 10k to 220k works. Only for the battery level | **missing**, IO0 stays unconnected |
| C1 | 100 nF | 10 nF to 1 uF ceramic. Only for the battery level | add together with R1, R2 |

## Wiring

| From | To |
|---|---|
| Battery + / - | charger B+ / B- |
| Charger OUT+ | slide switch, middle pin |
| Slide switch, outer pin | 1N5819 anode (side without the stripe) |
| 1N5819 cathode (stripe) | ESP32 V5 |
| Charger OUT- | ESP32 GD |
| ESP32 V3 | IMU VIN and IMU CS |
| ESP32 GD | IMU GND and IMU SA0 |
| ESP32 6 | IMU SCL |
| ESP32 5 | IMU SDA |
| ESP32 3 | tact switch, other side to GD |
| ESP32 0 | battery sense: 100k to the switch output, 100k and 100 nF to GD (optional) |

## Before soldering

- [x] **USB test** (2027-01-02): V5 = 5.15 V with only USB connected, so the diode D1 is **required**.
- [ ] **Low-battery test:** unplug USB, feed V5 straight from the bench supply (4.2 V, 300 mA limit) and go down slowly. Note the voltage where the display or the board stops, then add about 0.3 V for D1: that is the lowest usable battery voltage. If it is above about 3.6 V, much of the battery stays unused and the power wiring should change.
- [x] **Charge current** (2027-01-02): the charger was replaced with a new board, and its R3 (about 1.2k, sets 1 A) was changed to a 1/4 W 10k. That gives about 130 mA, so a full charge takes roughly 5 to 6 hours. A spare charger board needs the same change before it is used.
- [ ] **Battery polarity:** check with a multimeter. The charger has no reverse protection you can rely on.

## Printing

1. Measure the parts and correct PARAMETERS in `enclosure/build_enclosure.py`. From photos or typical sizes, so check these: charger width 17.5 mm, IMU hole positions, display position, USB-C height.
2. Fit test printed 2027-01-02: the modules fit. The charger measured 26.8 mm in a 27.7 mm pocket, so its lower fence moved up 0.5 mm. That leaves about 0.4 mm. The board positions have not changed since.
3. Print `protractor_body.stl` and `protractor_lid.stl` as they are oriented, without supports. If an M2 screw turns too hard, clear the hole with a 1.6 mm drill.

Rebuild after a change: run `build_enclosure.py` as a macro in FreeCAD, or `freecadcmd build_enclosure.py`.

## Assembly

1. Sand the bottom and left faces on flat glass, then glue in the magnets slightly below the surface.
2. Solder wires to the back of the boards. No pin headers: they don't fit.
3. Tilt each board in, USB end first, and lower it onto the ledges. Fix with a little hot glue.
4. Screw down the IMU, chip side towards the lid, so you see the chip and "LSM 6DS3" while the box is open. With the USB ports at the top, VIN is at the top right and the two screw holes are at the bottom.
5. Glue in the button from inside; a rib on the lid supports it from behind. Push the slide switch in from outside and glue the ears to the wall. **Thread its wires through the slot before soldering their second end**: with both ends soldered, the switch can no longer be fitted. Keep thin glue away from the slider.
6. Tape the battery into the lid frame, then close with four screws. Don't pinch the wires.

## For the firmware

- PlatformIO board: `esp32-c3-devkitm-1`, with `board_build.flash_mode = dio` and the two USB CDC flags (`ARDUINO_USB_MODE=1`, `ARDUINO_USB_CDC_ON_BOOT=1`), otherwise Serial stays silent.
- I2C on IO5 (SDA) and IO6 (SCL): OLED 0x3C, IMU 0x6A.
- OLED: 72x40, SSD1306 type. USB is at the top of the box, so the picture needs a 180 degree rotation (U8g2: `U8G2_R2`).
- IMU axes in the box, seen from the front: +X left, +Y up, +Z to the lid. Standing on its bottom, it should read about +1 g on Y.
- ZERO button on IO3, internal pull-up, pressed = LOW. Battery on IO0, half voltage.
- Don't call `Wire.begin()` before `display.begin()`: U8g2 then takes over the two I2C pins and the program hangs. `display.begin()` starts the bus itself.

State on 2027-01-02: `firmware/` shows the rotation around X, Y and Z since power-on or the last ZERO press. Screen (0x3C) and IMU (0x6A, ID 0x69) answer. At rest the angles stayed within 0.2 degrees for 38 s.

Still to do: calibrate the accelerometer. At rest it read 0.947 g in one position and 1.017 g in another, which can mean an error of a few degrees.
