"""Wire encoder shared by simulator and explicitly selected bench client."""

import struct

TRIPS = [
    "idle",
    "armed",
    "timeout",
    "supply",
    "overcurrent",
    "interlock",
    "bridge",
    "bus",
    "stall",
    "overheat",
    "range",
    "blower tach",
    "temperature probe",
    "temperature rise",
    "energy limit",
    "thermal response",
]


# S jaw interlock. Values follow src/control.h on both USB and UDP.
LEGACY, CHECK, NORMAL, HELD, WAIT, READY, OPENING = range(7)
INSPECTED, OPEN_JAWS = 4, 5
JAW_LABELS = ("legacy", "inspect jaws", "normal", "check load", "neutral dwell", "ready to release", "opening")


def frame(session, seq, mode, axes=(0, 0, 0, 0, 0)):
    return struct.pack("<II5hBB", session, seq, *(round(v * 1000) for v in axes), mode, 2)


# Compact V2 only. The extra word copies the robot's last broadcast time.
BEACON=struct.Struct("<4sII")


def timed_frame(session, seq, mode, echo, axes=(0, 0, 0, 0, 0)):
    if mode not in (1,2,INSPECTED,OPEN_JAWS):
        raise ValueError("Only actuator and inspection commands carry an echo")
    return struct.pack("<II5hBBI", session, seq, *(round(v * 1000) for v in axes), mode, 3, echo)

# Compact status. See src/telemetry.h for the transmitting layout.
STATUS=struct.Struct("<4s11I3hH16B21f")


def decode_status(data):
    if len(data)!=STATUS.size:
        raise ValueError("AP03 datagram length")
    (tag,session,ms,seq,age,late,fl,fr,rl,rr,fan,sensor_ms,gz,mx,my,rpm,
     trip,brake,run,driver,bus,gyro,mag,cooling,blower,temp_ok,lock,phase,cause,side,pad1,pad2,
     volts,amps,temp,cm,peak,*tail)=STATUS.unpack(data)
    if tag!=b"AP03" or pad1 or pad2 or cooling!=1 or lock>1:
        raise ValueError("AP03 header or compact configuration")
    total,demand,rise,fall,logic,busy=tail[10:]
    return dict(wire=3,session=session,ms=ms,seq=seq,age=age,late=late,trip=trip,
                ticks=[fl,fr,rl,rr],fan=fan,sensor_ms=sensor_ms,gyro_ok=gyro,gz_raw=gz,
                mag_ok=mag,mag_xy=[mx,my],rpm=rpm,brake=brake,run_ok=run,fault_n=driver,
                bus_ok=bus,cool_req=cooling,cool_ok=blower,temp_ok=temp_ok,return_lock=lock,
                jaw_phase=phase,V=volts,A=amps,C=temp,cm=cm,rise_C=peak,local_C=tail[:10],
                guard=[cause,total,demand,rise,fall,logic,side,round(busy,3)])
