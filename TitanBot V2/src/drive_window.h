#pragma once
#include <cstdint>

namespace titan {
// Compact controller only. One monotonic clock, expressed in microseconds.
// The network timestamps are its low 32 bits AFTER division by 1000.
// liveEnd, scanEnd and service are shared under the permit mux.
struct DriveWindow {
    static constexpr uint64_t scanUs=10000;
    // Allow two 20 kHz periods for all eight sequential LEDC updates and
    // the final permit check. A scheduling margin, not measured WCET.
    static constexpr uint64_t writeUs=100;
    uint64_t began=0, candidate=0, liveEnd=0, scanEnd=0;
    uint64_t service=0;
#if defined(__GNUC__)
    __attribute__((always_inline))
#endif
    inline bool attended(uint64_t now) const {return service && now-service<=2500;}
    void start(uint64_t now){began=now;}
    bool fresh(uint64_t now) const {return now-began<scanUs;}
    void propose(uint64_t now,uint32_t issuedMs,uint32_t durationMs){
        const uint64_t ms=now/1000;
        const uint32_t age=uint32_t(ms)-issuedMs;
        // Anchor to the start of the echoed millisecond. Do not add the
        // elapsed fractional tick or give a late read a new full lease.
        candidate=age<durationMs ? (ms+(durationMs-age))*1000 : 0;
    }
#if defined(__GNUC__)
    __attribute__((always_inline))
#endif
    inline bool expired(uint64_t now) const {return liveEnd && now>=liveEnd;}
    bool allows(uint64_t now,bool servos) const {
        // Only a fresh, servo-inhibited brake can follow an expired drive.
        return fresh(now) && now<candidate && (!servos || !expired(now));
    }
    void scan(){scanEnd=began+scanUs;}
    void confirm(){liveEnd=candidate;scanEnd=0;}
    void disable(){liveEnd=scanEnd=0;}
};
}
