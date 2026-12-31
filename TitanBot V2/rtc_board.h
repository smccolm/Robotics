// Register fixture for the BB watchdog. The slow oscillator runs on wall
// time even if system time, both CPUs and the MCPWM clock stop together.
#pragma once
struct RtcReset {};
struct SlowClock {
    bool writable=false,broken=false,ignore=false,padsHeld=false;
    unsigned hz=136000, phase=0, latency=40, fuse=0, reason=1, feeds=0;
    uint32_t cal=3855059; // round(2^19 * 1e6 / 136000)
    uint64_t expiry=0, fed=0, event=0;
    int64_t frozenTime=-1;
} slow;
struct RtcWord {
    uint32_t value=0;
    operator uint32_t() const {return value;}
    void operator=(uint32_t v){
        assert(slow.writable);
        if(!slow.ignore)value=v;
    }
};
struct RtcRegs {
    struct {RtcWord val;} wdt_config0;
    RtcWord wdt_config1;
    struct {unsigned ana_clk_rtc_sel=0;} clk_conf;
} RTCCNTL;
enum {POWERON_RESET=1,RTCWDT_RTC_RESET=16};
#define REG_GET_FIELD(reg,field) (slow.fuse)
unsigned rtc_get_reset_reason(int cpu){assert(!cpu);return slow.reason;}
unsigned esp_clk_slowclk_cal_get(){return slow.cal;}
void rwdt_ll_write_protect_enable(RtcRegs*){assert(slow.writable);slow.writable=false;}
void rwdt_ll_write_protect_disable(RtcRegs*){assert(!slow.writable);slow.writable=true;}
void rwdt_ll_feed(RtcRegs *r){
    assert(slow.writable);
    if(!(r->wdt_config0.val & (1u<<31)))return;
    auto cycles=uint64_t(r->wdt_config1.value)*2;
    const uint64_t fractional=((b.us%1000000)*slow.hz+slow.phase)%1000000;
    slow.expiry=b.us+(cycles*1000000-fractional+slow.hz-1)/slow.hz;
    slow.fed=b.us;
    ++slow.feeds;
}
inline void sim::until(uint64_t end){
    const uint32_t setup=RTCCNTL.wdt_config0.val;
    if(!slow.broken && (setup>>31) && slow.expiry && slow.expiry<=end){
        assert(((setup>>28)&7)==4 && !(setup&(1u<<8)) && !slow.writable);
        assert(slow.expiry>=b.us);
        MCPWM0.advance(slow.expiry);
        slow.event=b.us;
        b.log("reset");
        // No more software can execute after reset. Pad release and the
        // analog receiver response are separate from the request itself.
        MCPWM0.advance(b.us+slow.latency);
        if(!slow.padsHeld){b.gate(false);b.oe(true);}
        throw RtcReset{};
    }
    MCPWM0.advance(end);
}
