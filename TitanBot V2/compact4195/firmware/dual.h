#pragma once
#include "frame.h"
#include <math.h>
#include <stdlib.h>
namespace q4195 {
constexpr int motorCPR=576, hubCPR=64, ratio=motorCPR/hubCPR;
static_assert(motorCPR%hubCPR==0,"recalibrate engagement window");
inline int delta(uint16_t current,uint16_t prior){
    uint16_t x=uint16_t(current-prior);
    return x<=32767?int(x):int(x)-65536;
}
// Derate before the inherited pack trips. The 2.5 A supply is shared
// across four motors. This feed-forward bound is not a hardware current limit.
inline float allowance(float volts,float packAmps) {
    if(!isfinite(volts) || !isfinite(packAmps))return 0;
    if(volts<10.5f || fabsf(packAmps)>3.95f)return .40f;
    if(volts<10.9f || fabsf(packAmps)>3.6f)return .50f;
    return .60f;
}
// Share a mean absolute duty budget without clipping individual vector axes.
inline float scaleDrive(const float *pwm,float volts,float amps) {
    float peak=.001f,total=0;
    for(int i=0;i<4;i++){
        peak=fmaxf(peak,fabsf(pwm[i]));
        total+=fabsf(pwm[i]);
    }
    return fminf(1.f,fminf(.82f/peak,4*allowance(volts,amps)/fmaxf(total,.001f)));
}
struct Wheel {
    uint32_t motor=0, hub=0, changed=0, began=0, legacy=0;
    unsigned fraction=0;
    int sign=0, since=0, error=0, retreat=0;
    float rpm=0, demand=0, ramp=0;
    bool seeking=false;
    void drive(float next,uint32_t now){
        demand=next;
        int dir=(next>.04f)-(next<-.04f);
        if(dir!=sign){
            sign=dir; since=retreat=0; began=changed=now;
            seeking=dir!=0; ramp=0;
        }
        // Releasing the take-up clamp must not create a torque step.
        ramp=dir?fminf(ramp+.048f,fminf(fabsf(next),seeking?.30f:.90f)):0;
    }
    bool update(int dm,int dh,uint32_t now){
        // 10 ms samples. At 155 rpm nominally 15 motor and 1.65 hub counts.
        if(abs(dm)>32 || abs(dh)>5)return false;
        motor+=dm; hub+=dh;
        // Unsigned distance only for old AP03 clients, never the stall guard.
        fraction+=20*unsigned(abs(dh));
        legacy+=fraction/hubCPR;
        fraction%=hubCPR;
        rpm=.75f*rpm+.25f*dm*(6000.f/motorCPR);
        // The cumulative motor-minus-hub offset must stay bounded. Never
        // integrate a motor edge into odometry, even when the hub is quiet.
        error+=dm-ratio*dh;
        if(abs(error)>34)return false;
        if(!sign)return true;
        // Only a progressing rotor earns the remaining hub quantization time.
        // The absolute wall still precedes the controller's 300 ms watchdog.
        if(seeking)since+=sign*dm;
        // Back-and-forth motion across one edge cannot indefinitely
        // refresh the load-side watchdog.
        retreat+=sign*dh;
        if(retreat < -3)return false;
        if(retreat>0){
            retreat=0;
            changed=now;
            if(since>=2)seeking=false;
        }
        if(seeking && (since>26 || since< -12 || (fabsf(demand)>.18f && now-began>(since>=9?280u:240u))))return false;
        if(!seeking && fabsf(demand)>.18f && now-changed>280)return false;
        return true;
    }
    float duty()const{
        float a=fabsf(demand);
        if(sign==0)return 0;
        // Never boost above the slew-limited request. Trim speed from the
        // encoder and take up lash at reduced duty until load-side movement.
        float limit=ramp;
        float target=a*145.f;
        float trim=fmaxf(0.f,(sign*rpm-target)*.0025f);
        return sign*fminf(limit,fmaxf(0.f,a-trim));
    }
};
struct Link {
    uint8_t data[bytes]={},used=0,seq=0,good=0;
    uint16_t prior[4]={};
    uint32_t last=0;
    Wheel wheel[2];
    bool failed=false;
    bool ready(uint32_t now)const{return good>=3 && !failed && now-last<=35;}
    void feed(uint8_t c,uint8_t address,uint32_t now,bool enabled){
        if(failed || (!used && c!=0xa7))return;
        data[used++]=c;
        if(used!=bytes)return;
        used=0;
        bool valid=data[1]==address && data[12]==0x19 && data[13]==crc(data) && !data[3];
        if(!valid || (good && (uint8_t(seq+1)!=data[2] || now-last>35))){
            failed|=enabled;
            good=0;
            return;
        }
        seq=data[2]; last=now;
        for(int j=0;j<2;++j){
            int d[2];
            for(int k=0;k<2;++k){
                int i=j*2+k;
                uint16_t v=uint16_t(data[4+i*2])|(uint16_t(data[5+i*2])<<8);
                d[k]=delta(v,prior[i]);
                prior[i]=v;
            }
            if(good && !wheel[j].update(d[0],d[1],now))failed=true;
        }
        if(good<3)++good;
    }
};
}
