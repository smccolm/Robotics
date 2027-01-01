"""Drop on a hard plane in the wheel frame. Units g, mm, ms, N, MPa.
Angular normal is positive towards the nut. Positive phase loads the screw.
The two station coordinates move independently throughout all contacts.
"""
import csv,json
from functools import lru_cache
import numpy as np
from . import drop
from .landing_cad import OUT, RADIUS, PROFILES, load
from .landing_pad import HEIGHT, WIDTH, FILLET, TOE, WALL

G=drop.G
D=1.992
PAD=53988.3*.00689475729
PIN=330*6.89475729
STATIC=250.
PITCH=.01
TRAVEL=6.

@lru_cache(None)
def mass(padded=True):
    # Replace changed parts by volume rather than scaling impact energy.
    # Use the entire bush at steel density. The C350 and core substitution
    # increase inertia even though the external geometry stays the same.
    if padded=="open":return mass("rib")
    if padded=="wide":
        robot,wheel=mass("rib")
        delta=max(r["added_g"] for r in json.loads((OUT/"wide-fit.json").read_text()).values())
        return robot+4*delta,wheel+delta
    robot,wheel=drop.masses()
    def v(name):
        return load(name).Volume(1e-7)
    ring=sum(v(n) for n in (("L04","L05") if padded else ("L02","L03")))*.00443
    if padded:ring+=sum(v(n) for n in ("L06","L07"))*.00125
    rim=(v("O01-FR-RL")+v("O02-FR-RL")-v("Rim-Inner-FR-RL")-v("Rim-Outer-FR-RL"))*.00443
    # Do not take mass credit for removed ball bearings.
    added=ring+rim+9*(v("O03")*(.0081-.0077)+v("O04")*(.00443-.0011)+2*v("L01")*.0079)
    if padded in ("back","rib"):
        tags=("L31","L32","L33","L34") if padded=="rib" else ("L21","L22","L23","L24")
        added=sum(v(n) for n in tags[:2])*.0081+sum(v(n) for n in tags[2:])*.00125+rim
        added+=sum(v("B-"+n)-v(n) for n in ("O01-FR-RL","O02-FR-RL"))*.00443
        added+=9*(v("O03")*.0004+v("L15")*.00443-v("O04")*.0011+
                  v("L16")*.0081+2*v("L17")*.0079+2*v("L18")*.0081)
    if padded=="thin":
        added=sum(v(n) for n in ("L11","L12"))*.00443+sum(v(n) for n in ("L13","L14"))*.00125+rim
        added+=9*(v("O03")*.0004+v("L15")*.00443-v("O04")*.0011+
                  v("L16")*.0081+2*v("L17")*.0079+2*v("L18")*.0081)
    return robot+4*added,wheel+added

def integrate(g,k,z):
    """Resultant of unilateral elastic columns at arbitrary displacements."""
    order=g.argsort()
    g=g[order]
    slopes=k[order]
    offsets=slopes*g
    j=g.searchsorted(z)
    return z*np.r_[0,slopes.cumsum()][j]-np.r_[0,offsets.cumsum()][j]

def roller(phase,tilt,depth,grid=28,tread=drop.TREAD,profile=None):
    s,r,core=drop.profile() if profile is None else profile
    a,t=np.deg2rad([phase,tilt])
    b=(np.sin(a)*np.cos(t)+np.sin(t))/np.sqrt(2)
    c=np.sqrt(max(0,1-b*b))
    # A near-axial roller is far behind the cheek in the applicable range.
    if c<.05 or drop.OFFSET*np.cos(a)*np.cos(t)+abs(b)*13.8+c*5.2<30-depth.max():
        return np.zeros_like(depth),None
    z=s[0]+(np.arange(2*grid)+.5)*(s[-1]-s[0])/(2*grid)
    rad=np.interp(z,s,r)
    u=np.sqrt(1-((np.arange(grid)+.5)*2/grid-1)**2)[:,None]*rad
    surface=drop.OFFSET*np.cos(a)*np.cos(t)+b*z+c*u
    gap=30-surface
    area=np.maximum(0,c-b*rad*np.gradient(rad,z)/u)*(2*rad/grid)*(z[1]-z[0])
    # Keep the same 75% stiffening stop as the original FE wheel.
    width=np.broadcast_to(rad-core,gap.shape)
    use=(gap<=depth.max())&(area>0)
    if not use.any():return np.zeros_like(depth),None
    g,k,w=gap[use],area[use],width[use]
    arm=np.broadcast_to(z-b*u/c,gap.shape)[use]
    g=np.r_[g,g+.75*w]
    k=np.r_[k*tread/w,k*drop.STOP]
    return integrate(g,k,depth),(g,k,np.tile(arm,2),b,c)

