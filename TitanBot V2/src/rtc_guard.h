#pragma once
// BB. A second expiry in the ESP32-S3 slow-clock domain. All calls while
// active are serialized with permitMux. Reserve the RWDT exclusively.
#ifndef BB_FIXTURE
#include <soc/rtc_cntl_struct.h>
#include <soc/rtc_cntl_reg.h>
#include <soc/efuse_reg.h>
#include <soc/rtc.h>
#include <esp32s3/rom/rtc.h>
#include <esp_private/esp_clk.h>
#include <hal/misc.h>
#include <hal/rwdt_ll.h>
#if !defined(CONFIG_IDF_TARGET_ESP32S3) || !CONFIG_ESP32S3_RTC_CLK_SRC_INT_RC
#error BB uses the internal ESP32-S3 RTC slow RC clock
#endif
#endif

namespace titan {
struct RtcGuard {
    // Use stage 0 to reset the digital AND RTC domains. Keep the analog
    // chip-reset option clear so a watchdog reset retains its reason.
    static constexpr uint32_t stage=(4u<<28)|(7u<<13)|(7u<<16);
    static constexpr uint32_t enable=1u<<31,flashboot=1u<<12;
    // Reserve 3.9 ms at every renewal. A 20% slow oscillator and a
    // 250 us pad delay use up to 3.8125 ms, leaving 87.5 us for
    // register latency and receiver settling in this model.
#if defined(BB_FIXTURE) && defined(BB_INITIAL)
    static constexpr uint32_t interval=3500, reserve=0, serviceLimit=2500;
#else
    static constexpr uint32_t interval=2850, reserve=3900, serviceLimit=2000;
    static_assert(interval*5/4+250<reserve && interval*5/6>serviceLimit+100,
                  "Check the assumed clock and reset bounds");
#endif
    uint32_t hold=0;
    bool active=false,closing=false,failed=false;
    uint64_t served=0;

    bool configure(){
        // Require power-on, default delay selection and an unused RWDT.
        // Do not take over the bootloader or another library's watchdog.
        if(rtc_get_reset_reason(0)!=POWERON_RESET ||
           REG_GET_FIELD(EFUSE_RD_REPEAT_DATA1_REG,EFUSE_WDT_DELAY_SEL)!=0 ||
           RTCCNTL.clk_conf.ana_clk_rtc_sel!=0 ||
           (RTCCNTL.wdt_config0.val & (enable|flashboot)))return false;
        const uint32_t cal=esp_clk_slowclk_cal_get(); // period in Q19 microseconds
        // Reject periods outside 5 to 10 us. This is a build screen.
        if(cal<(5u<<19) || cal>(10u<<19))return false;
        const uint32_t pairs=uint32_t((uint64_t(interval)<<19)/(uint64_t(cal)*2));
        rwdt_ll_write_protect_disable(&RTCCNTL);
        RTCCNTL.wdt_config0.val=stage;
        RTCCNTL.wdt_config1=pairs; // IDF 4.4.7 ESP32-S3 stage 0 counts pairs
        rwdt_ll_write_protect_enable(&RTCCNTL);
        if(RTCCNTL.wdt_config0.val!=stage || RTCCNTL.wdt_config1!=pairs)return false;
        hold=pairs;
        return true;
    }

    inline __attribute__((always_inline)) bool matches() const {
        return hold && RTCCNTL.clk_conf.ana_clk_rtc_sel==0 &&
               RTCCNTL.wdt_config0.val==(stage|(active?enable:0)) && RTCCNTL.wdt_config1==hold;
    }

    // Start BEFORE selecting the peripheral at either pad. Subsequent
    // publications never feed this watchdog, even in a tight foreground loop.
    bool cover(uint64_t now){
        if(failed || closing || !matches()){failed=true;return false;}
        if(active)return true;
        served=now;
        rwdt_ll_write_protect_disable(&RTCCNTL);
        RTCCNTL.wdt_config0.val=stage|enable;
        rwdt_ll_feed(&RTCCNTL);
        rwdt_ll_write_protect_enable(&RTCCNTL);
        active=true;
        if(!matches()){failed=true;return false;}
        return true;
    }

    // Revoke the pad muxes first. Only disarm after both pad inputs agree.
    // A failed cut or a lost interrupt must leave the countdown running.
    inline __attribute__((always_inline)) void retiring(){if(active)closing=true;}
    inline __attribute__((always_inline)) bool service(uint64_t now,bool safe){
        if(!active)return !failed;
        if(!matches()){failed=true;return false;}
        if(closing){
            if(!safe)return true; // Stay armed without feeding during pad settling.
            rwdt_ll_write_protect_disable(&RTCCNTL);
            RTCCNTL.wdt_config0.val=stage;
            rwdt_ll_write_protect_enable(&RTCCNTL);
            active=closing=false;
            if(!matches())failed=true;
            return !failed;
        }
        if(failed || now-served>serviceLimit){failed=true;return false;}
        // Repeated interrupts with a frozen system timestamp buy no time.
        if(now==served)return true;
        served=now;
        rwdt_ll_write_protect_disable(&RTCCNTL);
        rwdt_ll_feed(&RTCCNTL);
        rwdt_ll_write_protect_enable(&RTCCNTL);
        return true;
    }
};
#ifndef BB_FIXTURE
static_assert(RTC_CNTL_WDT_STG0_S==28 && RTC_CNTL_WDT_EN==RtcGuard::enable &&
    RTC_CNTL_WDT_FLASHBOOT_MOD_EN==RtcGuard::flashboot && RTC_CLK_CAL_FRACT==19 &&
    WDT_STAGE_ACTION_RESET_RTC==4 && RTC_CNTL_WDT_SYS_RESET_LENGTH_S==13 &&
    RTC_CNTL_WDT_CPU_RESET_LENGTH_S==16,"Recheck RTC watchdog for this SDK");
#endif
}
