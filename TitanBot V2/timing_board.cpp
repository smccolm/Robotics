// AX. Deterministic peripheral fixture. The unchanged setup(), loop(), frame
// writer, feedback receiver and timer callback come from the firmware build.
// No real radio, motors or board peripherals are used.
#include <algorithm>
#include <cassert>
#include <cstdio>
#include <cstring>
#include <cstdint>
#include <new>
#include <string>
#include <vector>
#include "compact_flags.h"

namespace sim {
void until(uint64_t end);
struct Event {uint64_t time; std::string name; int value;};
struct Bench {
    uint64_t us=0, poll=0, alarm=0, origin=0, start=0;
    unsigned phase=0, overhead=30, wireHz=100000;
    bool enable=false, inhibit=true, record=false, masked=false, hit=false;
    bool staticOE=true,staticEN=false,deferred=false;
    unsigned locked=0;
    int extra=0, fault=0, publications=0, writes=0, lateWrites=0;
    int64_t lastOn=-1, firstOff=-1;
    const char *point="";
    int duty[8]={};
    bool (*isr)(void*)=nullptr;
    std::vector<Event> events;
    void log(const char *key,int value=0){
        if(record)events.push_back({us-start,key,value});
    }
    void step(unsigned delta){
        const auto end=us+delta;
        while(poll && poll<=end){
            until(poll);
            poll+=alarm;
            if(!masked){
                if(locked)deferred=true;
                else isr(nullptr);
            }
        }
        until(end);
    }
    bool stretch(const char *key){
        if(hit || std::strcmp(key,point))return false;
        hit=true;log("hold",extra);
        step(extra);log("resume");return true;
    }
    void gate(bool on){
#ifndef AY_PULSE
        if(on && record){lastOn=us-start;++publications;}
#endif
        if(enable!=on){
            if(!on && record && firstOff<0)firstOff=us-start;
            log("EN",on);
        }
        enable=on;
    }
    void oe(bool level){
        if(inhibit!=level)log("OE",level);
        inhibit=level;
    }
} b;
}
using sim::b;
#define IRAM_ATTR
#ifdef _MSC_VER
#define __attribute__(spec)
#endif
constexpr int SERIAL_8N1=0;
constexpr int LOW=0,HIGH=1,INPUT=1,OUTPUT=2,FALLING=3,RISING=4,CHANGE=5,INPUT_PULLDOWN=6;
constexpr int WIFI_AP=0,TIMER_GROUP_0=0,TIMER_0=0,TIMER_ALARM_EN=1,TIMER_PAUSE=0,
    TIMER_INTR_LEVEL=0,TIMER_COUNT_UP=0,TIMER_AUTORELOAD_EN=1,ESP_INTR_FLAG_IRAM=1,ESP_OK=0;