def reactions(record,x,thin=False):
    if record is None:return np.zeros(7)
    g,k,arms,b,c=record
    f=k*np.maximum(x-g,0)
    normal=f.sum()
    # Side thrust goes into one end. Overhung patches can unload the
    # opposite end, so retain signed reactions before taking maxima.
    def split(lo,hi):
        outer=(f@(arms+lo))/(lo+hi)
        return np.array([normal-outer,outer])*c
    centre=12.6 if thin else 12.65
    radial=split(centre,centre)
    ends=split(15.03,14.90)
    moment=np.max(abs(ends)*np.array([15.03-12.65,14.90-12.65]))
    bend=32*moment/(np.pi*D**3)
    thrust=normal*abs(b)
    shear=4/3*abs(ends).max()/(np.pi*D*D/4)
    axial=thrust/(np.pi*D*D/4)
    vm=np.hypot(bend+axial,np.sqrt(3)*shear)
    # Beam on end bushings. Evaluate core moment at every loaded station.
    order=arms.argsort()
    a=arms[order]; q=f[order]*c
    core=radial[0]*np.maximum(0,a+12.65)+radial[1]*np.maximum(0,a-12.65)
    core-=a*q.cumsum()-(a*q).cumsum()
    stress=abs(core).max(initial=0)*4*2.35/(np.pi*(2.35**4-1.2**4))
    if thin:
        from .landing_journal import Bearing
        if max(abs(radial))<.1:return np.zeros(10)
        result=journal().solve(radial)
        vm=np.hypot(result["pin"]+axial,np.sqrt(3)*result["shear"])
        # Use the key valley radius as the net section for the entire midspan.
        core=radial[0]*np.maximum(0,a+centre)+radial[1]*np.maximum(0,a-centre)
        core-=a*q.cumsum()-(a*q).cumsum()
        stress=abs(core).max(initial=0)*4*2.35/(np.pi*(2.35**4-2.075**4))
        return np.array([abs(radial).max(),vm,abs(ends).max(),thrust,stress,normal,result["pin"],
                        result["sleeve"],result["contact"],result["deflection"]])
    return np.array([abs(radial).max(),vm,abs(ends).max(),thrust,stress,normal,bend])

@lru_cache(None)
def journal():
    from .landing_journal import Bearing
    return Bearing(93)

@lru_cache(None)
def response(side,padded,h):
    if padded=="open":return table(OUT/f"open-{side}-{h}.csv",side,h)
    if side=="inside" and padded=="wide":
        return table(OUT/f"wide-{h}.csv",side,h)
    if side=="inside" and padded=="rib" and h in (.22,.17):
        return table(OUT/"inboard.csv",side,h)
    if side=="outside" and padded in ("wide","rib"):
        return table(OUT/"rib.csv",side,max(.285,h))
    return table(OUT/("rib.csv" if padded=="rib" else "back.csv" if padded=="back" else "thin.csv" if padded=="thin" else "padded.csv" if padded else "flange.csv"),side,h)

def table(path,side,h):
    data=drop.read_rows(path)
    rows=[r for r in data if r["side"]==side and float(r["h"])==h]
    assert len(rows)==29,(side,h,len(rows))
    return {k:np.array([float(r[k]) for r in rows]) for k in rows[0] if k!="side"}

