"""Inextensible centreline approximation, in chassis mm. Quasi-static contact relaxation."""
import numpy as np
from scipy.optimize import brentq

def jacket(w):
    return np.array(w.get("insulation") or w.get("jacket") or w.get("outer") or w["points"],float)

def length(p):
    return np.linalg.norm(np.diff(p,axis=0),axis=1).sum()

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
        # The inside jaw return passes the case shoulder during AA01 lift.
        # Add 0.19 mm to the routing target to keep the sampled gap above
        # 0.25 mm after the length projection. The test limits stay unchanged.
        clearance=r+.24+np.repeat([.19 if n=="W050" else 0 for n in active],sizes)
        obstacle=np.zeros_like(p)
    # Regularise curvature on the lower looms. Penalise changes in
    # tangent above 1/R, then project back to the exact cut length.
    smooth=contact and all(not n.startswith(("W04","W050")) for n in active)
    power_pull=smooth and set(active)=={"BAT1","BAT2"}
    side_pull=power_pull or smooth and all(n[:2] in ("FL","FR","RL","RR") and "-H" not in n for n in active)
    if smooth:
        free=np.concatenate([np.r_[0.,np.ones(s-2),0.] for s in sizes])
        pitch=goal_lengths[ids]/(np.array(sizes)[ids]-1)
        if side_pull:
            # Do not push the jacket out of its own crimp. Taper the
            # forming force over the same 1.45 mm used for the seated loom.
            # Wire-to-wire and the independent sweep checks stay unchanged.
            reach=np.concatenate([np.minimum(np.arange(n),np.arange(n)[::-1]) for n in sizes])
            clearance*=np.minimum(1,reach*pitch/1.45)
        # Leave curvature reserve as the tool walks the plug sideways.
        # Acceptance is evaluated on the resulting path in check_service.
        target=(9.8 if power_pull else 11.2 if side_pull else 8.4)*r[mid]
        relaxation=.108 if side_pull else .119
    for it in range(45 if side_pull else 34 if smooth else 22 if contact else 62):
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
        curvature=p[mid+1]+p[mid-1]-2*p[mid]
        if smooth:
            force[mid]+=.035*curvature
            force*=.44
            # Correct the turn relative to the measured local chord lengths.
            # Do not rely on equal sampling during plug extraction.
            for _ in range(22 if side_pull else 7):
                l=p[mid]-p[mid-1]
                h=p[mid+1]-p[mid]
                u=np.maximum(1.e-6,np.sqrt(np.sum(l*l,axis=1)))
                v=np.maximum(1.e-6,np.sqrt(np.sum(h*h,axis=1)))
                turn=h/v[:,None]-l/u[:,None]
                angle=np.maximum(1.e-6,np.sqrt(np.sum(turn*turn,axis=1)))
                bend=turn*(relaxation*np.minimum(u,v)*np.maximum(0,1-(u+v)/2/target/angle))[:,None]
                p[mid]+=2*bend
                p[mid-1]-=bend*free[mid-1,None]
                p[mid+1]-=bend*free[mid+1,None]
        else:force[mid]+=.21*curvature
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
        if side_pull and it%4==0:
            # The inner side of the PH bend shortens as the contact moves
            # into the aisle. Transport the knots along the jacket. Leaving
            # them bunched up at the crimp can fold a segment back on itself.
            for line in np.split(p,np.cumsum(sizes)[:-1]):
                arc=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(line,axis=0),axis=1))]
                samples=np.linspace(0,arc[-1],len(line))
                line[:]=np.column_stack([np.interp(samples,arc,x) for x in line.T])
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
        if set(moves)&{"Z02","permit bolts","Q01"} and "deck" not in moves:
            for n in paths:
                if n in ("W045","W046","W047","W048","W049","W050"):
                    changes.setdefault(n,np.zeros(3))
        if rig and changes:
            # Continue from the last accepted curve, relaxing against nearby
            # moving and fixed solids. Other wires are handled as obstacles.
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
                # A supported jaw loom is dressed clear before the permit
                # board is pulled. Lift the free span above the IC and
                # guide the right bundle outside the fastener corridor.
                if moves.keys()=={"ENCR"}:
                    # Guide all four wires back toward their as-formed loop
                    # while withdrawing the rear XH, before raising the deck.
                    for name in changes:
                        ref=initial[name]
                        d=predicted[name][-1]-ref[-1]
                        along=np.linspace(0,1,len(ref))[:,None]
                        guide=ref+along**2*(3-2*along)*d
                        predicted[name]=.4*predicted[name]+.6*guide
                if set(moves)&{"Z02","permit bolts","Q01"} and "deck" not in moves:
                    for name in changes:
                        line=predicted[name]
                        x,y,z=(line+trans[name]).T
                        if name in ("W045","W046","W047"):
                            lift=np.clip(1-((x-87)/16)**2,0,1)**2
                            line[:,2]+=lift*(1 if "Q01" in moves else 4)/count
                        elif name in ("W048","W049","W050"):
                            push=np.clip(1-((x-90)/17)**2,0,1)**2
                            line[:,1]-=push*(2 if "Q01" in moves else 5)/count
                            side=np.clip(1-((x-113)/16)**2,0,1)**2
                            line[:,1]-=side*2.15/count
                            # Support the descending loop outside the MG90D
                            # shoulder as the free end is parked. Fade to zero
                            # before the capacitor and the fixed cable exit.
                            shoulder=np.clip(1-((x-124)/11)**2,0,1)**2
                            line[:,1]-=shoulder*np.clip((z-49)/7,0,1)*1.15/count
                            # Carry the bottom of the loop forward of the
                            # seal instead of dragging it across the marking.
                            loop=np.clip(1-((z-51)/3.6)**2,0,1)**2
                            line[:,0]+=loop*np.clip((x-126)/5,0,1)*.53/count
                corr=separate(predicted,trans,changes,radii,(dll,pose-(1-u)*travel,
                              np.array([length(initial[k]) for k in changes])))
                for name,d in changes.items():
                    p=paths[name]
                    ref=initial[name]
                    q=predicted[name]+corr[name]
                    # The jaw plugs and sealed exits have fixed strain relief.
                    # Preserve the first two chords in their original local frames.
                    jaw=name in ("W045","W046","W047","W048","W049","W050")
                    if jaw:
                        q[:3]=p[:3]
                        q[-3:]=p[-3:]+d/count
                    def frame(f):
                        # Scale the current bow about its current chord.
                        # Never feed the pressure correction through a
                        # second fit of the original resting shape.
                        line=(1-f)*p+f*q
                        chord=np.linspace(line[0],line[-1],len(line))
                        if jaw:
                            chord[:3]=line[:3]
                            chord[-3:]=line[-3:]
                            chord[2:-2]=np.linspace(line[2],line[-3],len(line)-4)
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
            continue
        if changes:
            raise ValueError("A collision rig is required for service motion")
    return blob
