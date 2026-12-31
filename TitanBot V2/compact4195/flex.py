"""Inextensible centreline approximation, in chassis mm. Quasi-static contact relaxation."""
import numpy as np
from scipy.optimize import brentq

def jacket(w):
    return np.array(w.get("insulation") or w.get("jacket") or w.get("outer") or w["points"],float)

def length(p):
    return np.linalg.norm(np.diff(p,axis=0),axis=1).sum()

def fit(p, delta, correction=None):
    """Endpoints and the first 0.8 mm of both exits are carried by the fitting.
    Redistribute curvature along the span while solving the arc length constraint.
    Scaling about the changing chord avoids feeding wire through a crimp.
    """
    if not np.any(delta) and correction is None:
        return p
    s = np.r_[0.,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
    a = min(np.searchsorted(s,.8,side="right")-1, len(p)//3)
    b = max(np.searchsorted(s,s[-1]-.8), len(p)*2//3)
    active = p[a:b+1]
    u = ((s[a:b+1]-s[a]) / (s[b]-s[a]))[:,None]
    chord = active[0] + u*(active[-1]-active[0])
    bow = active-chord
    span = chord + u*delta
    # Preserve the exit direction near the ends as slack permits.
    drift = delta*(u*u*(3-2*u)-u)
    # Approximate incremental sag when a formed run is lifted off its supports.
    # Small-deflection fixed-end beam under its own weight, capped by available
    # slack. Use the same displacement in either direction, including scrubs.
    # Assumed composite EI 18 N mm^2 and 2.5 g/m. Not a flex-life model.
    span_mm = min(s[b]-s[a],80.)
    load = .0025*9.80665/1000
    sag = load*span_mm**4/(384*18)
    drift[:,2] -= (16*u*(1-u)*u*(1-u)).ravel()*sag*min(1,np.linalg.norm(delta)/8)

    if correction is not None:
        drift += correction[a:b+1]
    target = length(active)
    def error(scale):
        return length(span + scale*(bow+drift))-target
    if error(0) >= 0:
        raise ValueError("Insufficient free length for withdrawal")
    upper = 1.
    while error(upper)<0:
        upper *= 2
        if upper>64:
            raise ValueError("Straight span needs a formed bend")
    scale = brentq(error,0,upper,xtol=1e-10)
    result = p.copy()
    result[a:b+1] = span + scale*(bow+drift)
    result[b:] = p[b:]+delta
    return result

def separate(paths,shift,active,radii,contact=None):
    """Resolve sampled jacket contacts at rest stops. Only free spans can move.
    The sweep separately checks intermediate frames and uncaught contacts.
    """
    import scipy.spatial
    from scipy.ndimage import gaussian_filter1d
    if not active:return {}
    mobile={n:paths[n]+shift[n] for n in active}
    fixed=[n for n in paths if n not in active]
    cloud=np.vstack([paths[n]+shift[n] for n in fixed])
    tree=scipy.spatial.cKDTree(cloud)
    sizes=[len(mobile[n]) for n in active]
    ids=np.repeat(np.arange(len(sizes)),sizes)
    r=np.repeat([radii[n] for n in active],sizes)
    fixed_r=np.repeat([radii[n] for n in fixed],[len(paths[n]) for n in fixed])
    base=np.vstack(list(mobile.values()))
    p=base.copy()
    free=np.concatenate([np.minimum(1,np.maximum(0,np.minimum(s,s[-1]-s)-.85)/2)
                         for s in (np.r_[0,np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))] for q in mobile.values())])
    edges=np.flatnonzero(ids[:-1]==ids[1:])
    mid=np.flatnonzero(ids[:-2]==ids[2:])+1
    def add(F,index,values):
        for a in range(3):
            F[:,a]+=np.bincount(index,values[:,a],minlength=len(F))
    if contact:
        dll,positions,goal_lengths=contact
        clearance=r+.24
        obstacle=np.zeros_like(p)
    for it in range(22 if contact else 62):
        if not it%6:
            here=scipy.spatial.cKDTree(p)
            pairs=here.sparse_distance_matrix(tree,2.55,output_type="ndarray")
            a,b=pairs["i"],pairs["j"]
            i,j=here.query_pairs(2.55,output_type="ndarray").T
            mask=ids[i]!=ids[j]
            i,j=i[mask],j[mask]
        force=(base-p)*.012
        if contact:
            if it%3==0:
                dll.correct(positions,p,len(p),clearance,obstacle)
            force+=obstacle*.30
        def pressure(delta,reach):
            d=np.maximum(1.e-6,np.linalg.norm(delta,axis=1))
            return delta*(np.maximum(reach+.27-d,0)*(.23 if contact else .13)/d)[:,None]
        add(force,a,pressure(p[a]-cloud[b],r[a]+fixed_r[b]))
        impulse=pressure(p[i]-p[j],r[i]+r[j])
        add(force,i,impulse)
        add(force,j,-impulse)
        force[mid]+=.21*(p[mid+1]+p[mid-1]-2*p[mid])
        p+=free[:,None]*np.clip(force,-.14,.14)
        # One linearised, global arc-length constraint per cable. Smooth
        # the gradient to distribute correction around each bend.
        d=p[edges+1]-p[edges]
        l=np.linalg.norm(d,axis=1)
        goal=np.linalg.norm(base[edges+1]-base[edges],axis=1)
        err=np.bincount(ids[edges],l)-goal_lengths if contact else np.bincount(ids[edges],l-goal)
        grad=np.zeros_like(p)
        unit=d/np.maximum(l[:,None],1e-8)
        grad[edges+1]+=unit
        grad[edges]-=unit
        direction=gaussian_filter1d(grad*free[:,None],2,axis=0)*free[:,None]
        denom=np.bincount(ids,np.sum(grad*direction,axis=1))
        p-=np.clip(err/np.maximum(denom,1e-8),-.7,.7)[ids,None]*direction
    return dict(zip(active,np.split(p-base,np.cumsum(sizes)[:-1])))

def bake(steps,wires,bindings,rig=None):
    """Store only the curves that change. Subdivide on arc-length error and
    displacement so both playback directions follow one verified path.
    """
    blob=bytearray()
    initial={w["name"]:jacket(w) for w in wires}
    radii={w["name"]:w["r"] for w in wires}
    paths=initial.copy()
    shifts={n:np.zeros(3) for n in initial}
    offsets={n:np.zeros(3) for n in initial}
    adjustments={n:np.zeros_like(p) for n,p in initial.items()}
    if rig:
        dll,groups,parts=rig
        lookup={n:g for g,names in groups.items() for n in names}
        owners=[lookup[p[0]] for p in parts]
        pose=np.zeros((len(owners),3))
        lo=np.array([p[5] for p in parts])
        hi=lo+65535*np.array([p[6] for p in parts])
    for step in steps:
        curves=step["curves"]={}
        moves=step["move"]
        changes={}
        for n,(a,b) in bindings.items():
            first=moves.get(a,[0]*3)
            shifts[n]+=first
            delta=np.subtract(moves.get(b,[0]*3),first)
            if delta.any():
                changes[n]=delta
        if rig:
            travel=np.array([moves.get(n,(0.,0.,0.)) for n in owners],float)
            pose+=travel
        if rig and (any(k.endswith((".feed",".plug")) for k in changes) or "B10" in moves and len(moves)==1):
            # A board or plug can displace a neighbouring lead even when
            # neither end of that lead moves. Include all jackets around the
            # swept solids. Batch the envelope query in centreline samples.
            moving=np.any(travel,axis=1)
            l=lo[moving]+pose[moving]-np.maximum(0,travel[moving])
            h=hi[moving]+pose[moving]-np.minimum(0,travel[moving])
            for n,line in paths.items():
                if n in changes or not n.endswith((".feed",".plug")):continue
                points=line+shifts[n]
                pad=radii[n]+1.25
                mask=np.all((points.max(axis=0)>l-pad)&(points.min(axis=0)<h+pad),axis=1)
                if mask.any() and np.any(np.all((points[:,None,:]>l[mask]-pad)&
                                                (points[:,None,:]<h[mask]+pad),axis=-1)):
                    changes[n]=np.zeros(3)
            if not changes:continue
            # Small increments keep the solver on the same side of walls
            # as it was in the previous accepted pose.
            size=np.linalg.norm(travel,axis=1).max()
            count=max(2,int(np.ceil(size/.48)))
            for key in changes:
                curves[key]=[[0,len(blob)//4]]
                blob.extend(paths[key].astype("<f4").tobytes())
            for tick in range(1,count+1):
                u=tick/count
                trans={key:shifts[key]-(1-u)*np.asarray(moves.get(a,[0]*3))
                       for key,(a,b) in bindings.items()}
                predicted=paths.copy()
                for name,delta in changes.items():
                    line=paths[name]
                    s=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(line,axis=0),axis=1))]
                    # Carry a short straight tail with each housing. Decay
                    # toward the fixed leg to avoid pulling the entire loom.
                    span=min(27.,s[-1]*.7)
                    def influence(distance):
                        z=np.clip((distance-2.6)/span,0,1)
                        return 1-z*z*(3-2*z)
                    start=np.asarray(moves.get(bindings[name][0],[0]*3))
                    stop=start+delta
                    predicted[name]=line+((influence(s)-1)[:,None]*start+
                                           influence(s[-1]-s)[:,None]*stop)/count
                corr=separate(predicted,trans,changes,radii,(dll,pose-(1-u)*travel,
                              np.array([length(initial[k]) for k in changes])))
                for name,d in changes.items():
                    p=paths[name]
                    ref=initial[name]
                    q=predicted[name]+corr[name]
                    def frame(f):
                        # Scale the current bow about its current chord.
                        # Never feed the pressure correction through a
                        # second fit of the original resting shape.
                        line=(1-f)*p+f*q
                        chord=np.linspace(line[0],line[-1],len(line))
                        bow=line-chord
                        def error(a):return length(chord+a*bow)-length(ref)
                        if error(0)>=0:raise ValueError((name,"insufficient slack"))
                        return chord+brentq(error,0.,16.)*bow
                    def append(left,x,right,y):
                        if length(ref)-length((x+y)/2)>.00195:
                            mid=(left+right)/2
                            if right-left<1e-5:raise ValueError((name,"motion refinement"))
                            z=frame(mid)
                            append(left,x,mid,z)
                            append(mid,z,right,y)
                        else:
                            curves[name].append([(tick-1+right)/count,len(blob)//4])
                            blob.extend(y.astype("<f4").tobytes())
                    end=frame(1)
                    append(0,p,1,end)
                    paths[name]=end
            for name,d in changes.items():offsets[name]+=d
            continue
        predicted=paths.copy()
        for n,d in changes.items():
            predicted[n]=fit(initial[n],offsets[n]+d)
        corr=separate(predicted,shifts,changes,radii)
        for name,delta in changes.items():
            p=initial[name]
            base=offsets[name]
            target=length(p)
            def frame(t):
                try:
                    bend=adjustments[name]*(1-t)+corr[name]*t
                    return fit(p,base+t*delta,bend).astype("<f4")
                except ValueError as e:
                    raise ValueError((name,step["label"],str(e))) from e
            def save(t,q):
                curves[name].append([t,len(blob)//4])
                blob.extend(q.astype("<f4").tobytes())
            def refine(t0,lo,t1,hi):
                if (np.linalg.norm(hi-lo,axis=1).max()>1.5 or
                        target-length((lo+hi)/2)>.002):
                    mid=(t0+t1)/2
                    if t1-t0<.00001:
                        raise ValueError("Unresolved motion "+name)
                    f=frame(mid)
                    refine(t0,lo,mid,f)
                    refine(mid,f,t1,hi)
                else:
                    save(t1,hi)
            curves[name]=[]
            save(0,paths[name])
            end=frame(1)
            refine(0,paths[name],1,end)
            paths[name]=end
            adjustments[name]=corr[name]
            offsets[name]+=delta
    return blob
