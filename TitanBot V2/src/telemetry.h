#pragma once
#include "feedback.h"
#include <cstddef>

namespace titan {
// AP03 is specific to the compact build with paired probes and jaw recovery.
// The controller and host use the same little-endian 32-bit float layout.
struct CompassSample {
    uint32_t ms;
    int16_t gz, mx, my;
    bool gyro, compass;
};

struct Status {
    char tag[4];
    uint32_t session, ms, seq, age, late, ticks[4], fan, sensorMs;
    int16_t gz, mx, my;
    uint16_t rpm;
    uint8_t trip, brake, run, driver, bus, gyro, compass, cooling, blowerOK, tempOK,
            returnLock, phase, cause, side, reserved[2];
    float volts, amps, temperature, cm, peak, local[10];
    float total, demand, rise, fall, logicRise, busy;
};
static_assert(sizeof(Status)==156 && offsetof(Status,gz)==48 &&
    offsetof(Status,trip)==56 && offsetof(Status,volts)==72, "AP03 layout");

// Only a clock entered into the receiver's history may authorize an echo.
inline Status snapshot(const Controller &c, const Inputs &in, const CompassSample &s,
                       uint32_t fan, Feedback &rx, uint32_t now){
    const auto clock=rx.issue(c,now);
    const auto &r=c.response;
    Status packet={{'A','P','0','3'},clock.session,clock.ms,c.sequence,now-c.last,rx.rejected,
        {},fan,s.ms,s.gz,s.mx,s.my,c.blower.rpm,
        uint8_t(c.state),uint8_t(c.brake),in.run,in.driver,in.bus,s.gyro,s.compass,
        c.needsCooling(),c.blower.valid(now),c.probeOK(now),c.returnLock,
        uint8_t(c.recovery),uint8_t(r.cause),r.side,{},
        in.volts,in.amps,in.temp,in.cm,c.estimate(),{},
        r.total/1e6f,r.demand/1e6f,r.rise,r.fall,r.logicRise,r.busyMs*.001f};
    for(unsigned i=0;i<4;++i)packet.ticks[i]=in.ticks[i];
    for(unsigned i=0;i<10;++i)packet.local[i]=c.local.sample[i];
    return packet;
}
} // namespace titan
