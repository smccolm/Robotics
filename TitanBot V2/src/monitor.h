#pragma once
#include <cstdint>

namespace titan {
// Each target accepts just its populated monitor. The lower die nibble is revision.
struct Monitor {
    bool integrated;
    constexpr uint8_t address() const {return integrated ? 0x44 : 0x41;}
    bool matches(uint16_t maker,uint16_t die,uint16_t config) const {
        return maker==0x5449 && (die&0xfff0)==(integrated ? 0x2270 : 0x2260)
            && config==(integrated ? 0x6127 : 0x4127);
    }
    bool fresh(uint16_t status) const {return (status&0x0c)==8;}
    float amperes(int16_t raw) const {return raw*(integrated ? .00125f : .00025f);}
    float volts(uint16_t raw) const {return raw*.00125f;}
};
}
