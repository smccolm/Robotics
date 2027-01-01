"""Fit the loom on its solid jig. The service sweep independently checks capsules."""
import numpy as np
from scipy.optimize import minimize
from scipy.spatial import cKDTree
from .flex import jacket,length
from .check_service import kernel,limit,solids
from .servo_tap import SITES

def polish(wires,parts):
    fit_bundle(wires,parts)
    fit_bundle(wires,parts,True)
    fit_bundle(wires,parts,True,True)

def fit_bundle(wires,parts,accessory=False,pair=False):
    active=[w for w in wires if w['group'].startswith("NT") or w['group'] in ('RF','PING','ENCF','ENCR','FL','FR','RL','RR') or w['group'].endswith('-M') or w['group'].endswith("-H")]
    if accessory:
        active=[w for w in wires if w["group"] in ("BLE","PAN","JAW_L","JAW_R","RF")]
    if pair:
        active=[w for w in wires if w['group']=='BAT']
    # Keep the detachable coax at its original manufactured length. The
    # previous path touched the servo heatsink and the blower support.
    def sample(p,step):
        s=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
        d=np.linspace(0,s[-1],int(np.ceil(s[-1]/step))+1)
        return np.array([np.interp(d,s,v) for v in p.T]).T
    # The left jaw exits on a curved fillet. A chord to the old trim point
    # misses the mating plane by 22 um at the rim. Fit the actual end ring.
    exits={n.split("_")[-1]:v for n,v,_ in solids([
        part for part in parts if part[0].startswith("Base/MG90D_pigtail_") and "_PWM" in part[0]
    ])} if accessory and not pair else {}
    lines=[]
    for w in active:
        p=jacket(w)
        if pair:
            # Dress the two power leads in front of the ENCR loop. A seated
            # collision check cannot tell if one branch is threaded through it.
            p[:,0]+=7.8*np.sin(np.linspace(0,np.pi,len(p)))**4
        if w['group']=='RF' and not accessory:
            from scipy.interpolate import CubicSpline
            c=np.array([p[0],[-44,3,61.6],[-62,-10,64.2],[-82,3.5,64.3],[-96,10.5,64],
                        [-105,11.4,62],[-119,16.4,55],[-125,12,51],[-123,1,50],p[-1]])
            t=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(c,axis=0),axis=1))]
            p=CubicSpline(t,c,bc_type=((1,[-1,0,0]),(1,[0,0,1])))(np.linspace(0,t[-1],260))
        line=sample(p,.43 if w["r"]<.3 else .64 if w["r"]<.8 else 1.12)
        if w["group"] in SITES:
            # Keep the jacket normal to the matching face at the servo exit.
            tangent=np.array([1.,0,0])
            if w["net"].startswith("PWM"):
                offsets=exits[w["net"]]-p[-1]
                ring=offsets[abs(np.linalg.norm(offsets,axis=1)-w["r"])<.0001]
                if len(ring)<12:raise ValueError("Missing PWM exit ring "+w["net"])
                tangent=np.linalg.svd(ring,full_matrices=False)[2][-1]
                if tangent[0]<0:tangent=-tangent
            line[-2]=line[-1]+tangent*length(line)/(len(line)-1)
        lines.append(line)
    sizes=np.array(list(map(len,lines)))
    ids=np.repeat(np.arange(len(lines)),sizes)
    base=np.ascontiguousarray(np.vstack(lines))
    mid=np.flatnonzero((ids[:-2]==ids[2:]))+1
    # A fixed exit tangent still constrains the curvature of its neighbour.
    free=np.setdiff1d(mid,[end-2 for w,end in zip(active,np.cumsum(sizes)) if w["group"] in SITES])
    seg=np.flatnonzero(ids[:-1]==ids[1:])
    radii=np.array([w["r"] for w in active])[ids]
    ends=np.minimum(np.arange(len(base))-np.repeat(np.cumsum(sizes)-sizes,sizes),
                    np.repeat(np.cumsum(sizes),sizes)-1-np.arange(len(base)))
    step=np.array([length(p)/(len(p)-1) for p in lines])[ids]
    turn=step**2/np.array([limit(w)*(1.55 if pair else 1.28) for w in active])[ids]
    target=np.array([length(jacket(w)) for w in active])
    coax=-1 if pair else next(i for i,w in enumerate(active) if w['group']=='RF')
    # Prune the collision set to the layout region. The independent full
    # sweep does not prune by the starting route.
    masks=[]
    windows=[(x.min(0)-6,x.max(0)+6) for x in lines]
    for p in parts:
        a=np.array(p[5]);b=a+65535*np.array(p[6])
        if p[0].startswith("Probe/"):continue
        if any(np.all((hi>a)&(lo<b)) for lo,hi in windows):masks.append(p)
    dll,_=kernel(masks)
    static=np.zeros((len(masks),3))
    guard=np.ascontiguousarray((radii+.16)*np.minimum(1.,ends*step/1.45))
    fixed=np.vstack([jacket(w) for w in wires if w not in active])
    thickness=np.concatenate([np.full(len(jacket(w)),w['r']) for w in wires if w not in active])
    others=cKDTree(fixed)
    delta=np.empty_like(base)
    p=base.copy()
    def norm(a):return np.maximum(1e-8,np.sqrt((a*a).sum(axis=1)))
    # Analytic gradients for tangent regularity, clearance and equal knot pitch.
    # For two successive equal chords the second difference is pitch²/radius.
    weight=.005 if pair else .002 if accessory else .019
    kb=550 if pair else 270 if accessory else 48
    def objective(vec):
        p[free]=vec.reshape(-1,3)
        g=(p-base)*weight
        cost=np.sum(g*(p-base))
        v=p[seg+1]-p[seg]
        dist=norm(v)
        diff=dist-step[seg]
        total=0 if pair else dist[ids[seg]==coax].sum()-target[coax]
        cost+=12*diff@diff+50*total**2
        f=(12*diff+50*total*(ids[seg]==coax))[:,None]*v/dist[:,None]
        g[seg+1]+=f
        g[seg]-=f
        v=p[mid+1]-2*p[mid]+p[mid-1]
        d=norm(v)
        bend=np.maximum(0,d-turn[mid])
        cost+=1.6*d@d+kb*bend@bend
        f=(1.6+kb*bend/d)[:,None]*v
        g[mid-1]+=f
        g[mid+1]+=f
        g[mid]-=2*f
        dll.correct(static,p,len(p),guard,delta)
        cost+=15*np.sum(delta*delta)
        g-=15*delta
        tree=cKDTree(p)
        i,j=tree.query_pairs(2.1,output_type="ndarray").T
        pick=(ids[i]!=ids[j]) | ((j-i)*step[i]>4.1*radii[i])
        i,j=i[pick],j[pick]
        v=p[i]-p[j]
        d=norm(v)
        err=np.maximum(0,radii[i]+radii[j]+.13-d)
        cost+=16*err@err
        f=(16*err/d)[:,None]*v
        np.add.at(g,i,-f)
        np.add.at(g,j,f)
        d,j=others.query(p)
        err=np.maximum(0,radii+thickness[j]+.13-d)
        cost+=16*err@err
        g-=16*(err/np.maximum(d,1e-8))[:,None]*(p-fixed[j])
        return .5*cost,g[free].ravel()
    opt=minimize(objective,base[free].ravel(),jac=True,method="L-BFGS-B",options={"maxiter":560 if accessory else 220,"maxcor":6})
    p[free]=opt.x.reshape(-1,3)
    from .check_service import radius
    for w,path in zip(active,np.split(p,np.cumsum(sizes)[:-1])):
        w["bend"]=round(radius(path),4)
        if w["group"]=="RF":
            w['jacket']=path.round(6).tolist()
            w['points']=[w["points"][0],*w["jacket"],w["points"][-1]]
            w["mm"]=round(length(path)+sum(w["end_trims"]),3)
        elif pair:
            w['insulation']=path.round(6).tolist()
            w['points']=[w['points'][0],*w['insulation']]
            w['mm']=round(length(path)+sum(w['cutbacks']),3)
        elif accessory:
            w['insulation']=path.round(6).tolist()
            w['points']=([w['points'][0]] if w['cutbacks'][0] else [])+w['insulation']+([w['points'][-1]] if w['cutbacks'][1] else [])
            if 'outer' in w:w['outer']=w['points'][:-1]
            w['mm']=round(length(path)+sum(w['cutbacks']),3)
        elif w["group"]=="PING":
            w['insulation']=path.round(5).tolist()
            w['points']=[*w['insulation'],w["points"][-1]]
            w['mm']=round(length(path)+sum(w['cutbacks']),3)
        else:
            w["points"]=path.round(5).tolist()
            w["mm"]=round(length(path),3)
