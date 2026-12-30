"""Refine tight routes against the assembly triangles and all adjacent wires.
Use an accepted harness as a seed. Recheck the candidate with wire_fit.py.
"""
import json
from pathlib import Path
import numpy as np
from scipy.optimize import minimize
from scipy.spatial import cKDTree
from surface_check import index_mesh, collisions, reference
from terminals import design
from harness_check import distances, measure, table


def refine(d, index, iterations=3):
    pins, parts, _, _ = design()
    d.update(terminals=pins, parts=parts)
    paths, widths, ids, anchors, movable = [], [], [], [], []
    for k,w in enumerate(d['wires']):
        q=np.array(w['points'])
        frozen=w['name']=='RF'
        if not frozen:
            for prefix,i,j in [('start',0,1),('end',-1,-2)]:
                p=pins[w[prefix]]
                q[i]=p['point']
                delta=q[i]+np.array(p['axis'])*p['exit']-q[j]
                dist=np.linalg.norm(q[1:-1]-q[j],axis=1)
                q[1:-1]+=np.exp(-(dist[:,None]/2.8)**2)*delta
        paths.append(q)
        widths.extend([w['width']]*len(q))
        ids.extend([k]*len(q))
        anchors.extend([True]*len(q) if frozen else [True,True]+[False]*(len(q)-4)+[True,True])
        movable.extend([False]*len(q) if frozen else [False]+[True]*(len(q)-2)+[False])
    start=np.vstack(paths)
    widths=np.array(widths)
    ids=np.array(ids)
    anchors=np.array(anchors)
    movable=np.array(movable)
    e=np.flatnonzero(ids[:-1]==ids[1:])
    j=np.flatnonzero(movable[:-2]&movable[2:]&(ids[:-2]==ids[2:]))+1
    # Four samples per chord, with separate checks on all exposed tails.
    n=np.maximum(4,np.ceil(np.linalg.norm(start[e+1]-start[e],axis=1)/.24).astype(int))
    a=np.repeat(e,n)
    b=a+1
    t=((np.arange(n.sum())-np.repeat(n.cumsum()-n,n))/np.repeat(n,n))[:,None]
    free=np.flatnonzero(movable[a]&movable[b])
    def samples(x): return (1-t)*x[a]+t*x[b]
    def norm(x): return np.sqrt(np.einsum('ij,ij->i',x,x)+1e-15)
    span=norm(start[e]-start[e+1])
    pos=start.copy()
    # Preselect closest point constraints. Rebuild between solves, then use
    # a finer independent 0.025 mm audit. Fixed boards use their block model.
    loc,_,_=index
    hit=[0.,0.,0.]
    cid,sid,ds=reference(0),reference(0),reference(.0)
    for _ in range(iterations):
        q=samples(pos)
        u,v=cKDTree(q).query_pairs(3.3,output_type='ndarray').T
        ok=(ids[a[u]]!=ids[a[v]]) & (norm(q[u]-q[v])<widths[a[u]]+widths[a[v]]+.98)
        u,v=u[ok],v[ok]
        ii=[]; near=[]
        for i in free:
            loc.FindClosestPoint(q[i],hit,cid,sid,ds)
            if float(ds)<(widths[a[i]]+.90)**2:
                ii.append(i);near.append(hit.copy())
        for block in parts:
            diff=q[free]-block['at']
            closest=q[free]-diff+diff.clip(-np.array(block['size'])/2,np.array(block['size'])/2)
            ok=norm(q[free]-closest)<widths[a[free]]+.90
            ii.extend(free[ok]);near.extend(closest[ok])
        ii=np.array(ii)
        near=np.array(near)
        def objective(x):
            x=x.reshape(-1,3)
            g=.05*(x-start)
            score=np.sum(g*(x-start))
            bend=x[j-1]+x[j+1]-2*x[j]
            chord=x[j+1]-x[j-1]
            length=norm(bend)
            r=widths[j]*12
            excess=np.maximum(0,length-norm(chord)**2/(4*r))
            score+=1000*(excess@excess)+np.sum(bend*bend)
            f=bend*(1+1000*excess/length)[:,None]
            c=chord*(500*excess/r)[:,None]
            g[j-1]+=f+c
            g[j+1]+=f-c
            g[j]-=2*f
            delta=x[e+1]-x[e]
            z=norm(delta)
            strain=z-span
            score+=3*strain@strain
            f=delta*(3*strain/z)[:,None]
            g[e+1]+=f
            g[e]-=f
            p=samples(x)
            dp=np.zeros_like(p)
            for i,vector,target,pair in [(u,p[u]-p[v],widths[a[u]]+widths[a[v]]+.57,True),
                                         (ii,p[ii]-near,widths[a[ii]]+.56,False)]:
                z=norm(vector)
                gap=np.minimum(z-target,0)
                f=vector*(90*gap/z)[:,None]
                score+=90*gap@gap
                np.add.at(dp,i,f)
                if pair: np.add.at(dp,v,-f)
            np.add.at(g,a,(1-t)*dp)
            np.add.at(g,b,t*dp)
            g[anchors]=0
            return score,(2*g).ravel()
        opt=minimize(objective,pos.ravel(),jac=True,method='L-BFGS-B',options={'maxiter':340})
        pos=opt.x.reshape(-1,3)
        print('refine',opt.nit,opt.fun,flush=True)
        for k,w in enumerate(d['wires']):
            if k: w['points']=pos[ids==k].round(4).tolist()
        print(distances(d['wires']),min(measure(w)[3] for w in d['wires'] if w['awg']==20),flush=True)
    return d


if __name__=='__main__':
    import sys
    index=index_mesh()
    d=refine(json.loads(Path(sys.argv[1]).read_bytes()),index)
    Path('.cache/polished.json').write_bytes((json.dumps(d,separators=(',',':'))+'\n').encode())
    rows=collisions(d,index)
    table(Path('.cache/polished.csv'),'wire start end solid gap x y z'.split(),rows)
    print(sorted(rows,key=lambda r:r[4])[:5])
