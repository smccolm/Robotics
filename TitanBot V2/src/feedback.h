#pragma once
#include "control.h"
#include <cstring>

namespace titan {
// The station echoes the controller clock it actually sampled. No synchronized
// clock at the station and no ability to renew a drive lease on receipt alone.
struct Beacon {
    char tag[4];
    uint32_t session, ms;
};
struct TimedFrame {
    Frame frame;
    uint32_t echo;
};
static_assert(sizeof(Beacon)==12 && sizeof(TimedFrame)==24, "feedback wire layout");

struct Feedback {
    enum : uint32_t { MAX_AGE=100, ACTION_AGE=80 };
    enum : uint8_t { SLOTS=MAX_AGE/10+1 };
    uint32_t history[SLOTS]={}, session=0;
    const uint32_t maxAge;
    explicit Feedback(uint32_t age=MAX_AGE):maxAge(age) {}
    uint8_t head=0, used=0;
    uint32_t rejected=0;
    void clear() { head=used=0; }
    Beacon issue(const Controller &ctl,uint32_t now) {
        if(session!=ctl.session){clear();session=ctl.session;}
        history[head]=now;
        head=(head+1)%SLOTS;
        if(used<SLOTS)++used;
        return {{'A','L','0','3'},session,now};
    }
    // STOP and subscribe retain the original 20-byte envelope. A subscription
    // never enters Controller::receive. Motion always requires a current echo.
    bool receive(Controller &ctl,const void* data,int len,uint32_t now,
                 bool samePeer=true,bool enabled=true) {
        if(len==int(sizeof(Frame))){
            Frame stop;
            memcpy(&stop,data,sizeof(stop));
            if(stop.version!=2 || stop.mode!=STOP)return false;
            clear();
            const auto prior=ctl.session;
            ctl.receive(stop,now);
            // A STOP while still disarmed must cancel any queued ARM as well.
            if(prior==ctl.session){if(++ctl.session==0)ctl.session=1;ctl.sequence=0;}
            return true;
        }
        if(!samePeer || !enabled || len!=int(sizeof(TimedFrame)))return false;
        TimedFrame t;
        memcpy(&t,data,sizeof(t));
        if(t.frame.version!=3 || t.frame.mode==STOP || t.frame.mode==3 ||
           session!=ctl.session || t.frame.session!=session)return false;
        bool issued=false;
        for(unsigned j=0;j<used;++j)issued |= history[j]==t.echo;
        const uint32_t limit=t.frame.mode==DRIVE ? maxAge : uint32_t(ACTION_AGE);
        if(!issued || uint32_t(now-t.echo)>=limit ||
           (ctl.active() && int32_t(t.echo-ctl.last)<0)){
            ++rejected;
            return false;
        }
        t.frame.version=2;
        if(!ctl.receive(t.frame,now))return false;
        if(ctl.active())ctl.last=t.echo;
        if(t.frame.mode==ARM || session!=ctl.session)clear();
        return true;
    }
};
}
