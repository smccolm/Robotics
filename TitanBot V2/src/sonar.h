#pragma once
#include <cstdint>

namespace titan {
// AR. One pair of edges per B15 trigger. Times are unsigned microseconds.
// The ESP wraps access in one spinlock. The ISR path uses integer math only.
struct Sonar {
    enum Phase : uint8_t { EMPTY, RISING_EDGE, FALLING_EDGE, COMPLETE, REJECTED };
    enum Error : uint8_t { NONE, LINE_HIGH, ORDER, RISE_TIME, WIDTH, EXPIRED };
    enum : uint32_t { PERIOD=65000, FIRST=50, LAST=2000, SHORTEST=100,
                      LONGEST=24000, STALE=95000 };
    uint32_t trigger=0, rise=0, accepted=0, width=0, prior=0;
    Phase phase=EMPTY;
    Error error=NONE;
    bool valid=false;

#if defined(__GNUC__)
    __attribute__((always_inline))
#endif
    inline void reject(Error why){
        phase=REJECTED;
        error=why;
        valid=false;
        prior=width=0;
    }
    void expire(uint32_t now){
        if(phase==RISING_EDGE && now-trigger>LAST)reject(RISE_TIME);
        else if(phase==FALLING_EDGE && now-rise>LONGEST)reject(WIDTH);
        else if(valid && now-accepted>=STALE)reject(EXPIRED);
    }
    bool start(uint32_t now,bool high){
        expire(now);
        if(phase!=EMPTY && now-trigger<PERIOD)return false;
        trigger=now;
        if(high){reject(LINE_HIGH);return false;}
        phase=RISING_EDGE;
        return true;
    }
#if defined(__GNUC__)
    __attribute__((always_inline))
#endif
    inline void edge(uint32_t now,bool high){
        if(phase==EMPTY || phase==REJECTED)return;
        if(high && phase==RISING_EDGE){
            const auto dt=now-trigger;
            if(dt<FIRST || dt>LAST)return reject(RISE_TIME);
            rise=now;
            phase=FALLING_EDGE;
        }else if(!high && phase==FALLING_EDGE){
            const auto dt=now-rise;
            if(dt<SHORTEST || dt>LONGEST)return reject(WIDTH);
            // Clear space needs two consecutive samples. One short reading
            // or any rejected cycle is enough to revoke forward clearance.
            prior=(valid && now-accepted<STALE)?width:0;
            width=dt;
            accepted=trigger;
            valid=true;
            phase=COMPLETE;
            error=NONE;
        }else reject(ORDER);
    }
    uint32_t guardedWidth(uint32_t now){
        expire(now);
        return valid && prior ? (width<prior?width:prior) : 0;
    }
    static float cm(uint32_t us){
        // Provisional lower estimate using 320 m/s and 30 us of pulse bias.
        return us>30 ? (us-30)*.016f : 0.f;
    }
};

// Compare separate pings with wheel progress on straight approaches only.
// Encoders have no direction output. Never infer range from encoder counts.
struct SonarProgress {
    struct Reading {uint32_t width,counts[4];};
    // The host replay can compare windows. The flashed build is fixed.
    static constexpr unsigned minimum=22;
#ifndef ARDUINO
    unsigned span=minimum;
#else
    static constexpr unsigned span=minimum;
#endif
    Reading history[32]={};
    uint32_t last=0,reference=0;
    unsigned head=0,used=0,changed=0;
    bool blocked=false;

    // Twice the median tick advance. One eccentric channel cannot by
    // itself establish motion. Subtraction handles a 32 bit count rollover.
    static unsigned travel(const Reading& p,const uint32_t* ticks){
        unsigned lo=255,hi=0,total=0;
        for(int i=0;i<4;i++){
            const uint32_t d=ticks[i]-p.counts[i];
#ifdef LEE4195
            // Hub counts are signed modulo 2^32. Only net forward progress
            // enters the legacy fit in 20-slot units, including across wrap.
            const unsigned n=d>0x7fffffffU?0:d>816?255:(d*20+32)/64;
#else
            const unsigned n=d<255?d:255;
#endif
            if(n<lo)lo=n;
            if(n>hi)hi=n;
            total+=n;
        }
        return total-lo-hi;
    }

    bool flat(uint32_t width,const uint32_t* ticks){
        Reading& point=history[head];
        point.width=width;
        for(int i=0;i<4;i++)point.counts[i]=ticks[i];
        head=(head+1)%32;
        if(used<32)++used;
        int64_t x=0,y=0,xy=0,xx=0;
        for(unsigned k=1;k<=used;k++){
            const Reading& p=history[(head+32-k)%32];
            const int64_t d=travel(p,ticks);
            x+=d; y+=p.width; xy+=d*p.width; xx+=d*d;
            // At least five separate returns and eleven wheel edges.
            // Nominal straight travel gives about 55 us per encoder edge.
            // Reject an absolute fitted slope below 24 us per edge.
            if(k>=5 && d>=span){
                const int64_t slope=k*xy-x*y, spread=k*xx-x*x;
                if((slope<0?-slope:slope)>=12*spread)return false;
                reference=uint32_t(y/k);
                return true;
            }
        }
        return false;
    }

    float check(uint32_t pulse,uint32_t width,uint32_t stamp,
                int x,int y,int yaw,const uint32_t* ticks){
        const bool forward=x>0 && 4*((y<0?-y:y)+(yaw<0?-yaw:yaw))<=x;
        if(!pulse){used=changed=0;return 0;}
        const bool fresh=stamp!=last;
        last=stamp;
        if(blocked){
            const bool different=width>reference+300 || reference>width+300;
            if(fresh)changed=different?changed+1:0;
            if(changed<2)return 0;
            blocked=false;
            used=changed=0;
        }
        if(!forward)used=0;
        else if(fresh && flat(width,ticks)){
            blocked=true;
            return 0;
        }
        return Sonar::cm(pulse);
    }
};
}