using portMUX_TYPE=int;
constexpr int portMUX_INITIALIZER_UNLOCKED=0;
void portENTER_CRITICAL(int*){++b.locked;}
void portEXIT_CRITICAL(int*){
    assert(b.locked);
    if(!--b.locked && b.deferred){b.deferred=false;b.isr(nullptr);}
}
void portENTER_CRITICAL_ISR(int*){}
void portEXIT_CRITICAL_ISR(int*){}
#ifdef BB_FIXTURE
int64_t esp_timer_get_time();
#else
int64_t esp_timer_get_time(){return b.us;}
#endif
uint32_t millis(){return uint32_t(b.us/1000);}
uint32_t micros(){return uint32_t(b.us);}
uint32_t esp_random(){return 123;}
void esp_task_wdt_init(int,bool){}
void esp_task_wdt_add(void*){}
void esp_task_wdt_reset(){}
void delay(unsigned n){b.step(n*1000);}
void delayMicroseconds(unsigned n){b.step(n);}
struct timer_config_t { int alarm_en,counter_en,intr_type,counter_dir,auto_reload,divider; };
int timer_init(int,int,timer_config_t *cfg){assert(cfg->divider==80);return ESP_OK;}
int timer_set_counter_value(int,int,int){return ESP_OK;}
int timer_set_alarm_value(int,int,int interval){b.alarm=interval;return ESP_OK;}
int timer_enable_intr(int,int){return ESP_OK;}
int timer_isr_callback_add(int,int,bool(*fn)(void*),void*,int){b.isr=fn;return ESP_OK;}
int timer_start(int,int){b.poll=b.us+b.alarm+b.phase;return ESP_OK;}
struct Gate {
    bool on;
    void operator=(uint32_t value){assert(value==(1u<<8));b.gate(on);}
};
struct Servo {
    struct Bit {
        bool high;
        void operator=(uint32_t value){assert(value==(1u<<15));b.oe(high);}
    } data;
};
struct MatrixRoute {
    uint32_t value=1280;
    void operator=(uint32_t word);
};
struct {
    struct {MatrixRoute val;} func_out_sel_cfg[48];
    struct {operator uint32_t() const {return uint32_t(b.enable)<<8;}} in;
    struct {
        struct {
            operator uint32_t() const {return (1u<<7)|(1u<<8)|(uint32_t(b.inhibit)<<15);}
        } val;
    } in1;
    Gate out_w1ts{true},out_w1tc{false};
    Servo out1_w1ts{{true}},out1_w1tc{{false}};
} GPIO;
void pinMode(int,int){}
void attachInterrupt(int,void(*)(),int){}
void attachInterruptArg(int,void(*)(void*),void*,int){}
bool digitalRead(int pin){return (GPIO.in1.val>>(pin-32))&1;}
void digitalWrite(int pin,int level){
    if(pin==8)b.gate(b.staticEN=level!=0);
    if(pin==47)b.oe(b.staticOE=level!=0);
}
int ledcSetup(int,int f,int bits){assert(bits==10);return f;}
void ledcAttachPin(int,int){}
void ledcWrite(int k,int d){
    assert(k>=0 && k<8 && d>=0 && d<=1023);
    if(k==0)b.stretch("pwm");
    if(k==7)b.stretch("lastPin");
    if(b.record){
        b.writes++;
        if(d && b.enable && b.us-b.start>=10000)++b.lateWrites;
    }
    b.duty[k]=d;
    if(k==7)b.log("PWM",b.duty[0]-b.duty[1]);
    b.step(3);
}
struct Console {
    void setTxBufferSize(int){}
    template<class... T> void begin(T...){}
    template<class... T> void printf(T...){}
    int availableForWrite(){return 1024;}
    void println(const char*){b.step(30);}
} Serial,Serial1;
struct Wifi {
    void mode(int){}
    bool softAP(const char*,const char*,int,bool,int){return true;}
} WiFi;
using IPAddress=uint32_t;
struct WiFiUDP {
    unsigned length=0,tx=0,sent=0;
    uint8_t packet[64]={},reply[256]={};
    bool begin(int){return true;}
    bool beginPacket(IPAddress,uint16_t){return true;}
    int parsePacket(){b.step(20);return length;}
    uint16_t remotePort(){return 7801;}
    IPAddress remoteIP(){return 1;}
    void flush(){length=0;}
    int read(uint8_t *dst,unsigned n){
        b.stretch("receive");
        assert(length==n);memcpy(dst,packet,n);return n;
    }
    void write(const uint8_t *p,unsigned n){
        assert(n<=sizeof(reply));memcpy(reply,p,n);tx=n;
    }
    void endPacket(){++sent;b.stretch("feedback");b.step(100);b.log("UDP",tx);}
    template<class T> void queue(const T& x){
        assert(sizeof(x)<=sizeof(packet));memcpy(packet,&x,sizeof(x));length=sizeof(x);
    }
};
struct WirePort {
    uint8_t address=0,n=0,p=0,buf[32]={},bank[128][256]={};
    void begin(int,int,unsigned hz){b.wireHz=hz;}
    void setTimeOut(int){}
    void beginTransmission(int a){address=a;n=0;}
    int write(int d){buf[n++]=uint8_t(d);return 1;}
    unsigned write(const uint8_t *q,unsigned count){
        assert(count+n<=sizeof(buf));memcpy(buf+n,q,count);n+=count;return count;
    }
    bool transfer(const char*name,int bytes){
        b.log(name,bytes);
        b.step((9000000u*bytes+b.wireHz-1)/b.wireHz+b.overhead);
        const bool pause=b.stretch(name);
        b.log("idle");
        return !(pause && b.fault==1);
    }
    int endTransmission(bool stop=true){
        if(!stop){assert(n==1);return 0;}
        if(!transfer(address==0x60?"write":"config",n+1))return 2;
        for(int i=1;i<n;++i)bank[address][uint8_t(buf[0]+i-1)]=buf[i];
        return 0;
    }
    int requestFrom(uint8_t a,uint8_t count){
        assert(address==a && n==1 && count<=sizeof(buf));
        const uint8_t reg=buf[0];p=0;
        const char* name=a==0x60?"verify":a==0x44?(reg==6?"ready":reg==2?"volts":"amps"):
            a==0x48?"probeA":a==0x4a?"probeB":"motion";
        if(!transfer(name,count+3))return 0;
        if(a==0x44 || a==0x48 || a==0x4a){
            assert(count==2);
            uint16_t v;
            if(a==0x44){
                // Fixed 11.4 V and 0.4 A. Fresh status every scan.
                switch(reg){
                    case 0xfe:v=0x5449;break;
                    case 0xff:v=0x2270;break;
                    case 0:v=0x6127;break;
                    case 6:v=8;break;
                    case 2:v=9120;break;
                    case 1:v=320;break;
                    default:assert(false);return 0;
                }
            }else{
                const int ch=((reg>>6)&1)|((reg>>3)&6);
                v=ch<5?2048:(ch==6 || (ch==5 && a==0x4a))?4095:0;
            }
            buf[0]=v>>8;buf[1]=v&255;
        }else{
            assert(a==0x60 || a==0x6b || a==0x1e);
            uint8_t base=a==0x1e?(reg&0x7f):reg;
            for(int i=0;i<count;++i)buf[i]=bank[a][uint8_t(base+i)];
            if(b.fault==2 && b.hit && a==0x60)buf[5]^=1;
        }
        return count;
    }
    int read(){return buf[p++];}
} Wire;
#ifdef AY_PULSE
#include "pulse_board.h"
#ifdef BB_FIXTURE
int64_t esp_timer_get_time(){return slow.frozenTime<0?b.us:slow.frozenTime;}
#endif
#else
void sim::until(uint64_t end){b.us=end;}
#endif
#include "main.cpp"

