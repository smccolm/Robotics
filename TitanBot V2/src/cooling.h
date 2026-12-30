#pragma once
#include <cstdint>

namespace titan {

// B20 nominally produces two falling edges/rev. The count window checks
// sustained speed. A separate missing-edge deadline catches a stalled rotor.
struct BlowerWatch {
    uint32_t start=0, last=0, atEdge=0, base=0, prev=0;
    uint16_t rpm=0;
    uint8_t good=0;
    bool initialized=false;
    void reset(uint32_t now,uint32_t edges) {
        start=last=atEdge=now;
        base=prev=edges;
        good=0;
        rpm=0;
        initialized=true;
    }
    void poll(uint32_t now,uint32_t edges) {
        if(!initialized || now-last>30u) return reset(now,edges);
        const uint32_t elapsed=now-last;
        last=now;
        // Allow one boundary edge in a short sampling interval. Use unsigned
        // differences across both millis and the interrupt counter rollover.
        const uint32_t count=edges-prev;
        if(count>1u+elapsed/5u || now-atEdge>30u) return reset(now,edges);
        if(count) atEdge=now;
        prev=edges;
        const uint32_t span=now-start;
        if(span<200u) return;
        const uint32_t pulses=edges-base;
        rpm=uint16_t(30000u*pulses/span);
        if(1000u*pulses<110u*span || 1000u*pulses>190u*span) good=0;
        else if(good<2) ++good;
        base=edges;
        start=now;
    }
    bool valid(uint32_t now) const {
        return initialized && good==2 && now-atEdge<=30u && now-last<=30u;
    }
};

// TMP102 normal format. Each one-shot must go busy and finish before
// accepting a reading. A repeated temperature is legitimate at equilibrium.
struct Thermometer {
    static constexpr uint16_t SHUTDOWN_CFG=0x6180, START_CFG=0xe180;
    uint32_t began=0, sampled=0;
    int16_t raw=0;
    bool waiting=false, have=false;
    // Provisional cold-start bound. Track the lowest sample through STOP,
    // sensor errors and re-arm. Never re-baseline to a hotter board.
    float baseline=36.f;
    float riseEstimate() const {
        return celsius()+(celsius()>baseline ? celsius()-baseline : 0.f);
    }
    float celsius() const {return raw/256.f;}
    bool valid(uint32_t now) const {return have && now-sampled<=150u;}
    void fail(){waiting=have=false;}
    template<typename Port>
    void poll(uint32_t now,Port& port) {
        uint16_t cfg=0;
        if(waiting) {
            if(now-began<20u) return;
            int16_t word=0;
            // AL is a read-only comparator status. Require all other bits.
            if(now-began>50u || !port.config(cfg) || (cfg&0xffdf)!=START_CFG ||
               !port.read(word) || (word&15)!=0 || word< -40*256 || word>125*256)
                return fail();
            raw=word;
            if(celsius()<baseline)baseline=celsius();
            sampled=began;
            have=true;
            waiting=false;
        } else if(!have || now-began>=100u) {
            if(!port.start() || !port.config(cfg) || (cfg&0xffdf)!=SHUTDOWN_CFG)
                return fail();
            began=now;
            waiting=true;
        }
    }
};

} // namespace titan