def meridian(side,n=48):
    top=HEIGHT[side]; f=FILLET+WIDTH[side]
    a=(np.arange(n)+.5)*np.pi/(2*n)
    mid=(np.arange(n)+.5)/n
    # Radial band, toroidal round and side face in local (r,z).
    r=np.r_[np.full(n,RADIUS),RADIUS-f+f*np.cos(a),RADIUS-f-(RADIUS-f-TOE)*mid]
    z=np.r_[WALL+.30+(top-f-WALL-.30)*mid,top-f+f*np.sin(a),np.full(n,top)]
    nr=np.r_[np.ones(n),np.cos(a),np.zeros(n)]
    nz=np.r_[np.zeros(n),np.sin(a),np.ones(n)]
    ds=np.repeat([top-f-WALL-.30,f*np.pi/2,RADIUS-f-TOE],n)/n
    return r,z,nr,nz,ds

def guard(side,tilt,x,padded=True,h=.285,pad=PAD,n=48,nonlinear=False):
    deg=tilt*(1 if side=="outside" else -1)
    a=np.deg2rad(deg)
    co,si=np.cos(a),np.sin(a)
    response_data=response(side,padded,h)
    def sample(k):
        return np.interp(max(deg,0),response_data["tilt_deg"],response_data[k])
    k=sample("stiffness_N_mm")
    if not padded:
        reach=sample("reach_mm") if deg>=0 else RADIUS*co+(WALL+.57)*si
        return np.maximum(x+reach-30,0)*k,reach,sample("peak_MPa_N"),k
    # Symmetric azimuthal strips, correct projected areas. Only the
    # exterior, not the hidden bondline, can touch the floor.
    r,z,nr,nz,ds=meridian(side,n)
    theta=(np.arange(6*n)+.5)*np.pi/(6*n)
    rot=co*np.cos(theta[:,None])
    g=30-(rot*r+si*z)
    A=(2*np.pi/len(theta))*r*ds*np.maximum(0,nr*rot+nz*si)
    reach=(co*r+si*z).max()
    valid=(A>0)&(g<x.max())
    s=np.arange(0,WIDTH[side]*1.5,.002)
    f=integrate(g[valid],pad*A[valid]/WIDTH[side],s+30-reach)
    if nonlinear:
        # Compare a second, finite-compression law at identical initial
        # modulus. Sum piecewise tangent increments over the same columns.
        w=WIDTH[side]
        knots=np.arange(0,.961,.02)
        stress=pad*((1-knots)**-2-(1-knots))/3
        tangent=np.diff(stress)/np.diff(knots)
        inc=np.diff(np.r_[0.,tangent])
        f=sum(change/pad*np.interp(s-strain*w,s,f,left=0.)
              for strain,change in zip(knots[:-1],inc))
    u=s+f/k
    # The normal stiffness of the metal and the pad act in series.
    y=x+reach-30
    force=np.interp(y,u,f)+k*np.maximum(y-u[-1],0)
    return force,reach,sample("peak_MPa_N"),k

