// Exact firmware controller, exposed to the Python rig without a second mixer.
#include "src/control.h"
#include "src/telemetry.h"
#ifdef _WIN32
#define API extern "C" __declspec(dllexport)
#else
#define API extern "C"
#endif
#include "src/axial.h"
#include "src/monitor.h"
#include "src/window.h"
#include "src/edge.h"
#include "src/b14/frame.h"
#include "src/sonar.h"
#include "src/motion.h"
#include "src/bridge_cut.h"
#include "src/bridge.h"

struct SonarBench : titan::Sonar {titan::SonarProgress progress;};
API SonarBench* make_sonar(){return new SonarBench;}
API void sonar_span(SonarBench* s,unsigned n){s->progress.span=n;}
API void free_sonar(SonarBench* s){delete s;}
API int sonar_start(SonarBench* s,uint32_t now,int high){return s->start(now,high!=0);}
API void sonar_edge(SonarBench* s,uint32_t now,int high){s->edge(now,high!=0);}
API float sonar_read(SonarBench* s,uint32_t now,uint32_t* out,
                     const titan::Controller* c,const uint32_t* ticks){
    const auto pulse=s->guardedWidth(now);
    out[0]=s->phase;out[1]=s->error;out[2]=s->width;out[3]=pulse;
    out[4]=s->valid ? now-s->accepted : UINT32_MAX;
    const auto cmd=c?c->cmd:titan::Frame{};
    const float cm=s->progress.check(pulse,s->width,s->accepted,cmd.x,cmd.y,cmd.yaw,ticks);
    out[5]=s->progress.blocked;
    return cm;
}

// Test the camera's actual admission gate without linking Arduino or Wi-Fi.
API int video_quality(const int* samples, int count){
    b14::Compression control;
    for(int i=0;i<count;++i){
        const int before=control.quality;
        const bool changed=control.adjust(samples[i]);
        if(changed!=(before!=control.quality))return -1;
    }
    return control.quality;
}
API int video_frame(const uint8_t* data, int size, int w, int h,
                    int64_t previous, int64_t stamp, int64_t now){
    b14::Gate gate;
    gate.previous=previous;
    const bool ok=gate.accept(data,size,w,h,stamp,now);
    if(gate.previous!=(ok?stamp:previous))return -1;
    return int(ok);
}
API int frame_edge(uint8_t* buf,int pan,int offset,int opening,int previous,int lastPanLow){
    return titan::jaw_edge::encode(buf,pan,offset,opening!=0,previous,uint8_t(lastPanLow));
}
API int frame_verified(uint8_t* buf,int pan,int offset,int opening,int previous,int lastPanLow){
    return titan::verified::encode(buf,pan,offset,opening!=0,previous,uint8_t(lastPanLow));
}
// Exhaust all pan commands, including transitions to and from FULL_OFF.
// STOP after the third acknowledged byte is the only split OFF field.
// ON_L/H are constant across the entire range.
API int pan_prefix_failures(int revised){
    auto width=[](uint8_t lo,uint8_t hi)->int{
        return hi&16 ? 0 : ((int(hi)*256+lo-titan::window::first)&4095);
    };
    uint8_t a[16]={},b[16]={};
    auto encode=[&](uint8_t* dest,int i,int last){
        const int pan=1100+i/2;
        if(revised)titan::verified::encode(dest,pan,0,i&1,0,uint8_t(last));
        else titan::window::frame(dest,pan,0,i&1);
    };
    int failures=0;
    for(int i=0;i<1602;i++){
        encode(a,i,147);
        for(int j=0;j<1602;j++){
            encode(b,j,a[2]);
            if(a[0]!=b[0] || a[1]!=b[1])return -1;
            const int mixed=width(b[2],a[3]);
            if(mixed!=width(a[2],a[3]) && mixed!=width(b[2],b[3]))failures++;
        }
    }
    return failures;
}
API int verify_bank(const uint8_t* wanted,const uint8_t* actual,unsigned n){
    return titan::verified::matches(wanted,actual,n);
}
API int deadline_probe(uint32_t start,uint32_t last,uint32_t poll,uint32_t resume,int cancel){
    titan::verified::PermitTimer p;
    if(!p.renew(start)||!p.renew(last))return -1;
    if(cancel)p.disable();
    const bool expired=p.expire(poll);
    const bool renewed=p.renew(resume);
    return int(expired)+2*int(renewed)+4*int(p.tripped);
}
API int verify_dwell(uint32_t now,uint32_t off,int enabled){
    return titan::verified::restart(now,off,enabled!=0);
}
API void servo_fault(titan::Controller* ctl,int bus,uint32_t now){
    ctl->stop(bus?titan::BUS:titan::INTERLOCK,now);
}
API int frame_window(uint8_t* buf,int pan,int offset,int opening){
    if(!titan::window::frame(buf,pan,offset,opening!=0))return -1;
    titan::window::channel(buf+12,titan::window::clockOn,titan::window::clockOff);
    return titan::window::prescale;
}
using namespace titan;
// Exercise the compact sensor scheduler and status serializer against a
// host-supplied register bus. No Wire, UDP or I/O on the hardware here.
// Step the production latch and permit timer with deterministic host GPIO
// levels. Events stand in for the ESP32 ISR, foreground and permit write.
struct DriverRig {
    BridgeCut cut;
    verified::PermitTimer timer;
    bool outputs=false,servos=false;
};
API DriverRig* make_driver(){return new DriverRig;}
API void free_driver(DriverRig* d){delete d;}
API int driver_event(DriverRig* d,Controller* c,uint32_t us,int op,int high){
    auto &cut=d->cut;
    auto &permit=d->timer;
    if(op==1){                             // falling edge delivered, even if line recovered
        cut.falling(permit.armed);
        d->outputs=d->servos=false;
    }else if(op==2){                       // timer samples shared fault input
        if(!high)cut.falling(permit.armed);
        if(permit.expire(us) || cut.pending || cut.locked)d->outputs=d->servos=false;
    }else if(op==3 || op==4){              // publish normal or braking outputs
        d->outputs=cut.check(us,high,true) && permit.renew(us);
        d->servos=d->outputs && op==3;
    }else if(op==5){
        permit.disable();
        d->outputs=d->servos=false;
    }else{
        const bool live=permit.armed || c->active() || c->brake;
        if(!cut.check(us,high,live)){
            if(live || cut.locked)c->stop(c->returnLock?INTERLOCK:BRIDGE,us/1000);
            permit.disable();
            d->outputs=d->servos=false;
        }
    }
    return int(d->outputs) | (int(d->servos)<<1) | (int(cut.ready)<<2) |
        (int(cut.locked)<<3) | (int(cut.pending)<<4) | (int(permit.tripped)<<5);
}
API int driver_ports(int value){
    const auto pins=bridgePWM(value,true);
    return (pins.a<<16) | pins.b;
}

