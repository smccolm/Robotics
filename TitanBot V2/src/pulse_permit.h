#pragma once
// AF01 AV, ESP32-S3 only. Own MCPWM group 0. The eight wheel duty
// channels remain on LEDC. See bench/Pulse.md for the register sources.
#include <driver/periph_ctrl.h>
#include <soc/mcpwm_struct.h>
#include <soc/gpio_sig_map.h>
#include <soc/gpio_reg.h>

namespace titan { namespace pulse {
static_assert(PIN_ENABLE==8 && PIN_SERVO_OE==47 && PWM0_OUT0A_IDX==160 &&
              SIG_GPIO_OUT_IDX==256,"Check S3 matrix and deck pinout");
constexpr uint32_t compare=20000, period=20016, advance=256, guard=32;
constexpr uint32_t horizon=verified::PermitTimer::interval;
static_assert(advance+guard<horizon && horizon<compare && compare<period,"bad permit timing");
constexpr uint32_t rawCompare=1u<<15; // OP0_TEA
constexpr uint32_t highOnSync=2u<<8, lowOnCompare=1u<<4, lowOnPeak=1u<<2;
constexpr uint32_t actions=highOnSync | lowOnCompare | lowOnPeak;
constexpr uint32_t route8=GPIO_FUNC8_OEN_SEL | PWM0_OUT0A_IDX;
constexpr uint32_t route47=GPIO_FUNC47_OEN_SEL | GPIO_FUNC47_OUT_INV_SEL | PWM0_OUT0A_IDX;

// Both GPIO latches stay at their safe levels from setup onward. A stop
// selects the latches directly, including if the MCPWM clock is stopped.
static inline __attribute__((always_inline)) void servoOff(){
    GPIO.func_out_sel_cfg[47].val=GPIO_FUNC47_OEN_SEL | SIG_GPIO_OUT_IDX;
}
static inline __attribute__((always_inline)) void cut(){
    GPIO.func_out_sel_cfg[8].val=GPIO_FUNC8_OEN_SEL | SIG_GPIO_OUT_IDX;
    servoOff();
}
static inline __attribute__((always_inline)) bool pins(bool en,bool oe){
    return bool(GPIO.in & (1u<<8))==en && bool(GPIO.in1.val & (1u<<15))==oe;
}
static uint32_t prepare(uint32_t duration){
    auto &sync=MCPWM0.timer[0].timer_sync;
    // Write phase first. Only the subsequent bit transition is a trigger.
    const uint32_t word=(sync.val&2u) | 1u | ((compare-duration)<<4);
    sync.val=word;
    return word^2u;
}
static bool configure(){
    cut();
    periph_module_enable(PERIPH_PWM0_MODULE);
    periph_module_reset(PERIPH_PWM0_MODULE);
    auto &timer=MCPWM0.timer[0];
    auto &op=MCPWM0.operators[0];
    MCPWM0.update_cfg.val=5; // Global and operator 0 updates enabled.
    MCPWM0.clk_cfg.val=15;  // 160 MHz / 16 / 10 = 1 MHz
    timer.timer_cfg0.val=((period-1)<<8) | 9;
    MCPWM0.timer_synci_cfg.val=0; // No external or periodic sync input.
    MCPWM0.operator_timersel.val=0;
    op.gen_stmp_cfg.val=0;
    op.timestamp[0].val=compare;
    op.gen_cfg0.val=(3u<<4) | (4u<<7); // T0 = sync_taken, T1 disconnected
    op.gen_force.val=0;
    op.generator[0].val=actions;
    op.dt_cfg.val=3u<<15; // Bypass dead time on both paths.
    MCPWM0.update_cfg.val=7; // Flush shadows
    timer.timer_cfg1.val=(1u<<3) | 2u; // Count up and run continuously.
    // Exercise both transitions of SYNC_SW with the pins still on GPIO.
    // Observe the actual phase reload, counter advance and raw compare flag.
    for(unsigned i=0;i<2;i++){
        const uint32_t width=i?3000:4000;
        MCPWM0.int_clr.val=rawCompare;
        const uint32_t next=prepare(width);
        const uint64_t started=esp_timer_get_time();
        timer.timer_sync.val=next;
        delayMicroseconds(200);
        const uint32_t count=timer.timer_status.val&0xffff;
        if(count<=compare-width || count>=compare || (MCPWM0.int_raw.val&rawCompare)
           || !pins(false,true))return false;
        delayMicroseconds(4800);
        // Both challenges should have wrapped once. A compare flag alone
        // cannot detect an accelerated counter. Compare independent reads
        // over ~5 ms, rejecting large jitter as well as wrong prescalers.
        const uint32_t ticks=period+(timer.timer_status.val&0xffff)-(compare-width);
        const uint64_t dt=uint64_t(esp_timer_get_time())-started;
        if(dt<4900 || dt>7500 || ticks>dt+10 || ticks+10<dt ||
           !(MCPWM0.int_raw.val&rawCompare) || !pins(false,true))return false;
    }
    MCPWM0.int_clr.val=rawCompare;
    return op.generator[0].val==actions && op.timestamp[0].val==compare
        && MCPWM0.timer_synci_cfg.val==0 && MCPWM0.clk_cfg.val==15;
}

// Called under permitMux. No high level is stored in a GPIO latch or
// asserted by a free-running timer event. One fresh sync buys one pulse.
static bool issue(uint64_t now,uint64_t end,bool servos){
    if(end<=now+advance+guard)return false;
    const uint32_t width=uint32_t(end-now<horizon?end-now:horizon)-advance;
    if(!servos)servoOff();
    const uint32_t next=prepare(width);
    if(uint64_t(esp_timer_get_time())-now>=guard/2)return false;
    MCPWM0.timer[0].timer_sync.val=next;
    GPIO.func_out_sel_cfg[8].val=route8;
    if(servos)GPIO.func_out_sel_cfg[47].val=route47;
    // Sample at the chip pads. The local Z02 and carrier levels still
    // need separate measurements. Never wait indefinitely in this lock.
    delayMicroseconds(2);
    const uint32_t count=MCPWM0.timer[0].timer_status.val & 0xffff;
    return count>compare-width && count<compare-width+guard &&
           pins(true,!servos) && uint64_t(esp_timer_get_time())-now<guard;
}
}} // namespace titan::pulse
