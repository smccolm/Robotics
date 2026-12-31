"""AG01 controller trials. Engineering sensitivity limits, pending load tests."""
from dataclasses import replace

# Additional mass per station above the original tie design. Includes reserve.
MOUNT_KG=.012

def setting(upper,side):
    # 0.1% initial + opposite 25 ppm/K drift over 50 K. Allow ±10 nA at FB.
    tolerance=.001+25e-6*50
    r_high=upper*(1+side*tolerance)
    r_low=10000*(1-side*tolerance)
    # 1% reference plus 20 mV reserved for static regulation uncertainty.
    return (1+side*.01)*(1+r_high/r_low)+side*(10e-9*r_high+.020)


SERVO=tuple(setting(42200,i) for i in (-1,0,1))
LOGIC=tuple(setting(40200,i) for i in (-1,0,1))


LOCAL_UF=22.
LOCAL_LEAK=22e-6  # KEMET T598B226M010ATE070, rated 25 C maximum


def with_bypass(timing):
    # X profile gives 470 nominal and 564 worst downstream. AK is after U7.
    scale=1.2 if timing.capacitance==564 else 1.
    return replace(timing,capacitance=timing.capacitance+3*LOCAL_UF*scale)


def timing_for(timing,index=None):
    s,l=(1,1) if index is None else ((index//3)%3,(index//9)%3)
    out=SERVO[s]
    return replace(with_bypass(timing),output=out,logic_v=LOGIC[l],led_A=3*(out-.9)/489)
