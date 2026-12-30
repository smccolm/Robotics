#pragma once
#include "window.h"

// V uses the U board. Keep all nonzero falling edges in the same
// 256-count page. A STOP after OFF_L then leaves a valid width even
// when OFF_H remains from the preceding transaction.
namespace titan {
namespace verified {
using window::ticks;
constexpr uint16_t jawOn=160;
constexpr int step=8; // microseconds per verified 10 ms update
constexpr int idle=-999;
constexpr uint32_t dwell=250;
// Permission expires even if Wire or networking stops returning. All access
// to this state on the ESP is serialized by the permit mux.
struct PermitTimer {
    static constexpr uint32_t interval=19000, poll=1000;
    uint32_t stamp=0;
    bool armed=false, tripped=false;
#if defined(__GNUC__)
    __attribute__((always_inline))
#endif
    inline bool expire(uint32_t now){
        if(armed && uint32_t(now-stamp)>=interval){
            tripped=true;
            armed=false;
        }
        return tripped;
    }
    bool renew(uint32_t now){
        if(expire(now))return false;
        stamp=now;
        armed=true;
        return true;
    }
    void disable(){armed=false;}
};
static_assert(window::first+ticks(1100)>=256 && window::first+ticks(1900)<512,
              "pan off page");
static_assert(jawOn+ticks(1370)>=256 && jawOn+ticks(1630)<512, "jaw off page");
static_assert(window::clockOff < window::first && window::first < jawOn,"sample margin");

inline bool restart(uint32_t now,uint32_t off,bool enabled){
    return enabled || uint32_t(now-off)>=dwell;
}
inline int encode(uint8_t* buf,int pan,int wanted,bool opening,int prior,uint8_t lastPanLow){
    if(pan<1100||pan>1900||wanted< -88||wanted>130)return idle;
    if(prior!=idle){
        if(prior< -88||prior>130)return idle;
        if(wanted>prior+step)wanted=prior+step;
        if(wanted<prior-step)wanted=prior-step;
    }
    // FULL_OFF bit wins over OFF_L. Preserve the valid low byte so that
    // interrupting a transition to FULL_OFF cannot shorten the pan pulse.
    const uint16_t panOff=window::first+ticks(pan);
    window::channel(buf,window::first,opening ? (0x1000|lastPanLow) : panOff);
    window::channel(buf+4,jawOn,jawOn+ticks(1500+wanted));
    window::channel(buf+8,jawOn,jawOn+ticks(1500-wanted));
    window::channel(buf+12,window::clockOn,window::clockOff);
    return wanted;
}
inline bool matches(const uint8_t* wanted,const uint8_t* actual,unsigned n){
    if(n!=16)return false;
    for(unsigned k=0;k<n;k++)if(wanted[k]!=actual[k])return false;
    return true;
}
} // namespace verified
} // namespace titan
