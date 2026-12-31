// Titan V2 bench firmware for ESP32-S3-DevKitC-1U-N16R8. Boots inhibited.
// No movement unless the lid interlock, monitor, fresh neutral arm and drive frames agree.
#include "control.h"
#ifdef LEE4195
#include <Arduino.h>
#include "../compact4195/firmware/dual.h"
q4195::Link axles[2];
static q4195::Wheel &loadWheel(int i){return axles[i/2].wheel[i%2];}
static void drainAxles(uint32_t now,bool enabled){
    for(int i=0;i<2;++i){
        HardwareSerial &uart=i?Serial2:Serial;
        auto &link=axles[i];
        if(enabled && !link.ready(now))link.failed=true;
        for(int n=0;n<64 && uart.available();++n)
            link.feed(uint8_t(uart.read()),i?'R':'F',now,enabled);
    }
}
#endif
#ifdef COMMAND_FEEDBACK
#include "telemetry.h"
#include "sonar.h"
#include "motion.h"
#include "bridge_cut.h"
#include "drive_window.h"
#endif
#ifdef FRAME_WINDOW
#include "window.h"
#ifdef VERIFIED_PWM
#include "verified.h"
#ifdef JAW_EDGE
#include "edge.h"
#endif
int previousOffset=titan::verified::idle;
uint8_t lastPanLow=0;
bool failedBank=false;
#include "driver/timer.h"
#include "soc/gpio_struct.h"
#include "esp_timer.h"
#endif
#ifdef EARLY_PWM_OFF
#error "ALL_LED_OFF would also remove the U frame clock"
#endif
#endif
#include "monitor.h"
#include "bridge.h"
#if defined(EXTERNAL_MOTOR_3V3) || defined(LEE4195)
constexpr bool slowDecay=true;
#else
constexpr bool slowDecay=false;
#endif
#include <Arduino.h>
#include <Wire.h>
#include <WiFi.h>
#include <WiFiUdp.h>
#include <esp_task_wdt.h>
using namespace titan;
Controller ctl;
WiFiUDP udp;
IPAddress peer; uint16_t port=0;
#ifdef COMMAND_FEEDBACK
Feedback feedback;
bool fullStatus=false;
template<class T> void sendFeedback(const T &packet){
    if(udp.beginPacket(peer,port)){
        udp.write(reinterpret_cast<const uint8_t*>(&packet),sizeof(packet));
        udp.endPacket();
    }
}
#endif
constexpr uint8_t motor[8]={PIN_FL_A,PIN_FL_B,PIN_FR_A,PIN_FR_B,PIN_RL_A,PIN_RL_B,PIN_RR_A,PIN_RR_B};
constexpr uint8_t enc[4]={PIN_ENC_FL,PIN_ENC_FR,PIN_ENC_RL,PIN_ENC_RR};
volatile uint32_t counts[4]={}, fanEdges=0;
#ifdef COMMAND_FEEDBACK
static portMUX_TYPE pingMux=portMUX_INITIALIZER_UNLOCKED;
static Sonar ranger;
static SonarProgress sonarProgress;
#else
volatile uint32_t rise=0,echo=0,stamp=0;
#endif
#ifdef N_MONITOR
constexpr Monitor monitor{true};
#else
constexpr Monitor monitor{false};
#endif
constexpr uint8_t INA=monitor.address(), TEMP=0x49;
#ifndef COMMAND_FEEDBACK
constexpr uint8_t IMU=0x68, MAG=0x0d;
#endif
#ifdef JAW_EDGE
#ifndef RUN_RETURN
#error AA01 requires Z02 and return monitoring
#endif
constexpr uint8_t PCA=jaw_edge::address;
#else
constexpr uint8_t PCA=0x40;
#endif
void IRAM_ATTR edge(void* arg){++counts[uintptr_t(arg)];}
// Latch even a brief disconnect between 100 Hz polls. A new neutral ARM
// is required after the loop observes any falling contact.
volatile bool contactOpened=false;
#ifdef RUN_RETURN
#ifndef THREE_SERIES
#error Z01 requires the protected Y configuration
#endif
volatile bool returnFell=false;
void IRAM_ATTR opened();
#else
void IRAM_ATTR opened(){contactOpened=true;}
#endif
void IRAM_ATTR fan(){++fanEdges;}
#ifdef COMMAND_FEEDBACK
static_assert(PIN_ECHO3==41,"Recheck sonar GPIO bank");
static inline __attribute__((always_inline)) bool echoHigh(){
    return (GPIO.in1.val & (1u<<(PIN_ECHO3-32)))!=0;
}
void IRAM_ATTR ping(){
    portENTER_CRITICAL_ISR(&pingMux);
    ranger.edge(uint32_t(esp_timer_get_time()),echoHigh());
    portEXIT_CRITICAL_ISR(&pingMux);
}
static float guardedRange(){
    portENTER_CRITICAL(&pingMux);
    const auto pulse=ranger.guardedWidth(micros());
    const auto width=ranger.width, stamp=ranger.accepted;
    portEXIT_CRITICAL(&pingMux);
    const uint32_t wheels[]={counts[0],counts[1],counts[2],counts[3]};
    return sonarProgress.check(pulse,width,stamp,ctl.cmd.x,ctl.cmd.y,ctl.cmd.yaw,wheels);
}
#else
void IRAM_ATTR ping(){
    const uint32_t now=micros();
    if(digitalRead(PIN_ECHO3))rise=now;
    else if(now-rise>100 && now-rise<24000) {echo=now-rise;stamp=now;}
}
#endif
bool write8(uint8_t addr,uint8_t reg,uint8_t value) {
    Wire.beginTransmission(addr);Wire.write(reg);Wire.write(value);return Wire.endTransmission()==0;
}
#ifdef COMMAND_FEEDBACK
Motion motion;
struct MotionBus {
    bool write(uint8_t address,uint8_t reg,uint8_t value){return write8(address,reg,value);}
    bool read(uint8_t address,uint8_t reg,uint8_t *data,uint8_t n){
        Wire.beginTransmission(address);
        const bool queued=Wire.write(reg)==1;
        if(Wire.endTransmission(false)!=0 || !queued || Wire.requestFrom(address,n)!=n)return false;
        for(uint8_t k=0;k<n;k++){
            const int value=Wire.read();
            if(value<0)return false;
            data[k]=uint8_t(value);
        }
        return true;
    }
} motionBus;
#endif
bool read16(uint8_t addr,uint8_t reg,int16_t &out,bool le=false){
    Wire.beginTransmission(addr);Wire.write(reg);
    if(Wire.endTransmission(false) || Wire.requestFrom(addr,uint8_t(2))!=2)return false;
    uint8_t a=Wire.read(),b=Wire.read();out=le?(b<<8)|a:(a<<8)|b;
    return true;
}
#ifdef FRAME_WINDOW
bool writeFrame(int pan,int offset,bool opening,bool setup=false){
    uint8_t buf[16];
#ifdef VERIFIED_PWM
#ifdef JAW_EDGE
    const int candidate=jaw_edge::encode(buf,pan,offset,opening,previousOffset,lastPanLow);
#else
    const int candidate=verified::encode(buf,pan,offset,opening,previousOffset,lastPanLow);
#endif
    if(candidate==verified::idle)return false;
#else
    if(!window::frame(buf,pan,offset,opening))return false;
    if(setup)window::channel(buf+12,window::clockOn,window::clockOff);
#endif
    const size_t n=setup?16:12;
    Wire.beginTransmission(PCA);
    Wire.write(uint8_t(6));
    const bool queued=Wire.write(buf,n)==n;
    if(Wire.endTransmission()!=0 || !queued)return false;
#ifdef VERIFIED_PWM
    // Always compare LED0..LED3. A correct readback does not by itself
    // establish which pulse reached the decoder during the transaction.
    uint8_t actual[16];
    Wire.beginTransmission(PCA);
    Wire.write(uint8_t(6));
    if(Wire.endTransmission(false)!=0 || Wire.requestFrom(PCA,uint8_t(16))!=16)return false;
    for(unsigned i=0;i<16;i++)actual[i]=Wire.read();
    if(!verified::matches(buf,actual,16))return false;
    lastPanLow=buf[2];
    if(!setup)previousOffset=candidate;
#else
    if(!setup)return true;
    Wire.beginTransmission(PCA);Wire.write(uint8_t(6));
    if(Wire.endTransmission(false)!=0 || Wire.requestFrom(PCA,uint8_t(n))!=n)return false;
    for(size_t i=0;i<n;i++)if(Wire.read()!=buf[i])return false;
#endif
    return true;
}
#else
bool servo(uint8_t ch,int us){
    // Keep command pulse edges separated within each 20 ms frame.
    // This does not cap servo stall current.
    const uint16_t on=uint16_t(ch)*1365;
    const uint16_t off=(on+(us*4096L+10000)/20000)&4095;
    Wire.beginTransmission(PCA);Wire.write(uint8_t(6+4*ch));
    for(int v:{int(on&255),int(on>>8),int(off&255),int(off>>8)})Wire.write(uint8_t(v));
    return Wire.endTransmission()==0;
}
#endif
struct TemperaturePort {
    bool write(uint16_t word) {
        Wire.beginTransmission(TEMP);
        Wire.write(uint8_t(1));
        Wire.write(uint8_t(word>>8));
        Wire.write(uint8_t(word));
        return Wire.endTransmission()==0;
    }
    bool start(){return write(Thermometer::START_CFG);}
    bool config(uint16_t &value) {
        int16_t word=0;
        const bool ok=read16(TEMP,1,word);
        value=uint16_t(word);
        return ok;
    }
    bool read(int16_t &value){return read16(TEMP,0,value);}
} thermometer;

