# AIP1640 LED matrix

[Projects](../README.md) · [Release v1.0.1](https://github.com/TrueNorthMech/AIP1640_LED_Matrix/releases/tag/v1.0.1) · [Header](https://github.com/TrueNorthMech/AIP1640_LED_Matrix/blob/f92a692e4b82d1ae2e5238d0b610112048f2ae37/src/AIP1640_LED_Matrix.h) · [Driver](https://github.com/TrueNorthMech/AIP1640_LED_Matrix/blob/f92a692e4b82d1ae2e5238d0b610112048f2ae37/src/AIP1640_LED_Matrix.cpp) · [Host test](../checks/bench.cpp)

**Use it as an independent display component.** The release tag resolves to the catalog commit. The 16 × 8 display uses a clock and a data pin. The [basic example](https://github.com/TrueNorthMech/AIP1640_LED_Matrix/blob/f92a692e4b82d1ae2e5238d0b610112048f2ae37/examples/Basic_Usage/Basic_Usage.ino) is the shortest startup reference. The [joystick](https://github.com/TrueNorthMech/AIP1640_LED_Matrix/blob/f92a692e4b82d1ae2e5238d0b610112048f2ae37/examples/Joystick_Pattern/Joystick_Pattern.ino) and [Pong](https://github.com/TrueNorthMech/AIP1640_LED_Matrix/blob/f92a692e4b82d1ae2e5238d0b610112048f2ae37/examples/Pong_Game/Pong_Game.ino) examples show moving patterns and redraws. No integration into either modern chassis was found.

## Frame contract

1. Call `begin()` to configure the pins and `clear()` to initialize the 16-byte frame. Neither the constructor nor `begin()` explicitly clears the array. A local automatic instance should not rely on zero initialization.
2. Draw a pixel at `(x, y)` by addressing byte `x`, bit `y`. Coordinates outside 0–15 and 0–7 are ignored. `drawPattern` takes **one byte per pixel**, in row order. It lights entries equal to 1. Zeros leave existing pixels in place.
3. Call `update()`. The driver clocks bytes least significant bit first in three transactions. The data command is `0x40`, the address is `0xC0` followed by 16 columns, and brightness control is `0x88 OR min(level, 7)`.

**Common integration error.** The [independent Keyestudio example](https://github.com/Gus-Robot/robot-car-keystudio/blob/af2f140eb07622d9429c897dd846d6774dffeb66/robot_final/robot_final.ino#L15-L35) stores an 8 × 8 face in eight packed row bytes. It tests each bit and adds four to the column, centering it on the wider display. Passing those eight bytes directly to the library as an 8 × 8 pattern would give it too few entries. Preserve the unpacking step or provide 64 unpacked cells.

## What the test measured

The [bench](review.md) decoded GPIO transitions from the original implementation. All 128 single-pixel positions produced the expected column and bit. Out-of-range neighbors did not change the image. A 2 × 2 block at (15, 7) left only `0x80` in the final column, and drawing a zero pattern over it preserved that bit.

Inputs 0 and 9 produced **0x88** and **0x8F**. The header describes level zero as off, while the driver keeps the enable bit set. For an empty image, clear and update the frame. Physical brightness and bus timing remain unmeasured.

## Proposed rotation support

[Issue 2](https://github.com/TrueNorthMech/AIP1640_LED_Matrix/issues/2) requests a 180° installation option. Keep normal orientation as the default. A single mapping at the pixel boundary can cover both APIs because the pattern implementation calls `setPixel`. Validate logical bounds first, then rotate to `(15 − x, 7 − y)`. Define whether changing orientation clears existing pixels or redraws from logical state.

The next test should compare asymmetric patterns in each orientation, include clipping on all four sides and confirm a twice-rotated frame equals the original. Rotation was not added to the historical driver.
