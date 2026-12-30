"""Round grid corners on all flexible leads together, preserving the ends.

The objective includes discrete bending, axial strain, wire separation and
interpolated CAD clearance. This relaxes a neutral pose, not flex life.
"""
import json
from pathlib import Path
import numpy as np
from scipy.optimize import minimize
from scipy.spatial import cKDTree
from wire_grid import ORIGIN, STEP, field, sample
from terminals import BASE, design

def dress(d,iterations=950):
    pins,parts,links,joins=design()
    d['parts']=parts
    d['terminals']=pins
    ws=d['wires']
    rack=field(parts)
    paths=[]
    gaps=[]
    fixed=[]
    for w in ws:
        if w['name']=='RF':
            x=sample(w['points'],.52)
            fixed.extend([True]*len(x))
            gaps.extend([0.]*len(x))
        else:
            p=np.array(w['points'])
            for k,i,j in [('start',0,1),('end',-1,-2)]:
                term=pins[w[k]]
                p[i]=term['point']
                p[j]=p[i]+np.array(term['axis'])*term['exit']
            x=sample(p[1:-1],.64)
            fixed.extend([True]+[False]*(len(x)-2)+[True])
            gaps.extend([w['width']+1.19]*len(x))
        paths.append(x)
    fixed=np.array(fixed)
    gaps=np.asarray(gaps)
    width=np.repeat([w['width'] for w in ws],list(map(len,paths)))
    origin=np.vstack(paths)
    count=len(origin)
    ids=np.repeat(np.arange(len(ws)),list(map(len,paths)))
    # Include straight, stripped stubs as obstacles in the separation solve.
    extra=[]; tags=[]; radii=[]
    for k,w in enumerate(ws[1:],1):
        for i in [0,-1]:
            x=sample([pins[w['start' if i==0 else 'end']]['point'],paths[k][i]],.5)
            extra.extend(x); tags.extend([k]*len(x)); radii.extend([w['width']]*len(x))
    labels=np.r_[ids,tags]
    radii=np.r_[width,radii]
    edges=np.flatnonzero(np.diff(ids)==0)
    joints=np.flatnonzero(ids[:-2]==ids[2:])+1
    def norm(x): return np.sqrt(np.einsum('ij,ij->i',x,x)+1e-14)
    natural=norm(origin[edges+1]-origin[edges])
    weight=1.5+4*width[joints,None]+15*(width[joints,None]>.8)
    def cost(x):
        p=x.reshape(-1,3)
        grad=.001*(p-origin)
        score=np.sum(grad*(p-origin))
        # Bending energy and discretization strain
        bend=p[joints-1]+p[joints+1]-2*p[joints]
        f=bend*weight
        score+=np.sum(f*bend)
        z=norm(bend)
        rad=width[joints]*20
        chord=norm(p[joints-1]-p[joints+1])*.5
        over=np.maximum(0,z-.85*chord**2/rad)
        score+=3600*over@over
        f+=bend*(3600*over/z)[:,None]
        ft=(3600*over*.85/(2*rad))[:,None]*(p[joints+1]-p[joints-1])
        grad[joints-1]+=f+ft
        grad[joints]-=2*f
        grad[joints+1]+=f-ft
        span=p[edges]-p[edges+1]
        length=norm(span)
        stretch=length-natural
        score+=.55*stretch@stretch
        f=span*(.55*stretch/length)[:,None]
        grad[edges]+=f
        grad[edges+1]-=f
        # Collision penalties. RF has a manufacturer-defined path and stays fixed.
        pts=np.vstack((p,extra))
        i,j=cKDTree(pts).query_pairs(3.05,output_type='ndarray').T
        other=labels[i]!=labels[j]
        i,j=i[other],j[other]
        delta=pts[i]-pts[j]
        z=norm(delta)
        gap=np.minimum(z-radii[i]-radii[j]-.77,0)
        score+=120*gap@gap
        f=(120*gap/z)[:,None]*delta
        for hl,s in [(i,1),(j,-1)]:
            take=hl<count
            np.add.at(grad,hl[take],s*f[take])
        # Trilinear field gradient. Ignore EMC and contact compliance here.
        t=(p-ORIGIN)/STEP
        a=np.floor(t).astype(int)
        frac=t-a
        m=np.zeros(len(p))
        deriv=np.zeros_like(p)
        for u in [(i,j,k) for i in range(2) for j in range(2) for k in range(2)]:
            sign=np.array(u)*2-1
            b=1-np.abs(frac-u)
            v=rack[tuple((a+u).T)]
            m+=v*b.prod(axis=1)
            deriv+=v[:,None]*sign*b[:,[1,2,0]]*b[:,[2,0,1]]/STEP
        deficit=np.minimum(0,m-gaps)
        score+=24*deficit@deficit
        grad+=24*deficit[:,None]*deriv
        grad[fixed]=0
        return score,(2*grad).ravel()
    r=minimize(cost,origin.ravel(),method='L-BFGS-B',jac=True,options={'maxiter':iterations,'maxcor':8})
    print('dressing',r.nit,r.fun,r.message,flush=True)
    pp=r.x.reshape(-1,3)
    for k,w in enumerate(ws):
        if k:
            w['points']=np.vstack((pins[w['start']]['point'],pp[ids==k],pins[w['end']]['point'])).round(4).tolist()
    return d


if __name__=='__main__':
    from fit_ends import finish
    # Regeneration is an alternative layout, held apart until rechecked.
    proposal=BASE/'.cache/raw-harness.json'
    d=json.loads(proposal.read_bytes())
    for steps in (420,540,650,950):
        d=dress(d,steps)
    (BASE/'.cache/proposal.json').write_text(json.dumps(finish(d),separators=(',',':'))+'\n')
