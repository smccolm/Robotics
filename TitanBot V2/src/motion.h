#pragma once
#include "telemetry.h"

namespace titan {
// AF01 AV, Pololu 2862 with SA0 left open. Diagnostic data only.
// No heading correction or motor enable depends on these samples.
struct Motion {
    enum : uint8_t { IMU=0x6b, MAG=0x1e };
    bool imu=false, mag=false, checked=false, imuOK=false, magOK=false;
    bool drainG=true, drainM=true;
    uint32_t checkedAt=0;
    CompassSample last={};
    CompassSample current(uint32_t now) const {
        if(uint32_t(now-last.ms)>60)return {last.ms,0,0,0,false,false};
        return last;
    }
    // One shared poll timestamp in AP03. Read after this tick's control
    // output and feedback. A 30 ms+ stall cannot reuse a past config check.
    template<class Bus>
    void tick(Bus &bus,uint32_t now){
        const uint32_t age=now-last.ms;
        if(age>=50)last=sample(bus,now);
        else if(age>=30 && !checked)verify(bus,now);
    }

    static int16_t word(const uint8_t* d){
        return int16_t(uint16_t(d[0])|(uint16_t(d[1])<<8));
    }
    template<class Bus>
    void begin(Bus &bus) {
        *this=Motion{};
        uint8_t id=0;
        // Do not write configuration to an unrecognized device.
        imu=bus.read(IMU,0x0f,&id,1) && id==0x6c &&
            bus.write(IMU,0x12,0x44) && // BDU and address increment
            bus.write(IMU,0x11,0x30);   // 52 Hz, +/-250 dps
        mag=bus.read(MAG,0x0f,&id,1) && id==0x3d &&
            bus.write(MAG,0x22,0x03) && // power down during setup
            bus.write(MAG,0x20,0x74) && // UHP XY, 20 Hz
            bus.write(MAG,0x21,0x00) && // +/-4 gauss
            bus.write(MAG,0x23,0x0c) && // UHP Z, little endian
            bus.write(MAG,0x24,0x40) && // block data update
            bus.write(MAG,0x22,0x00);   // continuous conversion
    }
    // Keep verification off the sample tick. A missed check suppresses
    // one sample. Never restore a reset device silently during a run.
    template<class Bus>
    void verify(Bus &bus,uint32_t now){
        uint8_t cfg[5]={};
        imuOK=imu && bus.read(IMU,0x11,cfg,2) && cfg[0]==0x30 && cfg[1]==0x44;
        magOK=mag && bus.read(MAG,0xa0,cfg,5) && cfg[0]==0x74 &&
              cfg[1]==0 && cfg[2]==0 && cfg[3]==0x0c && cfg[4]==0x40;
        checked=true;
        checkedAt=now;
    }
    template<class Bus>
    CompassSample sample(Bus &bus,uint32_t now){
        CompassSample s={now,0,0,0,false,false};
        uint8_t status=0,d[7]={};
        const bool fresh=checked && uint32_t(now-checkedAt)<=25;
        checked=false;
        // Flush a whole vector on startup and after interrupted transfers.
        // The first good read can contain values latched before the failure.
        if(!fresh || !imuOK || !bus.read(IMU,0x1e,&status,1))drainG=true;
        else if(drainG || (status&2)){
            if(!bus.read(IMU,0x22,d,6))drainG=true;
            else{
                const int16_t z=word(d+4);
                if(!drainG && z>-28571 && z<28571){s.gz=z;s.gyro=true;}
                drainG=false;
            }
        }
        // LIS3MDL requires the subaddress high bit for multi-byte reads.
        // Drain Z too, even though the compact packet only carries X/Y.
        if(!fresh || !magOK || !bus.read(MAG,0xa7,d,7))drainM=true;
        else{
            const int16_t x=word(d+1),y=word(d+3),z=word(d+5);
            if(!drainM && (d[0]&8) && !(d[0]&0xf0) &&
               x>-27368 && x<27368 && y>-27368 && y<27368 && z>-27368 && z<27368){
                s.mx=x;s.my=y;s.compass=true;
            }
            drainM=false;
        }
        return s;
    }
};
} // namespace titan
