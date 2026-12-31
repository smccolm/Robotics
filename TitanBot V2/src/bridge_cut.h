#pragma once
#include <cstdint>

namespace titan {
// Caller serializes all ISR and foreground access with the permit lock.
// Both Pololu carriers share a single open-drain nFAULT on GPIO40.
// A fall while outputs are permitted is sticky until controller reset.
// During idle the switched motor rail can be absent. Require a new, stable
// high interval before considering *any* motion. Older queued echoes expire.
struct BridgeCut {
    static constexpr uint32_t quietUs=250000;
    bool pending=false, locked=false, timing=false, ready=false;
    uint32_t since=0;
#if defined(__GNUC__)
    __attribute__((always_inline))
#endif
    inline void falling(bool powered){
        pending=true;
        ready=false;
        timing=false;
        if(powered)locked=true;
    }
    bool check(uint32_t now,bool high,bool live){
        if(!high)falling(live);
        if(pending && live)locked=true;
        pending=false;
        if(locked || !high)return false;
        if(!timing){since=now;timing=true;}
        if(uint32_t(now-since)>=quietUs)ready=true;
        return ready;
    }
};
} // namespace titan
