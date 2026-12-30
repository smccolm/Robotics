#pragma once
#include "local.h"

namespace titan {
// R uses the Q board and the existing input shunt. No simulated temperature
// or hidden motor/servo load enters this monitor. A trip survives STOP/ARM.
struct ResponseWatch {
    enum Cause : uint8_t { NONE, ENERGY, NO_RISE, DROP, GAP, LOGIC, WITNESS, DUTY, DRIFT };
    static constexpr uint32_t ENERGY_UJ=624000000, CHECK_UJ=170000000;
    static constexpr float MIN_RISE=6.f, MAX_FALL=4.f;
    static constexpr float LOGIC_RISE=3.f, SIDE_LIMIT=49.f;
    bool enabled=false, started=false;
    // Earlier screens are selectable only in the compiled host experiments.
#ifndef ARDUINO
    unsigned version=4;
#else
    static constexpr unsigned version=4;
#endif
    uint8_t side=2;
    float slow[2]={}, crest=0, cooler=0, coolStart=0;
    uint32_t excess=0;
    float logicStart=0, logicRise=0;
    Cause cause=NONE;
    uint32_t last=0, age=0;
    // After warm-up the windows retain 60 to 60.1 s and 19.9 to 20 s.
    // Both thresholds use integer microjoules and measured elapsed time.
    uint32_t high[601]={}, low[200]={}, total=0, demand=0;
    // Allow 55 of every 60 seconds above a 7 W idle ceiling. The planned
    // 47 s movement and manipulation cycle leaves 8 s of scheduling slack.
    uint8_t busy[601]={};
    uint32_t busyMs=0;
    unsigned head=0, tail=0, phase=0, cursor=0;
    float baseline=0, rise=0, fall=0, previous[10][10]={};
    static float front(const LocalScan &s) {
        return .5f*(s.sample[0]+s.sample[1]+s.sample[5]+s.sample[6]);
    }
    void observe(uint32_t now,float volts,float amps,const LocalScan &s,bool valid) {
        if(cause!=NONE)return;
        if(!started) {
            if(!valid){cause=GAP;return;}
            started=true;
            last=now;
            baseline=front(s);
            for(int i=0;i<2;++i)slow[i]=.5f*(s.sample[i]+s.sample[i+5]);
            logicStart=.5f*(s.sample[2]+s.sample[7]);
            cooler=coolStart=fminf(slow[0],slow[1]);
            for(auto &row:previous) for(int i=0;i<10;++i)row[i]=s.sample[i];
            return;
        }
        const uint32_t elapsed=now-last;
        last=now;
        if(!valid || elapsed>30){cause=GAP;return;}
        // Use the interval's ending meter sample. Bound the two directions
        // independently. Regeneration cannot erase accumulated consumption.
        const float hi=fmaxf(0.f,amps+.05f)*(volts+.05f);
        const float lo=fmaxf(0.f,amps-.05f)*(volts-.05f);
        if(!(hi>=0 && hi<=60 && lo>=0)){cause=GAP;return;}
        const uint32_t upper=uint32_t(ceilf(1000.f*hi));
        const uint32_t lower=uint32_t(1000.f*lo);
        rise=front(s)-baseline;
        logicRise=.5f*(s.sample[2]+s.sample[7])-logicStart;
        uint32_t left=elapsed;
        while(left) {
            const uint32_t n=left<100-phase?left:100-phase;
            phase+=n; left-=n;
            total+=n*upper; high[head]+=n*upper;
            demand+=n*lower; low[tail]+=n*lower;
            if(upper>7000){busy[head]+=n; busyMs+=n;}
            if(age<20000)age+=n;
            // Sustained ceiling 10.4 W. Up to 36 J of short-term energy
            // margin in a 60 s window. Repeated excess consumes the margin.
            if(version>=4) {
                excess+=n*upper;
                excess=excess>10400*n ? excess-10400*n : 0;
                if(total>=ENERGY_UJ+36000000 || excess>=120000000){cause=ENERGY;return;}
            }else if(total>=ENERGY_UJ){cause=ENERGY;return;}
            if(version>=3 && busyMs>55000){cause=DUTY;return;}
            if(age>=20000 && demand>=CHECK_UJ) {
                if(rise<MIN_RISE){cause=NO_RISE;return;}
                if(version>=2) {
                    if(logicRise<LOGIC_RISE){cause=LOGIC;return;}
                    // In the earlier screen this choice stayed fixed.
                    if(side==2)side=s.sample[0]+s.sample[5]<s.sample[1]+s.sample[6]?0:1;
                }
            }
            if(version<4 && side<2 && fmaxf(s.sample[side],s.sample[side+5])>=SIDE_LIMIT) {
                cause=WITNESS;return;
            }
            if(phase<100)break;
            phase=0;
            head=(head+1)%601;
            tail=(tail+1)%200;
            total-=high[head]; high[head]=0;
            busyMs-=busy[head]; busy[head]=0;
            demand-=low[tail]; low[tail]=0;
            if(version>=4) {
                // The two board temperatures can swap when the load moves.
                // Heat redistribution largely cancels in their sum. Compare
                // its 30 s low-pass value to its previous high under load.
                for(int i=0;i<2;++i) {
                    const float x=.5f*(s.sample[i]+s.sample[i+5]);
                    slow[i]+=.003327784f*(x-slow[i]);
                }
                const float sum=slow[0]+slow[1];
                // A full low-power minute can cool both drivers. A short
                // scheduled pause must not erase the earlier observation.
                if(total<450000000)crest=sum;
                crest=fmaxf(crest,sum);
                if(age>=20000 && demand>=CHECK_UJ && crest-sum>=4.f) {
                    cause=DRIFT;return;
                }
                // Filter the cooler reading itself. Filtering each driver
                // first would combine two different hot intervals on a turn.
                const float l=.5f*(s.sample[0]+s.sample[5]), r=.5f*(s.sample[1]+s.sample[6]);
                cooler+=.001665279f*(fminf(l,r)-cooler); // 60 seconds
                if(side<2) {
                    side=l<r?0:1;
                    if(cooler>=SIDE_LIMIT && cooler-coolStart>=15.f) {
                        cause=WITNESS;return;
                    }
                }
            }
            if(tail%2==0) {
                float *row=previous[cursor];
                fall=0;
                for(int i=0;i<5;++i) {
                    const float both=fminf(row[i]-s.sample[i],row[i+5]-s.sample[i+5]);
                    fall=fmaxf(fall,both);
                }
                if(fall>=MAX_FALL){cause=DROP;return;}
                for(int i=0;i<10;++i)row[i]=s.sample[i];
                cursor=(cursor+1)%10;
            }
        }
    }
};
} // namespace titan
