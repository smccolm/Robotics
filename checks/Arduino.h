#pragma once
#include <cstdint>
#include <cstring>
#include <string>
#include <vector>

using byte = uint8_t;
using String = std::string;
constexpr int OUTPUT = 1, HIGH = 1, LOW = 0;
constexpr int CLK = 21, DIO = 22;
inline int gpio[32]{}, pwm[32]{};
inline std::vector<std::vector<int>> frames;
inline bool active = false;

inline void pinMode(int, int) {}
inline void delay(int) {}
inline void delayMicroseconds(int) {}

inline void digitalWrite(int pin, int value) {
    if (pin == DIO && gpio[CLK] && gpio[DIO] != value) {
        if (value == LOW) {
            active = true;
            frames.emplace_back();
        } else if (active) {
            // Rising clock in the STOP condition does not carry a data bit.
            frames.back().pop_back();
            active = false;
        }
    }
    if (active && pin == CLK && value && !gpio[CLK]) {
        frames.back().push_back(gpio[DIO]);
    }
    gpio[pin] = value;
}

inline void analogWrite(int pin, int value) { pwm[pin] = value; }
inline struct { void begin(int) {} } Serial;
