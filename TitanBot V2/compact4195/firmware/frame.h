#pragma once
#include <stdint.h>

namespace q4195 {
// Positive sequence 00, 01, 11, 10, 00. Swap the corresponding A/B pair
// at the service connector if positive hub rotation counts down.
inline int8_t edge(uint8_t old, uint8_t now) {
    static const int8_t gray[16]={0,1,-1,2,-1,0,2,1,1,2,0,-1,2,-1,1,0};
    return gray[4*old+now];
}
struct Counter {
    uint16_t value=0;
    uint8_t state=0;
    bool fault=false;
    void sample(uint8_t phase) {
        int8_t d=edge(state,phase);
        state=phase;
        if(d==2) fault=true;
        else value+=d;
    }
};
constexpr uint8_t bytes=14;
inline uint8_t crc(const uint8_t *p) {
    uint8_t c=0xff;
    for(int i=0;i<bytes-1;++i){
        c^=p[i];
        for(int j=0;j<8;++j)c=(c<<1)^((c&128)?7:0);
    }
    return c;
}
// Same AX artwork at both ends. J2/J3 face FR on the front and RL
// on the rear. Keep motor and hub together and always transmit left first.
inline uint8_t physical_channel(uint8_t wheelChannel, uint8_t address) {
    return address=='F' ? (wheelChannel^2u) : wheelChannel;
}
inline void encode(uint8_t *p, const Counter *s, uint8_t address, uint8_t seq, bool boot) {
    p[0]=0xa7; p[1]=address; p[2]=seq; p[3]=boot?128:0;
    for(int i=0;i<4;++i){
        const Counter& channel=s[physical_channel(i,address)];
        if(channel.fault)p[3]|=1<<i;
        p[4+2*i]=uint8_t(channel.value);
        p[5+2*i]=uint8_t(channel.value>>8);
    }
    p[12]=0x19;
    p[13]=crc(p);
}
}
