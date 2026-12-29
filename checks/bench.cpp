// Compile with the two pinned upstream sources. No hardware API or live serial port.
#include "Arduino.h"
#include "AIP1640_LED_Matrix.h"
#include <cassert>
#include <iostream>

// The Arduino build normally adds these declarations.
void rightMotorForward(), rightMotorReverse(), rightMotorStop();
void leftMotorForward(), leftMotorReverse(), leftMotorStop();
void stoprobot(), halfSpeed(), increaseSpeed(), decreaseSpeed();
// Arduino String(char) creates a one-character string. std::string needs a count.
#define String(ch) std::string(1, ch)
#include "Bluetooth_Sumobot.ino"
#undef String

std::string send(const String& burst) {
    BlueTooth.input = burst;
    loop();
    std::string result;
    for (int pin : {5, 6, 8, 7}) result += char('0' + gpio[pin]);
    return result;
}

void drive() {
    setup();
    assert(BlueTooth.rx == 3 && BlueTooth.tx == 4 && BlueTooth.baud == 9600);
    assert(send("reverse") == "1001");
    assert(send("right") == "0010");
    assert(send("left") == "0100");
    assert(send("forward") == "0110");
    for (int i = 0; i < 1000; ++i) assert(send("") == "0110");
    for (auto invalid : {"forwardstop", "stop\n", "st", "op"}) assert(send(invalid) == "0110");
    assert(send("stop") == "0000");
    assert(pwm[9] == 255 && pwm[10] == 255);
    send("half");
    assert(pwm[9] == 255 && motorSpeed == 155);
    send("faster");
    assert(pwm[9] == 155 && motorSpeed == 205);
    send("slower");
    assert(pwm[10] == 205 && motorSpeed == 155);
    for (int i = 0; i < 10; ++i) send("slower");
    assert(pwm[9] == 5 && pwm[10] == 5);
    std::cout << "Sumobot reproduced: direction held across silence and invalid bursts, "
                 "exact stop cleared direction, PWM floor 5\n";
}

int decode(int frame, int offset = 0) {
    int data = 0;
    for (int bit = 0; bit < 8; ++bit) data |= frames.at(frame).at(offset * 8 + bit) << bit;
    return data;
}

void display() {
    AIP1640_LED_Matrix matrix(CLK, DIO);
    matrix.begin();
    matrix.clear();
    auto update = [&] {
        frames.clear();
        matrix.update();
        assert(frames.size() == 3 && !active);
        assert(frames[0].size() == 8 && frames[1].size() == 17 * 8 && frames[2].size() == 8);
        assert(decode(0) == 0x40 && decode(1) == 0xc0);
    };
    // Test every x,y address and ensure other columns remain clear.
    for (int x = 0; x < 16; ++x) for (int y = 0; y < 8; ++y) {
        matrix.clear();
        matrix.setPixel(x, y, true);
        matrix.setPixel(-1, y, true);
        matrix.setPixel(16, y, true);
        matrix.setPixel(x, 8, true);
        matrix.setPixel(x, -1, true);
        update();
        for (int i = 0; i < 16; ++i) assert(decode(1, i + 1) == (i == x ? 1 << y : 0));
    }
    matrix.clear();
    byte ones[] = {1,1,1,1}, zeros[] = {0,0,0,0};
    matrix.drawPattern(ones, 15, 7, 2, 2);
    matrix.drawPattern(zeros, 15, 7, 2, 2);
    matrix.setBrightness(0);
    update();
    assert(decode(1, 16) == 0x80 && decode(2) == 0x88);
    for (int i = 1; i < 16; ++i) assert(decode(1, i) == 0);
    matrix.setBrightness(9);
    matrix.clear();
    update();
    assert(decode(2) == 0x8f);
    for (int i = 1; i <= 16; ++i) assert(decode(1, i) == 0);
    std::cout << "AIP1640 reproduced: 128 positions, clipping, transparent zero, "
                 "clear, control bytes 0x88 and 0x8f\n";
}

int main() {
    drive();
    display();
}
