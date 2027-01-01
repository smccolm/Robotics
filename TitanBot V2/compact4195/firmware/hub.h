#pragma once
#include "frame.h"
#include <stdlib.h>

namespace q4195 {
// The 9042 field ellipse is about 2.082:1 at an 8.066 mm radius.
// Replace the default offsets (raw LSB) and ratio (Q8) after a fixture turn.
struct Trim {
    int16_t x=0, y=0;
    uint16_t ratio=533;
};
struct Hub {
    uint8_t last=0;
    bool live=false;
    static uint8_t sector(int32_t x,int32_t y){
        // tan((i+1/2)*2*pi/64), Q15. Precheck magnitude before multiplying.
        static const uint16_t slope[]={1610,4861,8208,11725,15498,19640,24302,29699};
        int32_t a=labs(x),b=labs(y),small=a<b?a:b,large=a>b?a:b;
        uint8_t k=0;
        while(k<8 && small*32768L>=large*slope[k])++k;
        if(a<b)k=16-k;
        if(x<0)k=32-k;
        return (y<0?-k:k)&63;
    }
    bool sample(Counter &out,int16_t rawX,int16_t rawY,bool right,const Trim &trim={}){
        // Undo the DBV die's tangential offset (tan phi ~ 1/67).
        int32_t u=int32_t(rawX)-trim.x, v=int32_t(rawY)-trim.y;
        int32_t x=(u-v/67)*trim.ratio/256;
        int32_t y=(v+u/67)*(right?-1:1);
        if(labs(x)>29000 || labs(y)>29000)return false;
        int32_t mag=x*x+y*y;
        if(mag<10000L*10000 || mag>29000L*29000)return false;
        uint8_t now=sector(x,y);
        if(live){
            int d=((now-last+32)&63)-32;
            if(abs(d)>5)return false;
            if(abs(d)==1 && sector(x+d*(y/115),y-d*(x/115))==last)return true;
            out.value+=d;
        }
        last=now;
        live=true;
        return true;
    }
    bool decode(Counter &out,const uint8_t *data,bool right,const Trim &trim={}){
        // Burst X,Y,Z (unused), CONV_STATUS. Reject POR, diagnostics, not ready.
        if((data[6]&0x13)!=1)return false;
        return sample(out,int16_t((uint16_t(data[0])<<8)|data[1]),
                     int16_t((uint16_t(data[2])<<8)|data[3]),right,trim);
    }
};
}