struct MotionPort {
    int (*transfer)(int,int,int,uint8_t*,int);
    bool write(uint8_t a,uint8_t r,uint8_t v){return transfer(1,a,r,&v,1)==1;}
    bool read(uint8_t a,uint8_t r,uint8_t* p,uint8_t n){return transfer(0,a,r,p,n)==n;}
};
API Motion* make_motion(decltype(MotionPort::transfer) fn){
    auto *m=new Motion;
    MotionPort bus{fn};
    m->begin(bus);
    return m;
}
API void free_motion(Motion* m){delete m;}
API void motion_tick(Motion* m,uint32_t now,decltype(MotionPort::transfer) fn){
    MotionPort bus{fn};
    m->tick(bus,now);
}
API void motion_report(Motion* m,Controller* c,uint32_t now,void* out){
    Feedback rx;
    const Inputs in={11.625f,.375f,31.5f,72.25f,true,true,true,{}};
    const auto report=snapshot(*c,in,m->current(now),901,rx,now);
    memcpy(out,&report,sizeof(report));
}
API Feedback* make_feedback(uint32_t limit){return limit ? new Feedback(limit) : new Feedback;}
API void free_feedback(Feedback* f){delete f;}
API void issue_feedback(Feedback* f,Controller* c,uint32_t now,Beacon* out){*out=f->issue(*c,now);}
// Paired ADC and tach inputs for a stationary fixture, including strap checks.
API void status_sensors(Controller* c,uint32_t now,uint32_t edges) {
    const int i=c->local.channel();
    c->blower.poll(now,edges);
    c->local.accept(now,i<5 ? 2000+i*10 : (i==6 ? 4095 : 0),
                        i<5 ? 2010+i*10 : (i==7 ? 0 : 4095));
}
// Fixed sensor fixtures, real controller state and the production serializer.
API int status_fixture(Feedback* f,Controller* c,uint32_t now,void* out,int bytes){
    if(bytes!=sizeof(Status))return 0;
    const Inputs in={11.625f,-.375f,31.5f,72.25f,true,true,true,{1,2,65536,0xffffffffu}};
    const CompassSample sample={now-30,-32768,32767,-789,true,false};
    const auto report=snapshot(*c,in,sample,901,*f,now);
    memcpy(out,&report,sizeof(report));
    return int(sizeof(report));
}
API int accept_timed(Feedback* f,Controller* c,const void* p,int n,uint32_t now,int peer,int enabled){
    return f->receive(*c,p,n,now,peer!=0,enabled!=0);
}
API uint32_t echo_rejects(Feedback* f){return f->rejected;}
API uint32_t last_command(Controller* c){return c->last;}
API uint32_t accepted_sequence(Controller* c){return c->sequence;}
API int current_trip(Controller* c){return c->state;}
API Controller* make_controller() { return new Controller; }
// Host adapter for the same transaction sequence as the ESP32. The fixture
// sets the OS bit and measured register independently on each poll.
struct ProbePort {
    bool ok;
    uint16_t cfg;
    int16_t raw;
    bool start(){return ok;}
    bool config(uint16_t& value){value=cfg;return ok;}
    bool read(int16_t& value){value=raw;return ok;}
};
API int cooling_poll(Controller* q,uint32_t ms,uint32_t edges,int config,int raw){
    ProbePort p{config>=0,uint16_t(config),int16_t(raw)};
    q->blower.poll(ms,edges);
    q->probe.poll(ms,p);
    return int(q->coolingCheck(ms));
}
API void use_local(Controller* q){q->distributed=true;}
API void use_paired(Controller* q){q->distributed=q->local.paired=true;}
API void use_response(Controller* q){use_paired(q);q->response.enabled=true;}
API void use_recovery(Controller* q){use_response(q);q->recovery=Recovery::CHECK;}
API int quiet_request(Controller* q,uint32_t ms){return q->quietRequest(ms);}
API int jaw_phase(Controller* q){return int(q->recovery);}
static void metrics(const ResponseWatch& w,float* out){
    out[0]=float(w.cause);out[1]=w.total/1e6f;out[2]=w.demand/1e6f;
    out[3]=w.rise;out[4]=w.fall;
}
API void watch_values(Controller* q,float* out){
    const auto &r=q->response;
    metrics(r,out);out[5]=r.logicRise;out[6]=float(r.side);out[7]=r.busyMs*.001f;
}
API int paired_poll(Controller* q,uint32_t ms,uint32_t edges,int a,int b){
    q->blower.poll(ms,edges);
    q->local.accept(ms,a,b);
    return int(q->coolingCheck(ms));
}
API int local_command(Controller* q){return q->local.command();}
API float local_temp(Controller* q,int code){return LocalScan::temperature(code);}
API float local_reading(Controller* q,int i){return q->local.sample[i];}
API int local_poll(Controller* q,uint32_t ms,uint32_t edges,int code){
    q->blower.poll(ms,edges);
    q->local.accept(ms,code);
    return int(q->coolingCheck(ms));
}
// Fixture only. Interpolate five analog ADC levels between successive
// one-second thermal states. The firmware still clocks one mux word per tick.
static int replay(const float* levels,int seconds,float* result,bool paired,const float* meter=nullptr,float* history=nullptr,unsigned version=4) {
    Controller c;
    c.useBufferedDrive(true);
    c.transitions=10;
    c.distributed=true;
    c.local.paired=paired;
    c.response.enabled=meter!=nullptr;
    c.response.version=version;
    int stride=paired?10:5;
    uint32_t seq=0;
    int end=seconds*100;
    float peak=-100.f;
    for(int j=-50;j<end;++j) {
        uint32_t ms=uint32_t(j*10);
        c.blower.poll(ms,uint32_t((j+50)*3/2));
        unsigned i=c.local.channel();
        int code=i==6 ? 4095 : 0, other=i==7 ? 0 : 4095;
        if(i<5) {
            int tick=j>0 ? j : 0;
            const float *v=levels+stride*(tick/100)+i;
            const float fraction=.01f*(tick%100);
            code=int(v[0]+(v[stride]-v[0])*fraction);
            if(paired)other=int(v[5]+(v[stride+5]-v[5])*fraction);
        }
        c.local.accept(ms,code,other);
        if(j<0)continue;
        if(!j)c.receive({c.session,++seq,0,0,0,0,0,ARM,2},ms);
        if(j%5==0)c.receive({c.session,++seq,400,0,0,0,0,DRIVE,2},ms);
        Inputs in{7.8f,1.5f,c.estimate(),100.f,true,true,true,{ms,ms,ms,ms}};
        if(meter) {
            // Piecewise-constant demand over (t, t+1]. The measurement at
            // the right endpoint covers the preceding control interval.
            int n=(j?j-1:0)/100;
            in.volts=meter[2*n]; in.amps=meter[2*n+1];
        }
        c.tick(ms,in);
        if(meter && (!c.active() || j==end-1))metrics(c.response,result+3);
        if(history && (j%10==0 || !c.active())) {
            float *v=history+10*(j/10);
            metrics(c.response,v);
            v[5]=ms*.001f;v[6]=c.local.sample[0];v[7]=c.local.sample[5];
            v[8]=c.estimate();v[9]=in.volts*in.amps;
        }
        peak=fmaxf(peak,c.estimate());
        if(!c.active()) {
            result[0]=peak; result[1]=c.estimate(); result[2]=float(c.state);
            return j;
        }
    }
    result[0]=peak; result[1]=c.estimate(); result[2]=float(c.state);
    return end;
}
API int replay_response(const float* levels,int seconds,float* result,const float* meter,float* history,int version){
    return replay(levels,seconds,result,true,meter,history,version);
}
API int replay_local(const float* levels,int seconds,float* result) {
    return replay(levels,seconds,result,false);
}
API int replay_paired(const float* levels,int seconds,float* result) {
    return replay(levels,seconds,result,true);
}
API int cooling_waiting(Controller* q){return int(q->probe.waiting);}
API int cooling_rpm(Controller* q){return q->blower.rpm;}
API int cooling_valid(Controller* q,uint32_t ms){
    return int(q->blower.valid(ms)) | (int(q->probeOK(ms))<<1);
}
API float cooling_estimate(Controller* q){return q->estimate();}
API float cooling_temp(Controller* q){return q->distributed?q->local.peak():q->probe.celsius();}
API void confirm_power(Controller* q,uint32_t now){q->confirmPower(now);}
API void use_loop(Controller* q){q->loopGuard=true;}
API int loop_lock(Controller* q){return q->returnLock;}
API void lose_return(Controller* q,uint32_t now){q->loseReturn(now);}
API void use_mobile_panel(Controller* q,int first,float trim,int brake){
    q->useMobilePanel(first);
    if(brake>0){q->lateralBalance=trim;q->lateralBrake=brake;}
}
API void use_three_series(Controller* q,int baseline){q->useThreeSeries();if(baseline)q->seriesYaw=0;}
API void use_metered(Controller* q){q->useBufferedDrive(true);}
API int monitor_ok(int n,int maker,int die,int config,int status){
    Monitor m{n!=0};
    return m.matches(maker,die,config) && m.fresh(status) ? m.address() : 0;
}
API float monitor_amps(int n,int raw){return Monitor{n!=0}.amperes(raw);}
API void use_buffered(Controller* q){q->useBufferedDrive();}
API void use_rl809(Controller* q){q->highDrain=true;}
API void fitted_strafe(Controller* q,float reserve){q->strafeReserve=reserve;}
API void coast_comparison(Controller* q){q->brakeOnChange=false;}
API void release_controller(Controller* q) {delete q;}
API uint32_t current_session(Controller* q) {return q->session;}
API int jaw_width(Controller* q,int wide){return q->jawWidth(wide!=0);}
API void set_transitions(Controller* q,int mode) {q->transitions=mode;}
API int motor_short(Controller* q){return q->shorted();}
API int braking(Controller* q){ return q->brake; }
API int accept_frame(Controller* q, uint32_t ms, Frame* p) {return q->receive(*p,ms);}
API int advance(Controller* q,uint32_t ms, float* analog, int flags, uint32_t* ticks,float* output){
    Inputs in{analog[0],analog[1],analog[2],analog[3],bool(flags&1),bool(flags&2),bool(flags&4),{}};
    for(int i=0;i<4;i++)in.ticks[i]=ticks[i];
    q->tick(ms,in);
    for(int i=0;i<4;i++)output[i]=q->pwm[i];
    output[4]=q->pan;output[5]=q->grip;
    return int(q->state);
}
