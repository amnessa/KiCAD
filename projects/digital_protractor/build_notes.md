# Digital protractor: build notes

Last updated 2026-12-30. Wiring: `digital_protractor.kicad_sch` (PDF copy: `digital_protractor_wiring.pdf`). Box: `enclosure/`.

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

Small parts, any shop: SS12D00 slide switch, 6x6 mm tact switch (total height 6 or 7 mm), SS14 diode, 4.7k 0603 resistor, 2x 100k, 1x 100 nF, 8 magnets 6 x 3 mm, 4x M2.5x8 countersunk screws, 2x M2.5x6 screws, thin wire.

## Wiring

| From | To |
|---|---|
| Battery + / - | charger B+ / B- |
| Charger OUT+ | slide switch, middle pin |
| Slide switch, outer pin | SS14 anode (side without the stripe) |
| SS14 cathode (stripe) | ESP32 V5 |
| Charger OUT- | ESP32 GD |
| ESP32 V3 | IMU VIN and IMU CS |
| ESP32 GD | IMU GND and IMU SA0 |
| ESP32 6 | IMU SCL |
| ESP32 5 | IMU SDA |
| ESP32 3 | tact switch, other side to GD |
| ESP32 0 | battery sense: 100k to the switch output, 100k and 100 nF to GD (optional) |

## Before soldering

- [ ] **USB test:** plug only the ESP32 board into USB and measure V5 to GD.
  - About 4-5 V: the SS14 is required. Without it, USB would push 5 V into the battery.
  - About 0 V: replace the SS14 with a wire.
- [ ] **Low-battery test:** feed V5 from the bench supply through the SS14 and go down from 4.2 V. Note where the display or the board stops. The board seems to have its own series diode, so it may stop well above 3.0 V.
- [ ] **Charge current:** change the charger's 1.2k resistor (usually marked 122, connected to TP4056 pin 2) to 4.7k. That gives about 255 mA instead of 1 A.
- [ ] **Battery polarity:** check with a multimeter. The charger has no reverse protection you can rely on.

## Printing

1. Measure the parts and correct PARAMETERS in `enclosure/build_enclosure.py`. From photos or typical sizes, so check these: charger 17.5 x 28 mm, IMU hole positions, display position, USB-C height.
2. Print `fit_test.stl` first (front 8 mm). Try both boards, both USB cables, the window and a magnet.
3. Print `protractor_body.stl` and `protractor_lid.stl` as they are oriented, without supports.

Rebuild after a change: run `build_enclosure.py` as a macro in FreeCAD, or `freecadcmd build_enclosure.py`.

## Assembly

1. Sand the bottom and left faces on flat glass, then glue in the magnets slightly below the surface.
2. Solder wires to the back of the boards. No pin headers: they don't fit.
3. Tilt each board in, USB end first, and lower it onto the ledges. Fix with a little hot glue.
4. Screw down the IMU, chip side towards the lid, VIN at the left when you look at the front.
5. Glue in the two switches. The lid ribs support them from behind.
6. Tape the battery into the lid frame, then close with four screws. Don't pinch the wires.

## For the firmware

- I2C on IO5 (SDA) and IO6 (SCL): OLED 0x3C, IMU 0x6A.
- OLED: 72x40, SSD1306 type. USB is at the top of the box, so the picture probably needs a 180 degree rotation.
- IMU axes in the box, seen from the front: +X left, +Y up, +Z to the lid. Standing on its bottom, it should read about +1 g on Y.
- ZERO button on IO3, internal pull-up, pressed = LOW. Battery on IO0, half voltage.
