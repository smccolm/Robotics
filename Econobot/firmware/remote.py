"""Pico WH MicroPython entry point. Run on blocks first. Radio remains off."""
from machine import I2C, Pin, UART, WDT, disable_irq, enable_irq
from time import ticks_ms, ticks_diff, sleep_ms
from control import Regulator
from pinmap import STATIONS, LINK, LOOP
from receiver import Receiver, registers
from commission import TRANSITION

# Provisional orientation. Check against hand-turned encoders before floor use.
MOTOR=(1,-1,1,-1)
ENCODER=(1,-1,1,-1)
ADDRESS=0x6c

def run():
    bus=I2C(0,sda=Pin(8),scl=Pin(9),freq=400000)
    def output(data):bus.writeto_mem(ADDRESS,0x26,data)
    off=bytes(32)
    # Configure PCA9685 in sleep, clear motor outputs and wake with AI enabled.
    bus.writeto_mem(ADDRESS,0,b'\x30')
    bus.writeto_mem(ADDRESS,0xfe,b'\x79')
    output(off)
    bus.writeto_mem(ADDRESS,0,b'\x20')
    sleep_ms(2)
    uart=UART(1,19200,tx=Pin(LINK[0]),rx=Pin(LINK[1]),timeout=0,rxbuf=128)
    uart.read()
    command=Receiver()
    loop=Regulator(LOOP)
    inputs=[(Pin(a,Pin.IN),Pin(b,Pin.IN)) for _,_,a,b in STATIONS]
    counter=[0]*4
    last=[a.value()*2+b.value() for a,b in inputs]
    def handler(i):
        a,b=inputs[i]
        def edge(pin):
            v=a.value()*2+b.value()
            counter[i]+=TRANSITION[last[i]*4+v]
            last[i]=v
        return edge
    callbacks=[handler(i) for i in range(4)]
    for i,pair in enumerate(inputs):
        for p in pair:p.irq(handler=callbacks[i],trigger=Pin.IRQ_RISING|Pin.IRQ_FALLING,hard=True)
    watch=WDT(timeout=650)
    t=ticks_ms()
    fault=False
    try:
        while True:
            now=ticks_ms()
            dt=ticks_diff(now,t)
            if dt<20:
                sleep_ms(1)
                continue
            t=now
            data=uart.read()
            cmd=command.tick(data,dt)
            counts=[0,0,0,0]
            irq=disable_irq()
            for i in range(4):
                counts[i]=counter[i]*ENCODER[i]
                counter[i]=0
            enable_irq(irq)
            fault=fault or dt>65
            if cmd is None or fault:
                output(off)
                for i in range(4):loop.duty[i]=loop.acc[i]=loop.speed[i]=loop.still[i]=0
            else:
                # No divider on a regulated power bank. Feed-forward uses nominal bus.
                drive=loop.update(cmd,counts,5.,dt*.001)
                reverse=any(u*n < -1.5 for u,n in zip(drive,counts))
                fault=bool(loop.fault) or reverse
                output(off if fault else registers(drive,STATIONS,MOTOR))
            uart.write(b'F' if fault else b'K')
            watch.feed()
    finally:
        output(off)

if __name__=='__main__':run()
