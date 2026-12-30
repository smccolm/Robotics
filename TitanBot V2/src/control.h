#pragma once
#include <initializer_list>
#include <cmath>
#include <cstdint>
#include "pins.h"
#include "cooling.h"
#include "local.h"
#include "response.h"

namespace titan {
// Little-endian wire format. The radio session changes at each stop/fault.
struct Frame {
    uint32_t session, seq;
    int16_t x, y, yaw, pan, grip; // thousandths of full range
    uint8_t mode, version;
};
static_assert(sizeof(Frame) == 20, "wire layout");
enum Mode : uint8_t { STOP=0, ARM=1, DRIVE=2, INSPECTED=4, OPEN_JAWS=5 };
// S only. CHECK requires an operator to inspect/support the jaws at boot
// and after opening. HELD means unknown load, not proof of retention.
enum class Recovery : uint8_t { LEGACY, CHECK, NORMAL, HELD, WAIT, READY, OPENING };
enum Trip : uint8_t { IDLE=0, OK, LOST, SUPPLY, CURRENT, INTERLOCK, BRIDGE, BUS, STALL, HOT, RANGE, TACH_FAULT, PROBE_FAULT, HEAT_RISE, ENERGY_LIMIT, RESPONSE_FAULT };
struct Inputs {
    float volts, amps, temp, cm;
    bool run, driver, bus;
    uint32_t ticks[4];
};
inline float clamp(float n, float lo, float hi) {
    return n<lo?lo:n>hi?hi:n;
}
inline void mix(float x, float y, float w, float *out) {
    out[0]=x-y-w; out[1]=x+y+w; out[2]=x+y-w; out[3]=x-y+w;
    float scale=1;
    for(int i=0;i<4;i++) scale=fmaxf(scale,fabsf(out[i]));
    for(int i=0;i<4;i++) out[i]/=scale;
}
struct Controller {
    uint32_t session=1, sequence=0, last=0, lastTick[4]={}, counts[4]={};
    float pwm[4]={}, pan=0, grip=0;
    Frame cmd={};
    Trip state=IDLE;
    bool brake=false;
    // Only the RL809 + B23 K fixture may draw short pulses above 4.5 A.
    // Keep the budget through STOP/re-arm. Refill at 1/4 rate below 4 A.
    bool highDrain=false;
    // L is a separately qualified source and wheel stack. A one-minute
    // operating block can start only below the thermal admission limit.
    bool guarded=false, admission=true, metered=false, threeSeries=false;
    float seriesYaw=0;
    uint8_t mobilePanel=0, lateralBrake=80;
    float lateralBalance=0;
    // Z01 returns the contact latch through the actuator auxiliary pole.
    // A lost run signal during operation requires a fresh inhibited boot.
    bool loopGuard=false, returnLock=false, published=false;
    uint32_t firstPermit=0;
    // Wait through the worst screened RC check before admitting traction.
    // Discard early wheel commands so elapsed time alone cannot start a wheel.
    void confirmPower(uint32_t now){
        if(loopGuard && active() && !published){
            published=true;
            firstPermit=now;
        }
    }
    void loseReturn(uint32_t now){
        if(loopGuard)returnLock=true;
        stop(INTERLOCK,now);
    }
    // Dedicated Y target only. Never infer cell count from a depleted bus.
    // Same 3.35 V/cell floor as L. No 200 ms high-current allowance.
    void useThreeSeries() {
        useBufferedDrive(true);
        threeSeries=true;
        seriesYaw=.04f;
        highDrain=false;
    }
    void useMobilePanel(bool first=false) {
        if(threeSeries && metered && transitions==10){
            mobilePanel=first ? 1 : 2;
            lateralBrake=first ? 80 : 50;
        }
    }
    uint32_t blockStart=0;
    static constexpr float ENTRY_C=58.5f, RUN_C=65.0f;
    void useBufferedDrive(bool integrated=false) {
        metered=integrated;
        guarded=true;
        highDrain=true;
    }
    uint16_t pulseDebt=0;  // milliseconds at the recovery rate
    uint32_t pulseAt=0;
    bool wasHigh=false;
    bool overCurrent(float amps,uint32_t now) {
        if(!highDrain) return fabsf(amps)>4.5f;
        // Integrate elapsed time, including late ticks and a STOP/re-arm.
        // A late or missing sample must never add extra pulse allowance.
        if(wasHigh) {
            const uint32_t dt=now-pulseAt;
            pulseDebt=dt>=200 ? 800 : uint16_t(fminf(800,pulseDebt+4*dt));
        }
        pulseAt=now;
        wasHigh=amps>4.5f;
        if(amps < -4.5f || amps > 5.65f) return true;
        if(wasHigh) return pulseDebt>=800;
        if(amps<4 && amps>=0) pulseDebt=pulseDebt>10 ? pulseDebt-10 : 0;
        return false;
    }
    bool brakeOnChange=true;
    // Dedicated 3.3 V motor rail only. Native comparison uses the same path.
    // The 2S build always retains MAX_DUTY.
    float strafeReserve=0;
    // Qualification options for the preloaded drive on the external 3.3 V rail.
    // 1 = shorten entry to strafe. 2 = also modulate brake on entry to yaw.
    // 3 = same as 2 with four more lateral duty points.
    // 4, 5 and 6 vary the brake interval during pure yaw entry.
    // 7 shortens strafe braking to 60 ms. 8 and 9 add lateral authority.
    // 10 is the metered bearing-wheel trial on the external motor rail.
    uint8_t transitions=0, changeMs=140;
    bool yawChange=false, coastSlot=false;
    bool shorted() const { return brake && !coastSlot; }
    float limit() const {
        // Reduce lateral headroom as forward or yaw demand increases.
        const float lateral=clamp((fabsf(float(cmd.y))-fabsf(float(cmd.x))-
                                   fabsf(float(cmd.yaw)))*.001f,0,1);
        const float bonus=strafeReserve<.16f ? 0 :
            (transitions==3 ? .04f : guarded && transitions==8 ? .015f :
             guarded && transitions==9 ? .03f :
             guarded && metered && transitions==10 ? .09f : 0);
        // Extra low-rail yaw torque for Y's heavier sled. Never infer a
        // torque request from a missing encoder edge. Keep the stall timer.
        const float yaw=threeSeries && transitions==10 && strafeReserve>=.16f &&
            !cmd.x && !cmd.y ? seriesYaw*fabsf(float(cmd.yaw))*.001f : 0.f;
        // AC rear overhang increases yaw inertia and rear roller loading.
        // Keep the slew, stall cutoff, energy and current guards unchanged.
        const float extra=mobilePanel ?
            .042f + (mobilePanel==1 ? .020f : .082f)*lateral + .018f*fabsf(float(cmd.yaw))*.001f : 0.f;
        return clamp(MAX_DUTY+(clamp(strafeReserve,0,.16f)+bonus)*lateral+yaw+extra,0.f,mobilePanel==2 ? .96f : .91f);
    }
    // One outward sweep per deliberate full opening from a held grip at rest.
    Recovery recovery=Recovery::LEGACY;
    uint32_t recoveryAt=0;
    int heldWidth=-32;
    bool waiting() const {
        return recovery==Recovery::WAIT || recovery==Recovery::READY;
    }
    bool opening() const { return recovery==Recovery::OPENING; }
    // Optional T bench trial. Request PCA9685 ALL_LED_OFF_H before a
    // predictable cutoff. Never defer the independent hard inhibit.
    bool quietRequest(uint32_t now) const {
        return active() && !waiting() && (now-last>=100u ||
                (opening() && now-recoveryAt>=920u));
    }
    bool gripped=false;
    uint8_t sweep=0;
    int jawWidth(bool wide) const {
        if(opening())return heldWidth;
        const int base=int(162*grip)-32;
        if(!wide || !active() || brake || !sweep)return base;
        const int ramp=sweep<8?sweep:(sweep<=16?8:24-sweep);
        return base - ramp*7;
    }
    uint32_t brakeStart=0;
    bool active() const { return state==OK; }
    BlowerWatch blower;
    Thermometer probe;
    bool distributed=false;
    LocalScan local;
    ResponseWatch response;
    Trip responseTrip() const {
        return response.cause==ResponseWatch::NONE ? OK :
            (response.cause==ResponseWatch::ENERGY || response.cause==ResponseWatch::DUTY) ? ENERGY_LIMIT : RESPONSE_FAULT;
    }
    bool probeOK(uint32_t now) const {return distributed?local.valid(now):probe.valid(now);}
    float estimate() const {return distributed?local.peak():probe.riseEstimate();}
    float entryLimit() const {return distributed?LocalScan::ENTRY:ENTRY_C;}
    bool needsCooling() const { return metered && transitions==10; }
    Trip coolingCheck(uint32_t now) const {
        if(!needsCooling()) return OK;
        if(response.enabled && response.cause!=ResponseWatch::NONE)return responseTrip();
        if(!blower.valid(now)) return TACH_FAULT;
        if(!probeOK(now)) return PROBE_FAULT;
        if(distributed)return local.peak()>=LocalScan::LIMIT ? HOT : OK;
        if(probe.celsius()>=RUN_C) return HOT;
        if(probe.riseEstimate()>=61.f) return HEAT_RISE;
        return OK;
    }
    void stop(Trip reason,uint32_t now=0) {
        // A second STOP must preserve the pending recovery and the last
        // command. Avoid waking a stopped bridge just to brake a waiting jaw.
        const bool parked=waiting() || opening();
        if(active() && recovery==Recovery::NORMAL && (grip>0 || sweep)) {
            heldWidth=jawWidth(true);
            recovery=Recovery::HELD;
        }else if(parked)recovery=Recovery::HELD;
        published=false;
        coastSlot=yawChange=false;
        brake=active() && !parked && (reason==LOST || reason==RANGE);
        brakeStart=now;
        if(active()) { if(++session==0) session=1; sequence=0; }
        state=reason;
        for(float &u:pwm) u=0;
        cmd={}; pan=grip=0; gripped=false; sweep=0;
    }
    bool receive(const Frame &f,uint32_t now) {
        const bool special=f.mode==INSPECTED || f.mode==OPEN_JAWS;
        if(f.version!=2 || (f.mode>DRIVE && !special)) return false;
        if(f.mode==STOP) {stop(returnLock?INTERLOCK:IDLE); return true;}
        if(returnLock)return false;
        if(f.session!=session || int32_t(f.seq-sequence)<=0) return false;
        if(active() && now-last>=TIMEOUT_MS) {stop(LOST,now);return false;}
        for(auto n:{f.x,f.y,f.yaw,f.pan,f.grip}) if(n>1000||n< -1000)return false;
        if(f.grip<0)return false;
        const bool neutral=!(f.x || f.y || f.yaw || f.pan || f.grip);
        if(f.mode==INSPECTED) {
            if(!neutral || active() || brake || recovery!=Recovery::CHECK ||
               coolingCheck(now)!=OK)return false;
            recovery=Recovery::NORMAL;
            // Invalidate any ARM buffered before this confirmation.
            if(++session==0)session=1;
            sequence=0;
            return true;
        }
        if(recovery==Recovery::CHECK)return false;
        if(f.mode==OPEN_JAWS) {
            if(!neutral || !active() || recovery!=Recovery::READY)return false;
            recovery=Recovery::OPENING;
            recoveryAt=now;
        }else if(waiting() || opening()) {
            if(f.mode!=DRIVE || !neutral)return false;
            if(waiting() && now-recoveryAt>=300)recovery=Recovery::READY;
        }
        if(f.mode==ARM) {
            if(brake || active() || f.x || f.y || f.yaw || f.pan || f.grip) return false;
            const Trip gate=coolingCheck(now);
            if(gate!=OK){state=gate;return false;}
            if(needsCooling() && estimate()>entryLimit()){state=HEAT_RISE;return false;}
            if(recovery==Recovery::HELD) {
                recovery=Recovery::WAIT;
                recoveryAt=now;
            }
            state=OK; admission=true;
            for(auto &t:lastTick)t=now;
        }else if(!active())return false;
        last=now; sequence=f.seq; cmd=f;
        if(loopGuard && (!published || uint32_t(now-firstPermit)<70u)){
            cmd.x=cmd.y=cmd.yaw=0;
        }
        return true;
    }
    // One update per 10 ms. Link timeout or forward range trip shorts the windings briefly. Other faults disable the bridge.
    void tick(uint32_t now, const Inputs &in) {
        coastSlot=false;
        if(returnLock || (loopGuard && (active()||brake) && !in.run))return loseReturn(now);
        if(brake && now-brakeStart>=(active()?changeMs:250u))brake=false;
        if(response.enabled && (active() || response.started)) {
            const bool valid=in.bus && std::isfinite(in.volts) && in.volts>0 &&
                std::isfinite(in.amps) && local.paired && local.valid(now);
            response.observe(now,in.volts,in.amps,local,valid);
            if(response.cause!=ResponseWatch::NONE) {
                if(response.cause==ResponseWatch::GAP && !valid)
                    return stop(!in.bus || !std::isfinite(in.volts) || !std::isfinite(in.amps) ? BUS : PROBE_FAULT);
                return stop(responseTrip());
            }
        }
        if(!active()&&!brake) return;
        if(!in.run) return stop(INTERLOCK);
        if(!in.driver)return stop(BRIDGE);
        if(!in.bus || !std::isfinite(in.volts) || !std::isfinite(in.amps) || !std::isfinite(in.temp))return stop(BUS);
        const Trip gate=coolingCheck(now);
        if(gate!=OK)return stop(gate);
        const float temperature=needsCooling()?estimate():in.temp;
        const float maximum=threeSeries ? 12.825f : 8.55f;
        if(in.volts<(threeSeries ? 9.60f : 6.40f) || in.volts>maximum)return stop(SUPPLY);
        // N screens a 50 mV and 50 mA total measurement allowance, including
        // rounding. Apply it toward the stricter limit, including pulse debt.
        const float amps=metered ? in.amps+copysignf(.05f,in.amps) : in.amps;
        if(guarded) {
            const float margin=metered ? .05f : 0;
            const float floor=threeSeries ? 10.05f : (amps>4.5f ? 6.85f : 6.70f);
            if(in.volts < floor+margin || in.volts > maximum-margin)return stop(SUPPLY);
            if(temperature>=RUN_C)return stop(HOT);
            if(active() && (admission || now-blockStart>=60000u)) {
                if(temperature>entryLimit())return stop(HOT);
                blockStart=now;
                admission=false;
            }
        }
        if(overCurrent(amps,now))return stop(CURRENT);
        if(temperature>72)return stop(HOT);
        if(active() && now-last>=TIMEOUT_MS)return stop(LOST,now);
        if(waiting())return;
        if(opening()) {
            // Stationary wide opening from the last pulse offset. Limit the
            // change per accepted control tick even if the loop runs late.
            const uint32_t elapsed=now-recoveryAt;
            if(elapsed>=1000) {
                stop(IDLE);
                recovery=Recovery::CHECK;
                return;
            }
            const int target=elapsed<720 ? -88 : -32;
            heldWidth+=int(clamp(float(target-heldWidth),-4.f,4.f));
            return;
        }
        if(brake){
            // Never modulate link loss, range trips, release or a neutral command.
            const auto elapsed=now-brakeStart;
            coastSlot=active() && yawChange && cmd.yaw && !cmd.x && !cmd.y &&
                      elapsed<60 && ((elapsed/10)%2==1);
            sweep=0;return;
        }
        if(cmd.x>0 && (!(in.cm>21) || !std::isfinite(in.cm)))return stop(RANGE,now);
        const float x=cmd.x*.001f;
        float target[4];
        const float y=cmd.y*.001f;
        const float w=cmd.yaw*.001f;
        // Ramp out the load trim as translation becomes diagonal or the
        // operator commands rotation. Never add forward thrust.
        const float trim=mobilePanel ? lateralBalance*copysignf(
            clamp(fabsf(y)-fabsf(x)-fabsf(w),0,1),y) : 0.f;
        mix(x,y,w+trim,target);
        // Remove stored motion before a sharp vector change or stick release.
        // Test in wheel coordinates to include combined translation and rotation.
        const float ceiling=limit();
        float previous=0,projection=0;
        for(int i=0;i<4;i++){
            previous+=pwm[i]*pwm[i];
            projection+=target[i]*ceiling*pwm[i];
        }
        if(brakeOnChange && previous>.048f && projection<.21f*previous){
            const bool fitted=transitions && strafeReserve>0;
            changeMs=(fitted && !cmd.x && !cmd.yaw && std::abs(int(cmd.y))>=750)?80:140;
            yawChange=fitted && transitions>=2 && !cmd.x && !cmd.y && cmd.yaw;
            if(guarded && transitions==7 && changeMs==80) changeMs=60;
            if(mobilePanel && changeMs==80) changeMs=lateralBrake;
            if(yawChange && guarded && transitions>=4)
                changeMs=transitions==4 ? 120 : (transitions==6 ? 160 : 100);
            brake=true; brakeStart=now; sweep=0;
            for(float &u:pwm)u=0;
            return;
        }
        for(int i=0;i<4;i++){
            if(in.ticks[i]!=counts[i] || fabsf(pwm[i])<.36f)lastTick[i]=now;
            if(now-lastTick[i]>300)return stop(STALL);
            counts[i]=in.ticks[i];
            float v=target[i]*ceiling;
            if(v*pwm[i]<0)v=0; // at least one complete cycle coasting during reversal
            pwm[i]+=clamp(v-pwm[i],-.048f,.048f);
        }
        pan+=clamp(cmd.pan*.001f-pan,-.02f,.02f);
        grip+=clamp(cmd.grip*.001f-grip,-.025f,.025f);
        if(grip>=.8f)gripped=true;
        const bool rest=cmd.x==0 && cmd.y==0 && cmd.yaw==0 && previous<.001f;
        if(cmd.grip!=0 || !rest)sweep=0;
        if(grip<=.25f && cmd.grip==0 && gripped){
            gripped=false;
            if(rest)sweep=1;
        }else if(sweep && ++sweep>=24)sweep=0;
    }
};
} // namespace titan
