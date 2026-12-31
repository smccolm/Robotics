// Register-facing ESP32-S3 MCPWM0 and GPIO matrix fixture for timing_board.cpp.
// Decode the writes from the production header. No interrupt callback can
// set the hardware pulse length. Only the registers affect these pins.
#pragma once
constexpr unsigned GPIO_FUNC8_OEN_SEL=1024, GPIO_FUNC47_OEN_SEL=1024,
    GPIO_FUNC47_OUT_INV_SEL=512, SIG_GPIO_OUT_IDX=256, PWM0_OUT0A_IDX=160;
constexpr int PERIPH_PWM0_MODULE=0;
namespace sim {
struct Cell {uint32_t val=0;};
struct Sync {
    uint32_t value=0;
    operator uint32_t() const {return value;}
    void operator=(uint32_t word);
};
struct Clear {void operator=(uint32_t word);};
struct Group {
    Cell clk_cfg,update_cfg,timer_synci_cfg,operator_timersel,int_raw;
    struct Timer {Cell timer_cfg0,timer_cfg1,timer_status;struct {Sync val;} timer_sync;} timer[1];
    struct Operator {
        Cell gen_stmp_cfg,timestamp[2],gen_cfg0,gen_force,generator[2],dt_cfg;
    } operators[1];
    struct {Clear val;} int_clr;
    bool high=false, frozen=false, ignoreSync=false, lostCompare=false;
    uint32_t rate=1000000, transfers=0, hits=0;
    uint64_t residue=0;
    void route() const;
    void action(unsigned shift){
        switch((operators[0].generator[0].val>>shift)&3){
        case 1:high=false;break;
        case 2:high=true;break;
        case 3:high=!high;break;
        }
        route();
    }
    void advance(uint64_t end);
};
}
inline sim::Group MCPWM0;
inline void sim::Clear::operator=(uint32_t word){MCPWM0.int_raw.val&=~word;}
inline void sim::Group::route() const{
    for(int pin:{8,47}){
        const auto mux=GPIO.func_out_sel_cfg[pin].val.value;
        assert(mux&1024);
        const auto index=mux&511;
        assert(index==160 || index==256);
        const bool level=(index==160?high:(pin==47?b.staticOE:b.staticEN)) ^ bool(mux&512);
        if(pin==8){
            if(level!=b.enable)b.gate(level);
        }else b.oe(level);
    }
}
inline void MatrixRoute::operator=(uint32_t word){
    value=word;
    MCPWM0.route();
    if(this==&GPIO.func_out_sel_cfg[8].val && (value&511)==160 && b.record && b.enable){
        b.lastOn=b.us-b.start;
        ++b.publications;
    }
}
inline void sim::Sync::operator=(uint32_t word){
    const bool trigger=(word^value)&2;
    value=word;
    auto &g=MCPWM0;
    if(!trigger || g.frozen || g.ignoreSync || !(word&1))return;
    assert((g.timer_synci_cfg.val&7)==0 && (g.operator_timersel.val&3)==0);
    auto &t=g.timer[0];
    const auto phase=(word>>4)&65535;
    assert(phase>0 && phase<g.operators[0].timestamp[0].val);
    t.timer_status.val=phase;
    ++g.transfers;
    if(((g.operators[0].gen_cfg0.val>>4)&7)==3){
        b.log("sync",g.operators[0].timestamp[0].val-phase);
        g.action(8);
    }
}
inline void sim::Group::advance(uint64_t end){
    auto &t=timer[0];
    auto &op=operators[0];
    if(frozen || !t.timer_cfg1.val){b.us=end;return;}
    assert(t.timer_cfg1.val==10 && (update_cfg.val&5)==5 && !op.gen_stmp_cfg.val &&
           !op.gen_force.val && op.dt_cfg.val==98304 && !(op.gen_cfg0.val&15));
    const unsigned top=(t.timer_cfg0.val>>8)&65535;
    const unsigned match=op.timestamp[0].val;
    const unsigned divisor=(clk_cfg.val+1)*((t.timer_cfg0.val&255)+1);
    assert(match && match<top && divisor==160 && top==20015);
    while(b.us<end){
        const auto count=t.timer_status.val;
        const auto target=count<match?match:count<top?top:top+1;
        // Integer wall time, fractional clock position carried across events.
        const uint64_t until=(uint64_t(target-count)*1000000-residue+rate-1)/rate;
        const auto step=std::min(end-b.us,until);
        b.us+=step;
        residue+=step*rate;
        const auto ticks=residue/1000000;
        residue%=1000000;
        if(count+ticks<target){
            t.timer_status.val=uint32_t(count+ticks);
            continue;
        }
        t.timer_status.val=target>top?0:target;
        if(target==match){
            if(!lostCompare){
                int_raw.val|=1u<<15;
                ++hits;
                if(high)b.log("compare");
                action(4);
            }
        }else{
            if(high)b.log(target==top?"peak":"wrap");
            action(target==top?2:0);
        }
        // At >1 MHz at most one extra tick can occur within this µs.
        if(count+ticks>target){
            assert(count+ticks==target+1);
            if(target==top){t.timer_status.val=0;action(0);}
            else ++t.timer_status.val;
        }
    }
}
#ifdef BB_FIXTURE
#include "rtc_board.h"
#else
inline void sim::until(uint64_t end){MCPWM0.advance(end);}
#endif
inline void periph_module_enable(int k){assert(k==0);}
namespace sim {inline int startupFault=0;}
inline void periph_module_reset(int k){
    assert(k==0);MCPWM0=sim::Group{};
    MCPWM0.ignoreSync=sim::startupFault==1;
    MCPWM0.lostCompare=sim::startupFault==2;
    MCPWM0.frozen=sim::startupFault==3;
    if(sim::startupFault==4)MCPWM0.rate=500000;
    if(sim::startupFault==5)MCPWM0.rate=2000000;
    if(sim::startupFault==6)MCPWM0.rate=990000;
    if(sim::startupFault==7)MCPWM0.rate=1010000;
}
