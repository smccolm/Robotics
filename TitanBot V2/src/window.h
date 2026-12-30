#pragma once
#include <stdint.h>

namespace titan {
namespace window {
// TB-U01 only. LED3 clocks a separate frame permit, never a servo.
constexpr uint16_t prescale=119, clockOn=32, clockOff=48, first=96, spacing=64;
constexpr uint16_t start(unsigned ch){return first + ch*spacing;}
constexpr uint16_t ticks(unsigned us){return (us*4096UL+10000)/20000;}
static_assert(clockOff < first && start(2)+ticks(1900)<4096,"pulse cluster wraps");

inline void channel(uint8_t* buf,uint16_t on,uint16_t off){
    buf[0]=on&255; buf[1]=on>>8; buf[2]=off&255; buf[3]=off>>8;
}
inline bool frame(uint8_t* buf,int pan,int offset,bool opening){
    if(pan<1100||pan>1900||offset< -88||offset>130)return false;
    const int us[]={pan,1500+offset,1500-offset};
    for(unsigned i=0;i<3;i++){
        // FULL_OFF only on the pan channel during stationary release.
        channel(buf+4*i,start(i),(!i && opening)?0x1000:start(i)+ticks(us[i]));
    }
    return true;
}
} // namespace window
} // namespace titan
