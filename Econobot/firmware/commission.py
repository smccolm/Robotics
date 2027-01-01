"""Passive Pico WH commissioning. Leave all eight motor wires disconnected.

Copy this file and the generated pinmap.py to the Pico. Run at the REPL with
import commission; commission.observe(). No PWM setup or motor commands.
"""
from pinmap import STATIONS
TRANSITION=(0,1,-1,0, -1,0,0,1, 1,0,0,-1, 0,-1,1,0)

def observe(samples=40):
    from machine import Pin,I2C
    from time import ticks_ms, ticks_diff
    bus=I2C(0,sda=Pin(8),scl=Pin(9),freq=100000)
    addresses=bus.scan()
    print('I2C',addresses)
    if 108 not in addresses:
        raise RuntimeError('5329 default address missing')

    pair=[(Pin(a,Pin.IN),Pin(b,Pin.IN)) for name,channel,a,b in STATIONS]
    def ab(idx):
        a,b=pair[idx]
        return a.value()*2+b.value()
    last=[ab(i) for i in range(4)]
    print('By hand, slowly turn one drive station at a time',STATIONS)
    print('FL,FR,RL,RR,missed_transitions')
    for _ in range(samples):
        start=ticks_ms()
        count=[0,0,0,0]
        missed=0
        while ticks_diff(ticks_ms(),start)<250:
            for i in range(4):
                now=ab(i)
                if (now^last[i])==3:missed+=1
                count[i]+=TRANSITION[4*last[i]+now]
                last[i]=now
        print(*count,missed,sep=',')