def flight(curves,masses,wheel,mount,dx,dt=.002,damping=0.):
    """Vectorized velocity Verlet. Wheel plus sprung load, starting just
    before contact and including re-contacts during the first rebound."""
    mass=np.asarray(masses)
    k=np.where(mass>wheel,mount,0.)
    n=len(mass)
    sprung=np.where(mass>wheel,mass-wheel,wheel)
    y=np.zeros(n)
    x=y.copy()
    v=y+drop.SPEED
    u=v.copy()
    a=y+G
    b=a.copy()
    t=np.arange(n)
    peak=np.zeros_like(x)
    compression=peak.copy()
    error=peak.copy()
    w=np.cumsum((curves[:,1:]+curves[:,:-1])*(dx/2),axis=1)
    work=np.column_stack((np.zeros(n),w))
    loss=np.zeros(n)
    station=np.zeros(n)
    reduced=np.where(k>0,wheel*sprung/(wheel+sprung),0.)
    decay=np.exp(-.5*dt*damping*(1/wheel+1/sprung))
    def damp():
        rel=u-v
        station[:]=np.maximum(station,abs(k*(y-x)+np.where(k>0,damping,0.)*rel))
        loss[:]+=.5*reduced*(1-decay**2)*rel**2
        impulse=reduced*(1-decay)*rel
        v[:]+=impulse/wheel
        u[:]-=impulse/sprung
    for step in range(1,int(20/dt)+1):
        v+=a*(dt/2)
        u+=b*(dt/2)
        if damping:damp()
        x+=v*dt
        y+=u*dt
        if damping:damp()
        peak=np.maximum(peak,x)
        z=np.maximum(0,x)/dx
        i=z.astype(int)
        f0=curves[t,i]
        force=f0+(curves[t,i+1]-f0)*(z-i)
        compression=np.maximum(compression,abs(y-x))
        p=k*(y-x)
        a=G+(p-force)/wheel
        b=G-p/sprung
        v+=a*(dt/2)
        u+=b*(dt/2)
        if step%10==0:
            pot=work[t,i]+.5*(f0+force)*(z-i)*dx
            energy=wheel*(.5*v*v-G*x)+(mass-wheel)*(.5*u*u-G*y)+.5*p*(y-x)+pot
            error=np.maximum(error,abs((energy+loss)/(mass*G*drop.HEIGHT)-1))
        # Integrate a fixed window. An undamped station can drive the
        # free wheel back into the floor after an apparent separation.
    return (peak,station,error,compression) if damping else (peak,compression*k,error)

def angles():
    return np.unique(np.r_[np.arange(-90,91),np.arange(-5,5.01,.125)])

def evaluate(tilts,phases,padded=True,h=.285,dx=PITCH,dt=.002,mount=300.,pad=PAD,grid=28,tread=drop.TREAD,nonlinear=False,damping=0.):
    global RADIUS
    thin=padded in ("thin","back","rib","wide","open")
    if thin:
        from . import landing_pad
        if padded=="wide":landing_pad.select_wide()
        elif padded in ("rib","open"):landing_pad.select_rib()
        elif padded=="back":
            from . import landing_back
            landing_back.select()
        else:landing_pad.select_thin()
        RADIUS=landing_pad.RADIUS
    elif RADIUS!=29.80:
        raise ValueError("Run the thin and thick families in separate processes")
    robot,wheel=mass(padded)
    distances=np.arange(0,TRAVEL,dx)
    rows=[]; curves=[]; modes=[]; cases=[]
    for tilt in tilts:
        # Start at the furthest projected contact of either cheek or
        # nominal 30 mm tyre envelope. Account for projections beyond R30.
        def pair(xx):
            return [guard(side,tilt,xx,padded,h,pad,grid*2,nonlinear) for side in PROFILES]
        guards=pair(np.array([30.]))
        angle=np.deg2rad(abs(tilt))
        offset=max(30*np.cos(angle)+12.7*np.sin(angle),*[r[1] for r in guards])-30
        x=distances-offset
        guards=pair(x)
        reach=max(r[1] for r in guards)
        # Rotation cannot matter if even the enclosing tread cylinder
        # cannot reach the floor over the entire computed displacement.
        possible=30*np.cos(angle)+12.7*np.sin(angle)>=reach-TRAVEL
        for phase in phases if possible else [0.]:
            curve=guards[0][0]+guards[1][0]
            rollers=[]
            if possible:
                for shift in np.arange(-160,161,40):
                    c,r=roller(phase+shift,tilt,x,grid,tread)
                    if r is not None:
                        curve=curve+c
                        rollers.append(r)
            cases.append((phase,tilt,guards,rollers,offset))
            curves.append(curve)
        # Solve the work histories in modest cache-sized batches.
        if len(curves)<320 and tilt!=tilts[-1]:continue
        states=[("free",wheel),("level",robot/4),("corner",robot)]
        peaks,loads,errs,*strokes=flight(np.repeat(np.array(curves),len(states),axis=0),
             [v for label,v in states]*len(cases),wheel,mount,dx,dt,damping)
        for j,(phase,angle,gg,rollers,offset) in enumerate(cases):
            for u,(label,m) in enumerate(states):
                z=j*len(states)+u
                x=peaks[z]-offset
                bearing,vm,end,thrust,core,roller_load,bend,*extra=np.max([np.zeros(10 if thin else 7)]+[
                    reactions(r,x,thin) for r in rollers],axis=0)
                f=[]; rail=[]; strain=[]
                for side,(curve,reach,stress,k) in zip(PROFILES,gg):
                    force=np.interp(peaks[z],distances,curve)
                    f.append(force)
                    rail.append(force*stress)
                    strain.append(max(0,x+reach-30-force/k)/WIDTH[side] if padded else 0.)
                # Tread alone can touch before a guard. Include all 9 rollers.
                rows.append(dict(mode=label,tilt_deg=angle,phase_deg=phase,travel_mm=peaks[z],
                    ground_N=np.interp(peaks[z],distances,curves[j]),mount_N=loads[z],
                    journal_N=bearing,pressure_MPa=bearing/(3.6*2.31 if thin else D*2.35),axle_MPa=vm,bend_MPa=bend,
                    end_N=end,thrust_N=thrust,core_MPa=core,tread_N=roller_load,
                    inside_N=f[0],outside_N=f[1],inside_MPa=rail[0],outside_MPa=rail[1],
                    compression=max(strain),energy_error=errs[z]))
                if damping:rows[-1]["stroke_mm"]=strokes[0][z]
                if thin:
                    rows[-1].update(zip(("sleeve_MPa","edge_MPa","sleeve_mm"),extra))
        curves.clear();cases.clear()
    return rows