bool setupMonitor(){
    int16_t maker=0, die=0, config=0;
    return read16(INA,0xfe,maker) && read16(INA,0xff,die) &&
           read16(INA,0,config) && monitor.matches(maker,die,config);
}
bool setupPca(){
#ifdef FRAME_WINDOW
    // NXP PCA9685 MODE1. Select the external 24.576 MHz reference while
    // asleep. EXTCLK is sticky. A controller-only reset may leave it set.
    if(!write8(PCA,0,0x30)||!write8(PCA,0,0x70)||
       !write8(PCA,254,window::prescale)||!write8(PCA,1,4)||
       !write8(PCA,0,0x60))return false;
    delay(1);
    int16_t mode;
    if(!read16(PCA,0,mode)|| (uint16_t(mode)&0x7fff)!=0x6004)return false;
    // If previously in restart state, resume before rewriting channel data.
    if((uint16_t(mode)&0x8000) && !write8(PCA,0,0xe0))return false;
#ifdef VERIFIED_PWM
    Wire.beginTransmission(PCA); Wire.write(uint8_t(254));
    if(Wire.endTransmission(false)!=0 || Wire.requestFrom(PCA,uint8_t(1))!=1 ||
       Wire.read()!=window::prescale)return false;
#endif
    return writeFrame(1500,0,false,true);
#else
    // Internal 25 MHz oscillator. Prescale 121 gives approximately 50 Hz.
    if(!write8(PCA,0,0x30)||!write8(PCA,254,121)||!write8(PCA,1,4)||!write8(PCA,0,0x20))return false;
    delay(1);
    return servo(0,1500)&&servo(1,1500)&&servo(2,1500);
#endif
}
#ifdef FRAME_WINDOW
// Require a full off dwell after deassertion. A short restart can leave
// the Schmitt input just above its falling threshold, defeating the guard.
bool requested=false;
uint32_t disabledAt=0;
#endif
#ifdef COMMAND_FEEDBACK
#include "pulse_permit.h"
#ifdef RTC_BACKSTOP
#include "rtc_guard.h"
static RtcGuard guardRTC;
#endif
#endif
void stopServos(){
#ifdef COMMAND_FEEDBACK
    pulse::servoOff();
#else
    digitalWrite(PIN_SERVO_OE,HIGH);
#endif
#ifdef FRAME_WINDOW
    if(requested){requested=false;disabledAt=millis();}
#ifdef VERIFIED_PWM
    previousOffset=verified::idle;
#endif
#endif
}
#ifdef VERIFIED_PWM
static_assert(PIN_ENABLE==8 && PIN_SERVO_OE==47,"Recheck ISR GPIO banks");
static portMUX_TYPE permitMux=portMUX_INITIALIZER_UNLOCKED;
static verified::PermitTimer permit;
static inline __attribute__((always_inline)) void revoke(){
#ifdef COMMAND_FEEDBACK
    pulse::cut();
#ifdef RTC_BACKSTOP
    guardRTC.retiring();
#endif
#else
    GPIO.out_w1tc=1u<<PIN_ENABLE;
    GPIO.out1_w1ts.data=1u<<(PIN_SERVO_OE-32);
#endif
}
#ifdef COMMAND_FEEDBACK
static_assert(PIN_FAULT_N==40,"Recheck driver input bank");
static BridgeCut bridgeCut;
static DriveWindow driveWindow;
static inline __attribute__((always_inline)) bool faultHigh(){
    return (GPIO.in1.val & (1u<<(PIN_FAULT_N-32)))!=0;
}
void IRAM_ATTR bridgeFell(){
    portENTER_CRITICAL_ISR(&permitMux);
    bridgeCut.falling(permit.armed);
    revoke();
    portEXIT_CRITICAL_ISR(&permitMux);
}
static bool bridgeReady(){
    portENTER_CRITICAL(&permitMux);
    const bool ok=bridgeCut.check(uint32_t(esp_timer_get_time()),faultHigh(),
                                  permit.armed || ctl.active() || ctl.brake);
    if(!ok)revoke();
    portEXIT_CRITICAL(&permitMux);
    return ok;
}
static bool bridgeLatched(){
    portENTER_CRITICAL(&permitMux);
    const bool lock=bridgeCut.locked;
    portEXIT_CRITICAL(&permitMux);
    return lock;
}
#endif
#ifdef RUN_RETURN
static_assert(PIN_RUN_OK==39,"Recheck RUN_OK input bank");
static inline __attribute__((always_inline)) bool returnOK(){
    return (GPIO.in1.val & (1u<<(PIN_RUN_OK-32)))!=0;
}
void IRAM_ATTR opened(){
    portENTER_CRITICAL_ISR(&permitMux);
    contactOpened=true;
    if(permit.armed)returnFell=true;
    revoke();
    portEXIT_CRITICAL_ISR(&permitMux);
}
#endif
static bool IRAM_ATTR checkPermit(void*){
    portENTER_CRITICAL_ISR(&permitMux);
#ifdef RUN_RETURN
    if(permit.armed && !returnOK())returnFell=true;
    if(returnFell)revoke();
#endif
#ifdef COMMAND_FEEDBACK
    if(!faultHigh())bridgeCut.falling(permit.armed);
    if(bridgeCut.pending || bridgeCut.locked)revoke();
    const uint64_t now=esp_timer_get_time();
    // Latch a gap before overwriting its evidence. The ISR can be first
    // to run on resumption, ahead of a pending STOP or link-loss brake.
    if(permit.armed && !driveWindow.attended(now))permit.tripped=true;
    driveWindow.service=now;
    if(permit.expire(uint32_t(now)) || driveWindow.expired(now) ||
       (driveWindow.scanEnd && now>=driveWindow.scanEnd))revoke();
#ifdef RTC_BACKSTOP
    // Never feed the reset counter into the tail of a live command.
    // During ordinary driving the next scan refreshes well before here.
    if(RtcGuard::reserve && permit.armed && (uint32_t(now-permit.stamp)>=verified::PermitTimer::interval-RtcGuard::reserve ||
       (driveWindow.liveEnd && now+RtcGuard::reserve>=driveWindow.liveEnd)))revoke();
    if(!guardRTC.service(now,pulse::pins(false,true))){
        permit.tripped=true;
        revoke();
    }
#endif
#else
    if(permit.expire(uint32_t(esp_timer_get_time())))revoke();
#endif
    portEXIT_CRITICAL_ISR(&permitMux);
    return false;
}
static bool setupPermit(){
    timer_config_t cfg{};
    cfg.alarm_en=TIMER_ALARM_EN;
    cfg.counter_en=TIMER_PAUSE;
    cfg.intr_type=TIMER_INTR_LEVEL;
    cfg.counter_dir=TIMER_COUNT_UP;
    cfg.auto_reload=TIMER_AUTORELOAD_EN;
    cfg.divider=80; // 80 MHz APB on the bench configuration
    return timer_init(TIMER_GROUP_0,TIMER_0,&cfg)==ESP_OK &&
        timer_set_counter_value(TIMER_GROUP_0,TIMER_0,0)==ESP_OK &&
        timer_set_alarm_value(TIMER_GROUP_0,TIMER_0,verified::PermitTimer::poll)==ESP_OK &&
        timer_enable_intr(TIMER_GROUP_0,TIMER_0)==ESP_OK &&
        timer_isr_callback_add(TIMER_GROUP_0,TIMER_0,checkPermit,nullptr,ESP_INTR_FLAG_IRAM)==ESP_OK &&
        timer_start(TIMER_GROUP_0,TIMER_0)==ESP_OK;
}
static bool publish(bool servos){
    portENTER_CRITICAL(&permitMux);
#ifdef RUN_RETURN
    if(contactOpened || !returnOK())returnFell=true;
    const uint64_t now=esp_timer_get_time();
    const uint32_t stamp=uint32_t(now);
#ifdef COMMAND_FEEDBACK
    if(permit.armed && !driveWindow.attended(now))permit.tripped=true;
    const bool priorOK=!servos || !permit.armed ||
        (pulse::pins(true,false) && !driveWindow.expired(now+pulse::advance+pulse::guard));
    const bool healthy=bridgeCut.check(stamp,faultHigh(),true) && priorOK &&
                       driveWindow.attended(now) && driveWindow.allows(now,servos);
#else
    const bool healthy=true;
#endif
    bool on=healthy && !returnFell && !ctl.returnLock && permit.renew(stamp);
#ifdef COMMAND_FEEDBACK
#ifdef RTC_BACKSTOP
    if(on && (driveWindow.candidate<=now+RtcGuard::reserve || !guardRTC.cover(now))){
        permit.tripped=true;
        on=false;
    }
#endif
    if(on && !pulse::issue(now,driveWindow.candidate,servos)){
        permit.tripped=true;
        on=false;
    }
#endif
#else
    const bool on=permit.renew(uint32_t(esp_timer_get_time()));
#endif
    if(on){
#ifdef COMMAND_FEEDBACK
        driveWindow.confirm();
#else
        if(servos)GPIO.out1_w1tc.data=1u<<(PIN_SERVO_OE-32);
        else GPIO.out1_w1ts.data=1u<<(PIN_SERVO_OE-32);
        GPIO.out_w1ts=1u<<PIN_ENABLE;
#endif
    }else revoke();
    portEXIT_CRITICAL(&permitMux);
    return on;
}
static bool permitFailed(){
    portENTER_CRITICAL(&permitMux);
    const bool result=permit.tripped;
    portEXIT_CRITICAL(&permitMux);
    return result;
}
#endif
// Keep the first low sample even if a second read sees the chip retry.
// The raw AP03 field still reports the electrical level at snapshot time.
static bool readBridgeLevel(){
#ifdef COMMAND_FEEDBACK
    portENTER_CRITICAL(&permitMux);
    const bool high=faultHigh();
    if(!high){
        bridgeCut.falling(permit.armed || ctl.active() || ctl.brake);
        revoke();
    }
    portEXIT_CRITICAL(&permitMux);
    return high;
#else
    return digitalRead(PIN_FAULT_N);
#endif
}
void inhibit(){
#ifdef VERIFIED_PWM
    portENTER_CRITICAL(&permitMux);
    revoke();
#ifdef COMMAND_FEEDBACK
    if(permit.armed && !driveWindow.attended(esp_timer_get_time()))permit.tripped=true;
#endif
    permit.disable();
#ifdef COMMAND_FEEDBACK
    driveWindow.disable();
#endif
    portEXIT_CRITICAL(&permitMux);
#else
    digitalWrite(PIN_ENABLE,LOW);
#endif
    stopServos();
    for(int i=0;i<8;i++)ledcWrite(i,0);
}
static void publicationFailed(){
    Trip reason=BUS;
#ifdef COMMAND_FEEDBACK
    if(bridgeLatched())reason=BRIDGE;
#endif
    ctl.stop(reason);
    inhibit();
}
#ifdef COMMAND_FEEDBACK
static bool outputsInTime(bool servos){
    portENTER_CRITICAL(&permitMux);
    const uint64_t now=esp_timer_get_time();
    const uint64_t until=now+DriveWindow::writeUs;
#ifdef RTC_BACKSTOP
    // Expiry inside the reset allowance is loss of the movement lease.
    // Keep the normal, independently timed brake path for a healthy task.
    const bool tail=servos && ctl.active() && driveWindow.attended(now) &&
        driveWindow.allows(now,true) && !permit.tripped && !guardRTC.failed &&
        !contactOpened && !returnFell && faultHigh() && returnOK() &&
        driveWindow.candidate<=until+RtcGuard::reserve;
#endif
    const bool ok=driveWindow.attended(now) && driveWindow.allows(until,servos)
#ifdef RTC_BACKSTOP
                  && driveWindow.candidate>until+RtcGuard::reserve
#endif
                  && driveWindow.candidate>until+pulse::advance+pulse::guard
                  && (!servos || !permit.armed || pulse::pins(true,false))
                  && !permit.expire(uint32_t(now));
    if(!ok)revoke();
    portEXIT_CRITICAL(&permitMux);
#ifdef RTC_BACKSTOP
    if(!ok && tail){
        ctl.stop(LOST,uint32_t(now/1000));
        inhibit();
        return false;
    }
#endif
    if(!ok)publicationFailed();
    return ok;
}
#endif
void apply(){
#ifdef COMMAND_FEEDBACK
    if(!bridgeReady()){
        if(bridgeLatched() && !ctl.returnLock)ctl.stop(BRIDGE);
        inhibit();
        return;
    }
#endif
#ifdef RUN_RETURN
    if(returnFell || ctl.returnLock ||
       ((ctl.active()||ctl.brake) && (contactOpened || !returnOK()))){
        ctl.loseReturn(millis()); inhibit(); return;
    }
#endif
    if(contactOpened){ ctl.stop(INTERLOCK); inhibit(); return; }
    if(!digitalRead(PIN_RUN_OK)||!readBridgeLevel()){
        if(ctl.active()||ctl.brake)ctl.stop(!digitalRead(PIN_RUN_OK)?INTERLOCK:BRIDGE);
        inhibit();return;
    }
#ifdef COMMAND_FEEDBACK
    if(ctl.active() || ctl.brake){
        const bool driving=ctl.active();
        driveWindow.propose(esp_timer_get_time(),driving?ctl.last:ctl.brakeStart,
                            driving?TIMEOUT_MS:250u);
        if(!outputsInTime(driving))return;
    }
#endif
    if(ctl.brake && !ctl.active()){
        stopServos();
        for(int i=0;i<8;i++)ledcWrite(i,1023);
#ifdef VERIFIED_PWM
        if(!publish(false))publicationFailed();
#else
        digitalWrite(PIN_ENABLE,HIGH);
#endif
        return;
    }
    if(!ctl.active() || ctl.waiting()){inhibit();return;}
#ifdef FRAME_WINDOW
    // Reject an early rearm rather than silently starting later.
#ifdef VERIFIED_PWM
    if(!verified::restart(millis(),disabledAt,requested)){ctl.stop(INTERLOCK);inhibit();return;}
#else
    if(!requested && millis()-disabledAt<250u){ctl.stop(INTERLOCK);inhibit();return;}
#endif
#endif
#if defined(EXTERNAL_MOTOR_3V3) || defined(LEE4195)
    const int width=ctl.jawWidth(true);
#else
    const int width=ctl.jawWidth(false);
#endif
#ifdef EARLY_PWM_OFF
    // NXP PCA9685 section 7.3.1.1. The same off register also
    // covers the pan output. Any bus error drops OE immediately.
    if(ctl.quietRequest(millis())){
        if(!write8(PCA,0xfd,0x10)){ctl.stop(BUS);inhibit();return;}
    }else
#endif
    {
    // Permit needs ENABLE to pass jaw pulses. During recovery explicitly
    // coast both bridge inputs and force LED0 (pan) fully off on the PCA.
#ifdef FRAME_WINDOW
    // Consecutive channels in one STOP. Never rewrite LED3 during operation.
    if(!writeFrame(1500+int(400*ctl.pan),width,ctl.opening())){
#ifdef VERIFIED_PWM
        failedBank=true; // Unknown partial state. Require a fresh inhibited setup.
#endif
#else
    const bool panOK=ctl.opening() ? write8(PCA,0x09,0x10) : servo(0,1500+int(400*ctl.pan));
    if(!panOK||!servo(1,1500+width)||!servo(2,1500-width)){
#endif
        ctl.stop(BUS);inhibit();return;
    }
    }
#ifdef COMMAND_FEEDBACK
    // Permission may already be live. Check again after the blocking PCA
    // readback and before touching the individual motor duty registers.
    if(!outputsInTime(true))return;
#endif
    // Keep a commanded grip through direction changes, but release OE on faults.
    if(ctl.opening()){
        for(int i=0;i<8;i++)ledcWrite(i,0);
    }else if(ctl.brake){
        for(int i=0;i<8;i++)ledcWrite(i,ctl.shorted()?1023:0);
    } else for(int i=0;i<4;i++){
#ifdef LEE4195
        const int p=lroundf(loadWheel(i).duty()*1023);
#else
        const int p=lroundf(ctl.pwm[i]*1023);
#endif
        const auto ports=bridgePWM(p,slowDecay);
        // Two non-atomic writes. Check phase alignment and commutation on
        // isolated dummy loads before considering the external VM variant.
        if((p<0) != slowDecay){
            ledcWrite(i*2,ports.a);ledcWrite(i*2+1,ports.b);
        }else{
            ledcWrite(i*2+1,ports.b);ledcWrite(i*2,ports.a);
        }
    }
    if(contactOpened || !digitalRead(PIN_RUN_OK)||!readBridgeLevel()||millis()-ctl.last>=TIMEOUT_MS) {
        ctl.stop((contactOpened || !digitalRead(PIN_RUN_OK))?INTERLOCK:!readBridgeLevel()?BRIDGE:LOST,millis());
        inhibit();return;
    }
#ifdef FRAME_WINDOW
    requested=true;
#endif
#ifdef VERIFIED_PWM
    if(!publish(true))publicationFailed();
#ifdef RUN_RETURN
    else ctl.confirmPower(millis());
#endif
#else
    digitalWrite(PIN_SERVO_OE,LOW);digitalWrite(PIN_ENABLE,HIGH);
#endif
}
bool ready=false;
void setup(){
#ifdef L_BUFFERED
    ctl.useBufferedDrive(monitor.integrated);
#endif
#ifdef THREE_SERIES
#if !defined(N_MONITOR) || !defined(VERIFIED_PWM) || (!defined(EXTERNAL_MOTOR_3V3) && !defined(LEE4195)) || defined(K_HIGH_DRAIN)
#error Y requires the metered external drive and verified PWM without pulse boost
#endif
    ctl.useThreeSeries();
#ifdef RUN_RETURN
    ctl.loopGuard=true;
#endif
#endif
#ifdef K_HIGH_DRAIN
    ctl.highDrain=true;
#endif
#if defined(EXTERNAL_MOTOR_3V3) || defined(LEE4195)
#ifndef LEE4195
    ctl.strafeReserve=.16f; // Dedicated 3.3 V motor supply only
#endif
#ifdef SPRING_TRANSITIONS
    ctl.transitions=SPRING_TRANSITIONS;
#endif
#endif
#ifdef MOBILE_PANEL
#if !defined(JAW_EDGE) || !defined(RUN_RETURN) || SPRING_TRANSITIONS != 10
#error AC requires AA jaw electronics, Z02 return and the O drive
#endif
    ctl.useMobilePanel();
#endif
    pinMode(PIN_ENABLE,OUTPUT);digitalWrite(PIN_ENABLE,LOW);
    pinMode(PIN_SERVO_OE,OUTPUT);digitalWrite(PIN_SERVO_OE,HIGH);
    Serial.setTxBufferSize(1024);
#ifdef LEE4195
    // X51 pin 1 -> GPIO10/UART0 RX. Keep diagnostics on U0TXD, never
    // drive the on-board USB bridge TX. X52 pin 1 -> GPIO11/UART2 RX.
    pinMode(PIN_ENC_FL,OUTPUT); digitalWrite(PIN_ENC_FL,HIGH);
    pinMode(PIN_ENC_RR,OUTPUT); digitalWrite(PIN_ENC_RR,LOW);
    Serial.begin(115200,SERIAL_8N1,PIN_ENC_FR,43);
    Serial2.begin(115200,SERIAL_8N1,PIN_ENC_RL,-1);
#else
    Serial.begin(115200);
#endif
    Serial1.begin(9600,SERIAL_8N1,PIN_BLE_RX,PIN_BLE_TX);
    pinMode(PIN_RUN_OK,INPUT);pinMode(PIN_FAULT_N,INPUT);
    attachInterrupt(PIN_RUN_OK,opened,FALLING);
#ifdef COMMAND_FEEDBACK
    attachInterrupt(PIN_FAULT_N,bridgeFell,FALLING);
#endif
    pinMode(PIN_TRIG,OUTPUT);digitalWrite(PIN_TRIG,LOW);
    pinMode(PIN_ECHO3,INPUT);attachInterrupt(PIN_ECHO3,ping,CHANGE);
    pinMode(PIN_FAN_TACH,INPUT);attachInterrupt(PIN_FAN_TACH,fan,FALLING);
#ifndef LEE4195
    for(int i=0;i<4;i++){
        // Local SN74LVC2G17 push-pull output. A disconnected pigtail rests low.
        pinMode(enc[i],INPUT_PULLDOWN);attachInterruptArg(enc[i],edge,(void*)uintptr_t(i),RISING);
    }
#endif
    bool pwmOK=true;
    for(int i=0;i<8;i++){
        pwmOK &= ledcSetup(i,PWM_HZ,10)>0;
        ledcAttachPin(motor[i],i);
    }
    inhibit();Wire.begin(PIN_SDA,PIN_SCL,100000);Wire.setTimeOut(2);
#ifdef FRAME_WINDOW
    // During a warm reboot, let the RC clear before touching PCA registers.
#ifdef COMMAND_FEEDBACK
    const bool pulser=pulse::configure();
    delay(pulser?240:250);
    pwmOK &= pulser;
#ifdef RTC_BACKSTOP
    pwmOK=pwmOK && guardRTC.configure();
#endif
#else
    delay(250);
#endif
#endif
    ready=pwmOK && setupMonitor() && setupPca();
#ifdef VERIFIED_PWM
    ready=ready && setupPermit();
#endif
#ifdef LOCAL_PROBES
    ctl.distributed=true;
#ifdef PAIRED_PROBES
    ctl.local.paired=true;
#ifdef RESPONSE_WATCH
    ctl.response.enabled=true;
#ifdef JAW_RECOVERY
    ctl.recovery=Recovery::CHECK;
#endif
#endif
#endif
#endif
    if(ctl.needsCooling() && !ctl.distributed){
        ready=ready && thermometer.write(Thermometer::SHUTDOWN_CFG);
        delay(20); // Finish any existing conversion while outputs are inhibited.
    }
#ifdef COMMAND_FEEDBACK
    motion.begin(motionBus);
#else
    write8(IMU,0x6b,1);write8(MAG,0x0b,1);write8(MAG,9,0x1d);
#endif
    WiFi.mode(WIFI_AP);
    char pass[25];snprintf(pass,sizeof(pass),"%08lx%08lx%08lx",(long)esp_random(),(long)esp_random(),(long)esp_random());
    if(!WiFi.softAP("Titan-V2-Bench",pass,6,false,1) || !udp.begin(4242))ready=false;
    Serial.printf("Local bench AP key for this boot: %s\n",pass);
    ctl.session=esp_random()|1;
    esp_task_wdt_init(1,true);esp_task_wdt_add(NULL);
}
uint32_t prev=0,lastPing=0,lastReport=0;
void loop(){
    esp_task_wdt_reset();
#ifdef COMMAND_FEEDBACK
    const uint64_t started=esp_timer_get_time();
    driveWindow.start(started);
    uint32_t now=uint32_t(started/1000);
#else
    const uint32_t now=millis();
#endif
#ifdef RUN_RETURN
    if(returnFell || ((ctl.active()||ctl.brake) && (contactOpened || !returnOK()))){
        if(!ctl.returnLock){ctl.loseReturn(now);inhibit();}
    }
#endif
    if(contactOpened){
        contactOpened=false;
        ctl.stop(INTERLOCK);inhibit();
    }
    if((ctl.active()||ctl.brake) && (!digitalRead(PIN_RUN_OK)||!readBridgeLevel()||(ctl.active()&&now-ctl.last>=TIMEOUT_MS))){
        ctl.stop(!digitalRead(PIN_RUN_OK)?INTERLOCK:!readBridgeLevel()?BRIDGE:LOST,now);
        inhibit();
    }
#ifdef COMMAND_FEEDBACK
    const bool driverReady=bridgeReady();
    if(!driverReady && (ctl.active() || ctl.brake || (bridgeLatched() && ctl.state!=BRIDGE && !ctl.returnLock))){
        ctl.stop(ctl.returnLock?INTERLOCK:BRIDGE,now);
        inhibit();
    }
#endif
    int len=udp.parsePacket();
    if(len>0){
#ifdef COMMAND_FEEDBACK
        TimedFrame packet={};
        if((len==sizeof(Frame) || len==sizeof(packet)) && udp.read((uint8_t*)&packet,len)==len){
            const auto &f=packet.frame;
            const bool same=peer==udp.remoteIP() && port==udp.remotePort();
            if(len==sizeof(Frame) && f.version==2 && f.mode==3){
                if(!ctl.active() && !same){
                    feedback.clear();
                    peer=udp.remoteIP();port=udp.remotePort();
                }
            }else{
                const uint64_t arrived=esp_timer_get_time();
                now=uint32_t(arrived/1000);
                // STOP still passes the receiver even after a slow read.
                feedback.receive(ctl,&packet,len,now,same,driverReady && driveWindow.fresh(arrived)
                                 && !returnFell && !contactOpened && returnOK());
                if(!ctl.active()&&!ctl.brake)inhibit();
            }
        }
#else
        Frame f={};
        const bool complete=len==sizeof(f) && udp.read((uint8_t*)&f,sizeof(f))==sizeof(f);
        if(complete && f.version==2){
            if(!ctl.active()){peer=udp.remoteIP();port=udp.remotePort();}
            // Mode 3 subscribes to telemetry without arming or refreshing the command timer.
            bool accept=f.mode==STOP || (peer==udp.remoteIP() && port==udp.remotePort() && f.mode!=3);
#ifdef RUN_RETURN
            if(f.mode!=STOP && (returnFell || contactOpened || !returnOK()))accept=false;
#endif
            if(accept)ctl.receive(f,now);
            if(!ctl.active()&&!ctl.brake)inhibit();
        }
#endif
        udp.flush();
    }
#ifdef COMMAND_FEEDBACK
    if(uint32_t(micros()-lastPing)>=Sonar::PERIOD){
        portENTER_CRITICAL(&pingMux);
        lastPing=micros();
        const bool send=ranger.start(lastPing,echoHigh());
        if(send)digitalWrite(PIN_TRIG,HIGH);
        portEXIT_CRITICAL(&pingMux);
        if(send){delayMicroseconds(12);digitalWrite(PIN_TRIG,LOW);}
    }
#else
    if(now-lastPing>=65){
        lastPing=now;digitalWrite(PIN_TRIG,HIGH);delayMicroseconds(12);digitalWrite(PIN_TRIG,LOW);
    }
#endif
#ifdef LEE4195
    drainAxles(now,ctl.active());
    for(int i=0;i<4;++i)counts[i]=loadWheel(i).hub;
#endif
    if(now-prev<10){delay(1);return;}
    if(ctl.active() && now-prev>30)ctl.stop(LOST,now);
    prev=now;
#ifdef COMMAND_FEEDBACK
    portENTER_CRITICAL(&permitMux);
    driveWindow.scan();
    portEXIT_CRITICAL(&permitMux);
#endif
    int16_t bus=0,shunt=0,raw=0;
    // Reading Mask/Enable clears CVRF. A subsequent poll needs a new conversion.
    int16_t status=0;
    bool ok=ready && (!monitor.integrated || (read16(INA,6,status) && monitor.fresh(status)))
        && read16(INA,2,bus) && read16(INA,1,shunt);
#ifdef VERIFIED_PWM
    if(failedBank || permitFailed())ok=false;
#endif
    if(ctl.needsCooling()){
        ctl.blower.poll(now,fanEdges);
        if(ctl.distributed){
            int16_t word=0;
            bool read=read16(LocalScan::ADDRESS,ctl.local.command(),word);
            int16_t second=-1;
            if(ctl.local.paired && !read16(LocalScan::SECOND,ctl.local.command(),second))second=-1;
            ctl.local.accept(now,read ? int(word) : -1,second);
            raw=int16_t(ctl.local.peak()*256.f);
        }else{
            ctl.probe.poll(now,thermometer);
            raw=ctl.probe.raw;
        }
    } else ok=ok && read16(TEMP,0,raw);
#ifdef COMMAND_FEEDBACK
    const float cm=guardedRange();
#else
    float cm=stamp && micros()-stamp<180000?echo*.01715f:0;
#endif
    Inputs in{monitor.volts(bus),monitor.amperes(shunt),raw/256.f,cm,bool(digitalRead(PIN_RUN_OK)),bool(readBridgeLevel()),ok,{}};
    for(int i=0;i<4;i++)in.ticks[i]=counts[i];
#ifdef LEE4195
    in.bus &= axles[0].ready(now) && axles[1].ready(now);
    // The default bench image stays inhibited until the hardware tests pass.
#ifndef LEE4195_BENCH_VALIDATED
    in.bus=false;
#endif
#endif
    ctl.tick(now,in);
#ifdef LEE4195
    float peak4195=0;
    for(float p:ctl.pwm)peak4195=fmaxf(peak4195,fabsf(p));
    float factor4195=fminf(1.f,q4195::allowance(in.volts,in.amps)/fmaxf(peak4195,.001f));
    for(int i=0;i<4;++i)
        loadWheel(i).drive(ctl.active()&&!ctl.brake&&!ctl.opening()?factor4195*ctl.pwm[i]:0,now);
#endif
    apply();
#ifdef COMMAND_FEEDBACK
    // Preserve the trip across STOP packets. AP03 fault_n is still the
    // sampled electrical level and can be high after the chip retries.
    if(bridgeLatched() && !ctl.returnLock){ctl.stop(BRIDGE,now);inhibit();}
    fullStatus=!fullStatus;
    if(port){
        if(fullStatus){
            auto status=snapshot(ctl,in,motion.current(now),fanEdges,feedback,now);
#ifdef LEE4195
            for(int i=0;i<4;++i)status.ticks[i]=loadWheel(i).legacy;
#endif
            sendFeedback(status);
        }
        else sendFeedback(feedback.issue(ctl,now));
    }
    motion.tick(motionBus,now);
#endif
    if(now-lastReport>=50){
        lastReport=now;
#ifdef COMMAND_FEEDBACK
        const auto sensors=motion.current(now);
        const int16_t gz=sensors.gz,mx=sensors.mx,my=sensors.my;
        const bool gyro=sensors.gyro, compass=sensors.compass;
#else
        int16_t gz=0,mx=0,my=0;
        bool gyro=read16(IMU,0x47,gz);
        bool compass=read16(MAG,0,mx,true)&&read16(MAG,2,my,true);
#endif
#ifdef RUN_RETURN
        char msg[896];
#else
        char msg[900];
#endif
        int n=snprintf(msg,sizeof(msg),"{\"session\":%u,\"seq\":%u,\"trip\":%d,\"V\":%.3f,\"A\":%.3f,\"C\":%.2f,\"cm\":%.1f,\"ticks\":[%u,%u,%u,%u],\"fan\":%u,\"gyro_ok\":%d,\"gz_raw\":%d,\"mag_ok\":%d,\"mag_xy\":[%d,%d],\"ms\":%u,\"age\":%u,\"brake\":%d,\"run_ok\":%d,\"fault_n\":%d,\"bus_ok\":%d,\"cool_req\":%d,\"rpm\":%u,\"cool_ok\":%d,\"temp_ok\":%d,\"rise_C\":%.2f}",
          ctl.session,ctl.sequence,int(ctl.state),in.volts,in.amps,in.temp,cm,counts[0],counts[1],counts[2],counts[3],fanEdges,gyro,gz,compass,mx,my,
          now,now-ctl.last,int(ctl.brake),int(in.run),int(in.driver),int(in.bus),
          int(ctl.needsCooling()),unsigned(ctl.blower.rpm),int(ctl.blower.valid(now)),int(ctl.probeOK(now)),ctl.estimate());
        if(ctl.distributed && n>0 && n<int(sizeof(msg))){
            const auto &t=ctl.local.sample;
            int extra=ctl.local.paired ?
                snprintf(msg+n-1,sizeof(msg)-n+1,
                    ",\"local_C\":[%.2f,%.2f,%.2f,%.2f,%.2f,%.2f,%.2f,%.2f,%.2f,%.2f]}",
                    t[0],t[1],t[2],t[3],t[4],t[5],t[6],t[7],t[8],t[9]) :
                snprintf(msg+n-1,sizeof(msg)-n+1,
                    ",\"local_C\":[%.2f,%.2f,%.2f,%.2f,%.2f]}",t[0],t[1],t[2],t[3],t[4]);
            if(extra<=0)return;
            n+=extra-1;
        }
        if(ctl.response.enabled && n>0 && n<int(sizeof(msg))){
            const auto &r=ctl.response;
            int more=snprintf(msg+n-1,sizeof(msg)-n+1,
                ",\"guard\":[%u,%.2f,%.2f,%.2f,%.2f,%.2f,%u,%.3f]}",
                unsigned(r.cause),r.total/1e6,r.demand/1e6,r.rise,r.fall,r.logicRise,unsigned(r.side),r.busyMs*.001);
            if(more<=0)return;
            n+=more-1;
        }
        if(ctl.recovery!=Recovery::LEGACY && n>0 && n<int(sizeof(msg))){
            int more=snprintf(msg+n-1,sizeof(msg)-n+1,
                ",\"jaw_phase\":%u}",unsigned(ctl.recovery));
            if(more<=0)return;
            n+=more-1;
        }
        if(n<=0 || n>=int(sizeof(msg)))return;
#ifdef RUN_RETURN
        int tail=snprintf(msg+n-1,sizeof(msg)-n+1,",\"return_lock\":%d}",int(ctl.returnLock));
        if(tail<=0 || tail>=int(sizeof(msg))-n+1)return;
        n+=tail-1;
#endif
#ifdef COMMAND_FEEDBACK
        int linkBytes=snprintf(msg+n-1,sizeof(msg)-n+1,",\"wire\":3,\"late\":%u}",feedback.rejected);
        if(linkBytes<=0 || linkBytes>=int(sizeof(msg))-n+1)return;
        n+=linkBytes-1;
#endif
#ifdef LEE4195
        int extra4195=snprintf(msg+n-1,sizeof(msg)-n+1,
            ",\"hub64\":[%ld,%ld,%ld,%ld],\"motor576\":[%ld,%ld,%ld,%ld],\"axles\":[%d,%d]}",
            long(int32_t(counts[0])),long(int32_t(counts[1])),long(int32_t(counts[2])),long(int32_t(counts[3])),
            long(int32_t(loadWheel(0).motor)),long(int32_t(loadWheel(1).motor)),
            long(int32_t(loadWheel(2).motor)),long(int32_t(loadWheel(3).motor)),
            int(axles[0].ready(now)),int(axles[1].ready(now)));
        if(extra4195<=0 || extra4195>=int(sizeof(msg))-n+1)return;
        n+=extra4195-1;
#endif
        // Discard a diagnostic line rather than blocking the control task.
        if(Serial.availableForWrite()>=n+2)Serial.println(msg);
#ifndef COMMAND_FEEDBACK
        if(port){udp.beginPacket(peer,port);udp.print(msg);udp.endPacket();}
#endif
        if((now/50)%10==0)Serial1.printf("T2 %.2fV %.2fA %d\n",in.volts,in.amps,int(ctl.state));
    }
}