namespace sim {
void boot(uint64_t origin,unsigned phase){
#ifdef BB_FIXTURE
    guardRTC={};
    slow.expiry=slow.fed=slow.event=slow.feeds=0;
    slow.frozenTime=-1;
#endif
    b=Bench{};b.origin=b.us=origin;b.phase=phase;
    GPIO={};
#ifdef AY_PULSE
    MCPWM0=Group{};
#endif
    Wire=WirePort{};
    Wire.bank[0x6b][0x0f]=0x6c;Wire.bank[0x6b][0x1e]=2;
    Wire.bank[0x1e][0x0f]=0x3d;Wire.bank[0x1e][0x27]=8;
    udp=WiFiUDP{};ctl=Controller{};
    feedback.~Feedback();new (&feedback) Feedback{};
    peer=port=prev=lastPing=lastReport=0;
    lastPanLow=disabledAt=0;previousOffset=verified::idle;
    requested=failedBank=returnFell=contactOpened=fullStatus=ready=false;
    permit={};bridgeCut={};ranger={};sonarProgress={};
    for(auto &count:counts)count=0;
    fanEdges=0;
#ifdef AX_WINDOW
    driveWindow={};
#endif
    setup();
#ifdef BB_FIXTURE
    if(!ready)return;
#endif
#ifdef AY_PULSE
    if(!startupFault)
#endif
    assert(ready && !b.enable && b.inhibit && b.isr);
    Frame subscribe{};subscribe.version=2;subscribe.mode=3;udp.queue(subscribe);
}
void inputs(){
    fanEdges=uint32_t((b.us-b.origin)*3/20000);
    for(unsigned i=0;i<4;i++)if(b.enable && b.duty[2*i]!=b.duty[2*i+1])
        counts[i]=uint32_t((b.us-b.origin)/40000);
}
void period(){
    auto start=b.us;
    inputs();loop();
    assert(b.us-start<10000);
    b.step(unsigned(10000-(b.us-start)));
}
void send(uint8_t mode,int x=0){
    Beacon echo{};
    assert(udp.tx==sizeof(Beacon)||udp.tx==sizeof(Status));
    memcpy(&echo,udp.reply,sizeof(echo));
    assert(echo.session==ctl.session);
    TimedFrame packet{};
    auto &f=packet.frame;
    f.version=3;f.mode=mode;f.seq=ctl.sequence+1;f.session=echo.session;
    f.x=int16_t(x);packet.echo=echo.ms;
    udp.queue(packet);
}
void run(const std::string& path,const char *point,int us,int fault,int phase,
         unsigned overhead,int masked,uint64_t origin,bool trace){
#ifdef BB_FIXTURE
    slow=SlowClock{};
    RTCCNTL=RtcRegs{};
#endif
    boot(origin,phase);
    for(int i=0;i<55;i++)period();
    assert(ctl.blower.valid(millis()) && ctl.local.valid(millis()));
    send(INSPECTED);period();assert(ctl.recovery==Recovery::NORMAL);
    send(ARM);
    if(path!="arm"){
        period();assert(ctl.active() && b.enable && !b.inhibit);
        for(int i=0;i<17;++i){
            send(DRIVE,-600);period();
            assert(ctl.active() && !ctl.brake && b.enable && !b.inhibit);
        }
        assert(b.duty[0]<b.duty[1]);
        if(path=="silence" || path=="expiry" || path=="lost"){
            // Leave the last command at 150 ms when the test scan starts.
            while(uint32_t(millis()-ctl.last)<150)period();
            assert(uint32_t(millis()-ctl.last)==150);
            if(path=="lost")period();
        }else if(path=="brake"){
            send(DRIVE,0);
        }else if(path=="range"){
            // Forward requested with no valid sonar return.
            send(DRIVE,500);
        }else if(path=="motion"){
            while(uint32_t(millis()-motion.last.ms)<50){send(DRIVE,-600);period();}
            send(DRIVE,-600);
        }else if(path=="stop"){
            Frame stop{};stop.version=2;stop.mode=STOP;udp.queue(stop);
        }else send(DRIVE,-600);
    }
    b.record=true;b.start=b.us;b.overhead=overhead;
    b.masked=masked==1;b.extra=us;b.point=point;b.fault=fault;
    const auto startAge=millis()-ctl.last;
    b.log("EN",b.enable);b.log("OE",b.inhibit);b.log("PWM",b.duty[0]-b.duty[1]);
    inputs();loop();
    if(masked==2)b.masked=true;
    if(path=="silence" && b.us-b.start<40000)b.step(unsigned(40000-(b.us-b.start)));
    if(*point && !b.hit){
        std::fprintf(stderr,"Point absent %s %s %d state %d\n",path.c_str(),point,us,int(ctl.state));
        std::abort();
    }
    auto elapsed=b.us-b.start;
    // Deadline of the command in force at entry, relative to the trace.
    long long remaining=1000LL*(160LL-startAge)-int(b.start%1000);
    std::printf("%s,%s,%d,%d,%d,%u,%d,%llu,%u,%llu,%d,%lld,%lld,%d,%d,%d,%d,%d,%d,%d,%d,%llu,%lld,%d",
        path.c_str(),point,us,fault,phase,overhead,int(masked),
        (unsigned long long)origin,startAge,(unsigned long long)elapsed,b.publications,
        (long long)b.lastOn,(long long)b.firstOff,int(b.enable),int(b.inhibit),int(ctl.state),
        int(ctl.brake),int(permit.tripped),int(failedBank),b.lateWrites,int(ctl.sequence),static_cast<unsigned long long>(b.start),remaining,b.duty[0]-b.duty[1]);
    if(trace)for(const auto&e:b.events)
        std::printf(";%llu,%s,%d",(unsigned long long)e.time,e.name.c_str(),e.value);
    std::puts("");
}

// Run the actual outer loop without assuming evenly spaced polls. A test
// station returns the newest echo on the next invocation. No radio jitter.
void train(unsigned overhead,unsigned phase,uint64_t origin){
#ifdef BB_FIXTURE
    slow=SlowClock{};
    RTCCNTL=RtcRegs{};
#endif
    boot(origin,phase);
    for(int i=0;i<55;i++)period();
    send(INSPECTED);period();
    send(ARM);period();
    assert(ctl.active() && b.enable && !b.inhibit);
    b.overhead=overhead;
    const uint64_t start=b.us;
    unsigned scans=0,late=0,slots=0,fastest=1000000,slowest=0,maxWork=0,maxPublish=0;
    uint64_t previous=0;
    unsigned issued=0;
    while(b.us-start<60000000 && ctl.active()){
        const uint64_t begin=b.us;
        const auto last=prev;
        if(issued!=udp.sent){
            issued=udp.sent;send(DRIVE,-600);
        }
        inputs();loop();
        const unsigned work=unsigned(b.us-begin);
        if(prev!=last){
            if(previous){
                const unsigned period=unsigned(begin-previous);
                fastest=std::min(fastest,period);
                slowest=std::max(slowest,period);
                if(period>=11000)++slots;
            }
            previous=begin;
            ++scans;
            if(work>10000)++late;
            if(b.enable){
                const unsigned publication=uint32_t(permit.stamp-uint32_t(begin));
                maxPublish=std::max(maxPublish,publication);
            }
            maxWork=std::max(maxWork,work);
        }
    }
    const uint64_t duration=b.us-start;
    const bool on=b.enable;
    const auto trip=ctl.state;
    Frame stop{};stop.version=2;stop.mode=STOP;udp.queue(stop);
    const auto stopAt=b.us;
    inputs();loop();assert(!b.enable && b.inhibit);
    std::printf("%u,%u,%llu,%llu,%u,%u,%u,%u,%u,%u,%u,%d,%d,%llu\n",overhead,phase,
        (unsigned long long)origin,(unsigned long long)duration,scans,late,slots,scans<2?0:fastest,
        slowest,maxWork,maxPublish,int(trip),int(on),(unsigned long long)(b.us-stopAt));
}
#ifdef AY_PULSE
void resume(unsigned pause,bool near,bool stop,bool interruptFirst){
    boot(0,0);
    for(int i=0;i<55;i++)period();
    send(INSPECTED);period();send(ARM);period();
    for(int i=0;i<17;i++){send(DRIVE,-600);period();}
    if(near)while(uint32_t(millis()-ctl.last)<150)period();
    else send(DRIVE,-600);
    b.start=b.us;b.record=true;
    inputs();loop();
    b.masked=true;
    assert(b.enable && !b.inhibit && b.lastOn>=0);
    const uint64_t gap=b.start+b.lastOn+pause;
    assert(gap>b.us); b.step(unsigned(gap-b.us));
    const bool dropped=!b.enable && b.inhibit;
    b.masked=false;
    if(interruptFirst)b.isr(nullptr);
    if(stop){Frame f{};f.version=2;f.mode=STOP;udp.queue(f);}
    for(int i=0;i<6;i++){
        inputs();loop();
        if(i==2)send(ARM);
        b.step(10000);
    }
    int woke=0;
    for(const auto &e:b.events)if(e.name=="EN" && e.value && b.start+e.time>=gap)++woke;
    std::printf("%u,%d,%d,%d,%d,%d,%d,%d,%d\n",pause,int(near),int(stop),int(interruptFirst),int(dropped),woke,int(permit.tripped),int(b.enable),int(b.inhibit));
}
#endif
#ifdef AY_PULSE
// Exercise the production publication, emergency cuts and boot diagnostics.
// Negative controls keep the raw data, including outputs that stay high.
void challenge(const char* what,int rate,unsigned phase){
    const std::string kind(what);
    startupFault=kind=="no_sync_boot"?1:kind=="no_compare_boot"?2:
        kind=="halt_boot"?3:kind=="half_rate_boot"?4:kind=="double_rate_boot"?5:
        kind=="slow_boot"?6:kind=="fast_boot"?7:0;
    boot(0,phase);
    if(startupFault){
        if(ready)std::fprintf(stderr,"Startup accepted %s\n",what);
        assert(!ready && !b.enable && b.inhibit && !b.isr);
        for(int i=0;i<55;i++)period();
        send(INSPECTED);period();send(ARM);period();send(DRIVE,-600);period();
        assert(!ctl.active() && !b.enable && b.inhibit);
        std::printf("%s,%d,%u,0,0,0,0,0,0,0,1,0,0,0,0\n",what,MCPWM0.frozen?0:int(MCPWM0.rate),phase);
        return;
    }
    for(int i=0;i<55;i++)period();
    send(INSPECTED);period();send(ARM);period();
    for(int i=0;i<17;i++){send(DRIVE,-600);period();}
    assert(ctl.active() && b.enable && !b.inhibit);
    if(kind=="expiry")while(uint32_t(millis()-ctl.last)<150)period();
    else send(DRIVE,kind=="braking"?500:-600);
    b.record=true;b.start=b.us;
    MCPWM0.ignoreSync=kind=="ignore_sync";
    MCPWM0.frozen=kind=="halt_refresh";
    inputs();loop();
    if(kind=="ignore_sync" || kind=="halt_refresh"){
        assert(permit.tripped && !b.enable && b.inhibit && !ctl.active());
        send(ARM);period();
        assert(!b.enable && b.inhibit);
    }else{
        assert(b.enable && b.inhibit==(kind=="braking"));
    }
    const auto end=driveWindow.liveEnd;
    const auto on=b.lastOn;
    const auto budget=end>b.start?end-b.start:0;
    const auto remaining=end>b.start?std::min<uint64_t>(budget,uint64_t(on)+19000):0;
    // Shift the unserviced peripheral immediately after the refresh. Rate
    // error is an input disturbance, independent of CPU clock and phase.
    b.masked=kind!="serviced";
    MCPWM0.rate=rate;
    MCPWM0.residue=(phase%1000)*1000;
    MCPWM0.lostCompare=kind=="no_compare";
    MCPWM0.frozen=MCPWM0.frozen || kind=="halt_all" || kind=="serviced" || kind=="direct_cut";
    if(kind=="direct_cut"){
        b.step(250);bridgeFell();
    }
    b.step(250000);
    int rises=0,highOE=0,compares=0,peaks=0,restarts=0;
    bool fell=false;
    for(auto &e:b.events){
        if(e.name=="EN"){
            if(e.value){rises++;if(fell)restarts++;}
            else fell=true;
        }
        if(e.name=="OE" && e.value)highOE++;
        if(e.name=="compare")compares++;
        if(e.name=="peak")peaks++;
    }
    assert(!restarts && !rises);
    assert(kind=="halt_all"?b.enable && !b.inhibit:!b.enable && b.inhibit);
    std::printf("%s,%d,%u,%d,%lld,%llu,%lld,%d,%d,%d,%d,%d,%d,%d,%d\n",what,MCPWM0.frozen?0:rate,phase,
        int(ready),end?(long long)on:-1LL,(unsigned long long)remaining,(long long)b.firstOff,
        compares,peaks,int(b.enable),int(b.inhibit),restarts,int(permit.tripped),int(bridgeLatched()),highOE);
}
#endif
}
#ifdef BB_FIXTURE
#include "rtc_trials.h"
#endif
int main(int argc,char **argv){
#ifdef BB_FIXTURE
    if(argc==2 && !std::strcmp(argv[1],"rtc"))return sim::rtcTrials();
#endif
#ifdef AY_PULSE
    if(argc==2 && !std::strcmp(argv[1],"resume")){
        for(unsigned pause:{4000u,6000u,10000u,14000u,16000u,18744u,19000u,21000u,30000u,40000u,180000u,250000u}){
            for(bool near:{false,true})for(bool stop:{false,true})for(bool first:{false,true})sim::resume(pause,near,stop,first);
        }
        return 0;
    }
    if(argc==2 && !std::strcmp(argv[1],"challenge")){
        for(const char *name:{"no_sync_boot","no_compare_boot","halt_boot","half_rate_boot","double_rate_boot","slow_boot","fast_boot"})
            sim::challenge(name,1000000,0);
        for(unsigned phase=0;phase<1000;phase+=10){
            for(const char *name:{"no_compare","halt_all","serviced","direct_cut","ignore_sync","halt_refresh"})
                sim::challenge(name,1000000,phase);
            for(int rate:{990000,999000,1000000,1001000,1010000})
                for(const char *name:{"drive","braking","expiry"})sim::challenge(name,rate,phase);
        }
        return 0;
    }
#endif
    if(argc==2 && !std::strcmp(argv[1],"train")){
        for(unsigned usec:{0u,30u,70u,150u,250u,400u,650u,800u})
            for(unsigned phase:{0u,250u,500u,750u})
                for(auto epoch:{0ULL,1000ULL*4294967296ULL-30000000ULL})sim::train(usec,phase,epoch);
        return 0;
    }
    // Independent scheduler phase, tick rollover, successful-but-late I/O
    // and read failures. Elapsed wall time is synthetic throughout.
    char path[32],point[32];
    int us,fault,phase,overhead,masked,trace;
    unsigned long long origin;
    while(std::scanf("%31s %31s %d %d %d %d %d %llu %d",path,point,&us,&fault,&phase,&overhead,&masked,&origin,&trace)==9)
        sim::run(path,*point=='-'?"":point,us,fault,phase,overhead,masked,origin,trace);
}
