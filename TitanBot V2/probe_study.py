"""BE. Tolerance and heat-transfer screens for the Compact ten-channel thermistor chain."""
from itertools import product
from math import pi, sqrt, radians, cos, sin, hypot
import json
import numpy as np
from deck import OUT, save, table
from compact_probes import PN, PITCH, JACKET
from protocol import TRIPS
from thermal_local import adc, replay, resistance


def exits():
    # Relative errors at each conductor, diameters including insulation.
    for body,od,offset in product((.42,.44,.46,.48,.50),(.14,.15,.16,.17,.18),(0,.01,.02,.03,.04,.06,.08)):
        wall=body/2-(PITCH/2+od/2+offset)
        gap=PITCH-od-2*offset
        yield [body,od,offset,round(wall,6),round(gap,6),int(wall>1.e-8 and gap>1.e-8)]


def alignment():
    # Shift the whole Q01 rigidly about its centre. A vertical link fits if
    # its possible centres on the two boards have a common open region.
    # Also constrain the two solder footprints to the smaller land radii.
    from be_probe_fit import pin_map
    pins=list(pin_map())
    offsets=(-.10,-.05,-.025,0,.025,.05,.10)
    for x,y,yaw,bore_loss,extra in product(offsets,offsets,(-.3,-.15,-.05,0,.05,.15,.3),
                                           (0,.025,.05),(0,.01,.02)):
        a=radians(yaw)
        limits=[]
        for link,ref,port,net,u,v in pins:
            u-=100
            dx=x+(cos(a)-1)*u-sin(a)*v
            dy=y+sin(a)*u+(cos(a)-1)*v
            sep=hypot(dx,dy)
            if link.startswith("QT"):
                rod,lo,hi,fl,fh=.254,.45,.4,.425-.365,.43-.37
            else:
                rod,lo,hi,fl,fh=.404,1.05,.6,.88-.755,.725-.625
            r=rod+extra
            lower=(lo-bore_loss-r)/2
            upper=(hi-bore_loss-r)/2
            hole=min(lower,upper,lower+upper-sep)
            # Simultaneous best-possible straight placement for each pin.
            l,h=min(lower,fl),min(upper,fh)
            fit=min(l,h,l+h-sep)
            limits.append((fit,hole,link))
        land,_,worst=min(limits)
        hole=min(t[1] for t in limits)
        yield [x,y,yaw,bore_loss,extra,worst,round(hole,6),round(land,6),
               int(hole>1.e-8),int(land>1.e-8)]


def conductance(thickness,n=96):
    # Independent parallel columns in the cured adhesive. Integrate over
    # the projected width of the 120-degree cylindrical contact. Dimensions
    # in mm so 0.9 W/(m K) gives 0.9 mW/(mm K).
    x,w=np.polynomial.legendre.leggauss(n)
    half=.25*sqrt(3)/2
    height=thickness+.25-np.sqrt(.25**2-(x*half)**2)
    return float(.9*2*half*sum(w/height))


def codes(temp,error):
    # Preserve the existing ADC uncertainty model. The cold-reading
    # corner omits self-heat and includes 10 ohms of lead and joint loss.
    r=resistance(temp)
    warm=1000*3.465**2*r/(r+22000)**2/.35 if error>=0 else 0.
    return adc(temp+warm,error,.005,10.)


def transfer():
    # Two wires of 0.10 mm solid nickel. Quantities in milliohms and
    # mW/K. The deck is conservatively fixed at the initial temperature.
    rows=[]
    fit=json.loads((OUT/"be-fit.json").read_bytes())
    for key,*_ in fit["mounts"]:
        mm=[r[11] for r in fit["probes"] if r[0][:2]==key]
        assert len(mm)==2
        area=pi*.05**2
        series=.096*sum(mm)/area
        cooling=70.3*area*sum(1/x for x in mm)
        g=conductance(.095 if key[1] in "01" else .10)
        rows.append([key,*mm,round(series,5),round(cooling,6),round(g,6)])
    return rows


def response(times,rate,g,air,cap):
    # Exact ramp response for C dT/dt = G(Tsource-T) + H(Tambient-T).
    tau=cap/(g+air)
    return 25.+rate*g/(g+air)*(times+tau*np.expm1(-times/tau))


def ramps(rows):
    # Use the least nominal adhesive conductance and greatest lead loss
    # from the ten CAD stations. The injected ramp spans 25 to 70 C.
    sink=max(r[4] for r in rows)
    g=min(r[5] for r in rows)
    for mode,rate,cap,air,error,channel in product(
            ("both bonded","one weak","both weak","both lifted"),(.5,1.5,3.,5.),
            (.4,1.2),(.025,.1,.3),(-1,0,1),range(5)):
        strengths={"both bonded":(1.,1.),"one weak":(1.,.10),
                   "both weak":(.10,.10),"both lifted":(.01,.01)}[mode]
        times=np.arange(1+round(45/rate))
        bank=np.full((len(times),10),float(codes(np.array([25.]),error)[0]))
        for j,strength in enumerate(strengths):
            head=response(times,rate,g*strength,sink+air,cap)
            bank[:,channel+5*j]=codes(head,error)
        when,peak,last,state=replay(bank)
        reached=round(min(25+rate*when,70.),4)
        yield [mode,channel,rate,cap,air,error,round(when,2),round(peak,4),
               TRIPS[state],reached,int(state in (9,12) and reached<70.)]


def run():
    fits=list(alignment())
    heads=list(exits())
    links=transfer()
    traces=list(ramps(links))
    table(OUT/"be-exit.csv","head_mm jacket_mm offset_mm wall_mm gap_mm contained".split(),heads)
    table(OUT/"be-alignment.csv",("shift_x_mm shift_y_mm yaw_deg hole_loss_mm wire_growth_mm limiting_link "
        "bore_margin_mm land_margin_mm clears_bores within_lands").split(),fits)
    table(OUT/"be-transfer.csv","pair A_mm B_mm nickel_mOhm lead_mW_K adhesive_mW_K".split(),links)
    table(OUT/"be-ramp.csv",("bond channel rate_C_s cap_mJ_K air_mW_K adc_corner seconds peak_reading_C "
        "stop_reason surface_C at_trip_before_70").split(),traces)
    cases={}
    for mode in dict.fromkeys(r[0] for r in traces):
        group=[r for r in traces if r[0]==mode]
        cases[mode]=dict(total=len(group),stopped=sum(r[-1] for r in group),
                         max_surface=max(r[-2] for r in group))
    bounded=[r for r in fits if abs(r[0])<=.025 and abs(r[1])<=.025 and abs(r[2])<=.05 and r[3]<=.025 and r[4]<=.01]
    fit=json.loads((OUT/"be-fit.json").read_bytes())
    data=dict(step=fit["step"],source=fit["source"],part=PN,od=2*JACKET,summary=cases,
              alignment=[len(fits),sum(r[-2] for r in fits),sum(r[-1] for r in fits)],
              bounded=[len(bounded),min(r[7] for r in bounded)],
              exits=[len(heads),sum(r[-1] for r in heads)])
    print(data,flush=True)
    save("be-study.json",dict(**data,transfer=links,ramps=traces))


if __name__=="__main__":run()
