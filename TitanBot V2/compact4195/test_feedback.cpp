#include "firmware/dual.h"
#include "firmware/hub.h"
#include "../src/sonar.h"
#include <cassert>
#include <cstdio>
#include <algorithm>
using namespace q4195;

void send(Link &l, uint8_t seq, uint32_t ms, int count=0, bool active=false, int fault=0) {
    Counter c[4];
    c[0].value=uint16_t(count);
    c[1].value=uint16_t(count/9);
    c[2].value=uint16_t(-count);
    c[3].value=uint16_t(-count/9);
    c[0].fault=fault==4;
    uint8_t p[bytes];
    std::swap(c[0],c[2]); std::swap(c[1],c[3]);
    encode(p,c,fault==2?'R':'F',seq,fault==3);
    if(fault==1)p[6]^=1;
    for(auto b:p)l.feed(b,'F',ms,active);
}
// Feed actual integer X/Y readings through the same decoder the AVR uses.
static bool measure(Hub &h,Counter &c,double turns,bool right){
    double a=turns*6.283185307179586;
    const double phi=atan2(.12,8.065), x=10972*cos(a),y=22842*sin(a);
    return h.sample(c,lround(x*cos(phi)+y*sin(phi)),lround(y*cos(phi)-x*sin(phi)),right);
}
int main(){
    for(bool right:{false,true}){
        for(int direction:{1,-1}){
            Hub h;
            Counter out;
            for(int i=0;i<=400;++i){
                assert(measure(h,out,direction*i/40.,right));
                assert(abs(delta(out.value,0)-lround((right?-1:1)*direction*64*i/40.))<=1);
            }
            assert(delta(out.value,0)==direction*(right?-640:640));
            assert(!h.sample(out,0,0,right));
            assert(!h.sample(out,32767,0,right));
            assert(!measure(h,out,.25,right));
        }
    }
    Hub check;
    Counter count;
    uint8_t data[]={0x25,0x14,0,0,0,0,0};
    for(uint8_t status:{0,3,17}){
        data[6]=status;
        assert(!check.decode(count,data,false));
    }
    data[6]=1;
    assert(check.decode(count,data,false) && !count.value);
    for(int i=0;i<500;++i){
        assert(measure(check,count,(.50+(i%2?.04:-.04))/64.,false));
        assert(count.value==0);
    }
    Counter physical[4];
    for(int i=0;i<4;++i)physical[i].value=10+i;
    physical[3].fault=true;
    uint8_t frame[bytes];
    encode(frame,physical,'F',9,false);
    assert(frame[4]==12 && frame[6]==13 && frame[8]==10 && frame[10]==11 && frame[3]==2);
    encode(frame,physical,'R',9,false);
    assert(frame[4]==10 && frame[6]==11 && frame[8]==12 && frame[10]==13 && frame[3]==8);
    Counter c;
    for(int i=0;i<144;++i)for(uint8_t s:{1,3,2,0})c.sample(s);
    assert(c.value==576 && !c.fault);
    for(int i=0;i<144;++i)for(uint8_t s:{2,3,1,0})c.sample(s);
    assert(c.value==0 && !c.fault);
    c.sample(3);assert(c.fault && c.value==0);
    assert(delta(1,65535)==2 && delta(65535,1)==-2);
    Link base;
    send(base,254,0);send(base,255,10);send(base,0,20);
    assert(base.ready(55) && !base.ready(56));
    for(int fault=1;fault<=4;fault++){
        Link l=base;
        send(l,1,30,0,true,fault);
        assert(l.failed && !l.ready(30));
    }
    for(int seq:{0,2}){
        Link l=base;
        send(l,seq,30,0,true);assert(l.failed);
    }
    Link late=base;
    send(late,1,100,0,true);assert(late.failed);
    Link l=base;
    for(int j=1;j<=64;j++)send(l,j,20+10*j,j*9,true);
    assert(l.ready(660) && l.wheel[0].legacy==20 && l.wheel[1].legacy==20);
    assert(l.wheel[0].hub==64 && int32_t(l.wheel[1].hub)==-64);
    titan::SonarProgress::Reading p{};
    uint32_t back[]={-64u,-64u,-64u,-64u},forward[]={64,64,64,64};
    assert(titan::SonarProgress::travel(p,back)==0);
    assert(titan::SonarProgress::travel(p,forward)==40);
    for(auto &v:p.counts)v=0xffffffe0;
    for(auto &v:forward)v=32;
    assert(titan::SonarProgress::travel(p,forward)==40);
    Wheel blocked;
    blocked.drive(.6f,0);
    assert(blocked.update(12,0,10) && blocked.hub==0 && blocked.duty()<=.30f);
    assert(!blocked.update(15,0,20));
    Wheel jam;
    jam.drive(-.5f,0);assert(!jam.update(0,0,241));
    Wheel chatter;chatter.drive(.7f,0);
    for(int i=0;i<24;i++)assert(chatter.update(i%2?1:-1,0,10*i));
    assert(!chatter.update(1,0,250));
    Wheel oscillating;
    oscillating.drive(.64f,0);
    assert(oscillating.update(9,1,10));
    for(int i=2;i<=29;++i)assert(oscillating.update(i%2?9:-9,i%2?1:-1,i*10));
    assert(!oscillating.update(-9,-1,300));
    Wheel ramp;
    for(int i=0;i<15;++i)ramp.drive(.82f,i*10);
    assert(ramp.duty()<=.30f && ramp.update(9,1,150));
    ramp.drive(.82f,160);
    assert(ramp.duty()>.3f && ramp.duty()<=.349f);
    const float corner[4]={1,-1,0,0}, straight[4]={1,1,1,1};
    assert(scaleDrive(corner,12,2)==.82f);
    assert(scaleDrive(straight,12,2)==.60f);
    assert(scaleDrive(straight,10.8f,2)==.50f);
    assert(scaleDrive(straight,12,4)==.40f);
    assert(scaleDrive(straight,NAN,2)==0);
    assert(allowance(NAN,1)==0 && allowance(11,4)<allowance(12,3));
    Wheel broken;broken.drive(.7f,0);
    assert(broken.update(9,1,10));
    for(int i=0;i<3;i++)assert(broken.update(10,0,20+i*10));
    assert(!broken.update(10,0,50));
    // Discrete play operator between the two real firmware counters.
    // Probe launch, stop and reversal at every relative phase of the hub.
    int runs=0;
    for(int lash:{0,4,8,12,16})for(int phase=0;phase<9;phase++)for(int orientation:{-1,1}){
        Wheel w;
        int shaft=0,load=0,bin=0,now=0;
        Hub sensor;
        Counter sensed;
        assert(measure(sensor,sensed,phase/576.,false));
        for(int turn=0;turn<8;++turn){
            int dir=(turn%2?-1:1)*orientation;
            w.drive(dir*.75f,now);
            for(int k=0;k<40;++k){
                int dm=dir*(w.seeking?3:10);
                shaft+=dm;
                load=std::max(shaft-lash,std::min(load,shaft));
                assert(measure(sensor,sensed,(load+phase)/576.,false));
                int next=delta(sensed.value,0);
                assert(abs(next*9-load)<=10);
                assert(w.update(dm,next-bin,now+=10));
                if(next==bin && w.seeking)assert(fabsf(w.duty())<=.30f);
                bin=next;
                assert(int32_t(w.hub)==bin);
            }
            assert(!w.seeking);
            w.drive(0,now);assert(w.duty()==0);
        }
        runs++;
    }
    printf("PASS %d phase/lash cases, %d starts/reversals, 9042 X/Y, dropout, saturation, jump, status, jitter, signed sonar, stall, CRC, address, boot, phase, wrap, sequence and timeout checks\n",runs,runs*8);
}
