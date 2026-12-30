#pragma once
#include <cstdint>
#include <cmath>

namespace titan {
// P01 reads U1. Q01 reads the same channel on U1 and U2 each 10 ms.
// The shared mux order includes opposite CH5 straps and both rail levels.
struct LocalScan {
    static constexpr float ENTRY=60.f, LIMIT=62.f;
    static constexpr uint8_t ADDRESS=0x48, SECOND=0x4a;
    static constexpr float MAX_DELTA=8.f;
    bool paired=false;
    uint32_t last[8]={};
    float sample[10]={};
    uint8_t next=0, seen=0;
    uint8_t channel() const {
        static constexpr uint8_t order[]={0,5,1,6,2,7,3,4};
        return order[next];
    }
    uint8_t command() const {
        // TI table II. Single ended, external VDD reference, ADC on.
        uint8_t ch=channel();
        return uint8_t(0x84 | ((ch&1)<<6) | ((ch>>1)<<4));
    }
    static float temperature(unsigned code) {
        // SEMITEC 223Fµ5183 chip table. Interpolate reciprocal absolute
        // temperature against log R. Never extrapolate a cold or hot rail.
        static constexpr float ohms[]={100300,62920,40560,26820,18160,14015,12580,8892,6407,4700};
        static constexpr float temp[]={-10,0,10,20,30,37,40,50,60,70};
        if(code>=4095 || !code)return NAN;
        float r=22000.f*(code+.5f)/(4095.5f-code);
        if(r>ohms[0] || r<ohms[9])return NAN;
        unsigned i=1;
        while(i<9 && r<ohms[i])++i;
        float f=logf(r/ohms[i-1])/logf(ohms[i]/ohms[i-1]);
        return 1.f/((1.f-f)/(273.15f+temp[i-1])+f/(273.15f+temp[i]))-273.15f;
    }
    void fail(){seen=next=0;}
    void accept(uint32_t now,int code,int other=-1) {
        const uint8_t i=channel();
        if(code<0 || code>4095 || (paired && (other<0 || other>4095)))return fail();
        if(i<5) {
            float value=temperature(code);
            if(!std::isfinite(value))return fail();
            if(paired){
                float second=temperature(other);
                if(!std::isfinite(second))return fail();
                sample[i+5]=second;
            }
            sample[i]=value;
            // Compare simultaneous readings before allowing another drive
            // tick. A disagreement also invalidates the next arm attempt.
            if(paired && fabsf(value-sample[i+5])>=MAX_DELTA)return fail();
        } else {
            if(i==6 ? code<4083 : code>12)return fail();
            if(paired && (i==7 ? other>12 : other<4083))return fail();
        }
        last[i]=now;
        seen|=uint8_t(1u<<i);
        next=(next+1)&7;
    }
    bool valid(uint32_t now) const {
        if(seen!=255)return false;
        for(uint32_t stamp:last)if(now-stamp>125u)return false;
        return true;
    }
    float peak() const {
        float value=sample[0];
        for(int i=1;i<(paired?10:5);++i)if(sample[i]>value)value=sample[i];
        return value;
    }
};
} // namespace titan