def summarize(rows):
    result={}
    for mode in ("free","level","corner"):
        subset=[r for r in rows if r["mode"]==mode]
        result[mode]={}
        for key in list(rows[0])[3:]:
            worst=max(subset,key=lambda r:r[key])
            result[mode][key]=[round(float(worst[k]),7) for k in (key,"tilt_deg","phase_deg")]
    return result

def write(stem,rows):
    with (OUT/(stem+".csv")).open("w",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=rows[0],lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({k:v if isinstance(v,str) else round(v,8) for k,v in row.items()})
    result=summarize(rows)
    (OUT/(stem+".json")).write_text(json.dumps(result,indent=2)+"\n")
    print(stem,len(rows),result["corner"],flush=True)

if __name__=="__main__":
    import sys
    if "--open" in sys.argv:
        nonlinear="--nonlinear" in sys.argv
        write("open-nonlinear" if nonlinear else "open-linear",
              evaluate(angles(),np.arange(-20,20.01,.5),"open",nonlinear=nonlinear))
        sys.exit()
    if "--nonlinear" in sys.argv:
        write("nonlinear",evaluate(angles(),np.arange(-20,20.01,.5),"rib",nonlinear=True))
        sys.exit()
    if "--rib" in sys.argv:
        print(mass("rib"),flush=True)
        write("ribbed",evaluate(angles(),np.arange(-20,20.01,.5),"rib"))
        sys.exit()
    if "--back" in sys.argv:
        print(mass("back"),flush=True)
        write("backed",evaluate(angles(),np.arange(-20,20.01,.5),"back"))
        sys.exit()
    if "--thin" in sys.argv:
        print(mass("thin"),flush=True)
        write("supported",evaluate(angles(),np.arange(-20,20.01,.5),"thin"))
        sys.exit()
    print(mass(),flush=True)
    write("rigid",evaluate(np.arange(-90,90.1,5),np.arange(-20,21,5),False,dx=.003,dt=.0005))
    write("protected",evaluate(angles(),np.arange(-20,20.01,.5)))
