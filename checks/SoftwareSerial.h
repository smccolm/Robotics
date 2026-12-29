#pragma once
#include "Arduino.h"

struct SoftwareSerial {
    int rx, tx, baud = 0;
    String input;
    SoftwareSerial(int r, int t) : rx(r), tx(t) {}
    void begin(int rate) { baud = rate; }
    bool available() const { return !input.empty(); }
    char read() {
        char c = input.front();
        input.erase(0, 1);
        return c;
    }
};
