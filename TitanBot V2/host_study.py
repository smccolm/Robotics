"""BD. Independent hot-return, end-contact and lap placement sensitivities."""
import json
from itertools import product
from math import sin, cos, radians, tan
import numpy as np
from deck import OUT,FAB,table,read
from host_leads import TAGS,spec

# AF01 and AA01 already share the power ground. Deliberately remove
# AA2.2, hold the commanded peak and assign every ampere to AA1.1.
# Give the unmodeled logic electronics an additional 50 mA in this screen.
EXTRA=.050
# Belden nominal ohms/metre at 20 C. Use generic copper equivalents for
# stranded cross section, density, thermal conductivity and heat capacity.
GAUGES={26:(.129,.130),22:(.326,.0531)}
T=np.array([.1,1.,5.,10.,30.,60.])
RHO=8890.
CP=385.
K=388.
ALPHA=.00393


def rod(awg,mm,amps,ambient,sink,pad,n=40):
    """Equal copper volumes, two lumped joints. Exact time integration.

    sink is thermal resistance in K/W at each end. A zero setting means
    no heat escapes. No credit for convection, solder mass or insulation.
    """
    area,resistance=GAUGES[awg]
    dx=.001*mm/n
    area*=1.e-6
    capacity=area*dx*CP*RHO
    axial=K*area/dx
    generation=amps**2*resistance*dx
    q=np.full(n,generation*(1+ALPHA*(ambient-20)))
    # All joint heating enters the rod. The deck connection is fixed
    # at 1 mOhm. The pad contact can be nominal or resistive.
    q[0]+=amps**2*.001
    q[-1]+=amps**2*pad
    operator=np.eye(n)*(ALPHA*generation)
    d=np.diff(np.eye(n),axis=0)
    operator-=axial*d.T@d
    if sink:
        for i in (0,n-1):operator[i,i]-=1./(sink+.5/axial)
    values,basis=np.linalg.eigh(operator/capacity)
    weights=(q/capacity)@basis
    gain=np.expm1(T[:,None]*values)/values
    temperature=ambient+(gain*weights)@basis.T
    return temperature,values[-1]


def thermal(paths):
    load=max(row[4] for row in paths["currents"] if row[0]=="AA2.2 open")+EXTRA
    finished=read(FAB/"host-leads.csv")[0]
    assert finished["deck"]=="AA1.1" and int(finished["AWG"])==22
    rows=[]
    for awg,ambient,sink,pad in product((26,22),(25,45,65),(0,40,160,400),(.001,.005,.010,.025)):
        mm=26.05+2.02 if awg==26 else float(finished["finished_mm"])
        theta,eigen=rod(awg,mm,load,ambient,sink,pad)
        peak=theta.max(axis=1)
        # Failure to meet the insulation screen ends the interpretation.
        # Temperatures after a threshold crossing are extrapolations.
        rows.append([awg,round(mm,3),round(load,7),ambient,sink,pad*1000,
            round(load**2*GAUGES[awg][1]*mm*(1+ALPHA*(ambient-20)),5),
            *np.round(peak,4),int(peak[-1]<=105),round(eigen,8)])
    return rows


def lap_checks():
    # Actual solder contact rectangle in host_leads.lap, rotating around
    # the nominal pad centre. Evaluate extreme vertices against the land.
    pads=read("electronics/edge/pads.csv")
    deck=read("electronics/deck/contacts.csv")
    rows=[]
    for k in TAGS:
        wire=spec(k)
        pad=next(p for p in pads if p["part"]=="J1" and p["pin"]==k[-1])
        d=next(p for p in deck if p["group"]=="AA1" and p["pin"]==k[-1])
        assert d["net"]==pad["net"]
        hx=float(pad["width_mm"])/2
        hy=float(pad["height_mm"])/2
        # From y=-0.92 to +0.89 mm relative to the pad centre.
        points=np.array(list(product((-(wire[2]+.22),wire[2]+.22),(-.92,.89))))
        for x,y,angle in product((-.25,-.10,0.,.10,.25),(-.25,-.10,0.,.10,.25),(-5,-2,0,2,5)):
            a=radians(angle)
            q=points@np.array([[cos(a),sin(a)],[-sin(a),cos(a)]])+[x,y]
            gap=np.min([hx,hy]-np.abs(q))
            rows.append([k,x,y,angle,round(gap,6),int(gap>=0)])
    return rows


def bore_checks():
    rows=[]
    for k in TAGS:
        diam=2*spec(k)[2]
        for bore,delta,tilt,shift in product((.95,1.,1.05,1.10),(-.03,0.,.03),(0,1,2,4),(0.,.025,.05,.10)):
            r=(diam+delta)/2
            margin=bore/2-r/cos(radians(tilt))-1.6*tan(radians(tilt))-shift
            rows.append([k,bore,round(2*r,3),tilt,shift,round(margin,6),int(margin>=0)])
    return rows


def run():
    paths=json.loads((OUT/"bc-paths.json").read_bytes())
    h=thermal(paths)
    laps=lap_checks()
    bores=bore_checks()
    table(OUT/"bd-heat.csv",("AWG copper_mm load_A ambient_C end_K_W pad_mOhm wire_start_mW "
           "peak_100ms_C peak_1s_C peak_5s_C peak_10s_C peak_30s_C peak_60s_C within_105C max_eigenvalue").split(),h)
    table(OUT/"bd-lap.csv","wire across_mm along_mm angle_deg edge_mm contained".split(),laps)
    table(OUT/"bd-bores.csv","wire hole_mm core_mm tilt_deg offset_mm gap_mm clear".split(),bores)
    print("Copper load",h[0][2])
    for awg in GAUGES:
        n=[x for x in h if x[0]==awg]
        print(awg,len(n),sum(r[-2] for r in n),[r[7:13] for r in n if r[3]==65 and r[4] in (0,160) and r[5]==1])
    print("Lap",len(laps),sum(r[-1] for r in laps),"Bores",len(bores),sum(r[-1] for r in bores))


if __name__=="__main__":run()
