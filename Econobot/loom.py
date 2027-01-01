"""Lay each wire on its own centreline. Dimensions include jackets. Keep copper out of the sweep."""
import csv
from scipy.interpolate import CubicSpline
from scipy.spatial import cKDTree
from board import *
looms=[]
def lead(code,station,pin,tip,color,points,r=.395,owner='loom'):
    p=np.asarray(points,dtype=float)
    u=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
    samples=np.linspace(0,u[-1],int(u[-1]/.75)+1)
    P=CubicSpline(u,p,bc_type='natural')(samples)
    looms.append(dict(id=code,station=station,source=pin,dest=tip,color=color,
                      path=P,r=r,owner=owner))
def route():
    for i,(name,a,b) in enumerate([STATIONS[j] for j in (2,3,1,0)]):
        x=a*CONFIG['axle']
        o=dict(group='loom',node='loom',station=name)
        # Rear SH face at |Y|=20.40. Six open crimp tunnels on 1 mm pitch.
        def plug():
            v=soften(block(0,0,0,7.91,3.56,2.12,.23),.12)
            for k in range(6):
                v=v.cut(cq.Solid.makeCylinder(.428,4,(2.5-k,-2,0),(0,1,0)),
                        block(2.5-k,.1,.84,.65,1.44,.81,.06))
            return v
        R=rot('z',180 if b<0 else 0)
        put('JST SH-6 '+name,shape('plug',plug),'ivory',(x,b*18.62,29.45),R,**o)
        for d in (-1,1):
            box('Retention','white',(x+d*3.34,b*19.07,30.61),(.63,2.63,.3),.11,**o)
        record(name+'.SH','6-pin SH',(x,b*18.62,29.45),'Pololu '+name,'reconstruction')
        record(name+'.AB','Quadrature sensor pair inside vendor assembly',(x,b*26.41,24),'Pololu '+name,'vendor envelope')
        for k in range(6):
            u=x+(2.5-k)*b
            cyl('SH ferrule','steel',(u,18.93*b,29.45),.413,2.85,Y,.185,.046,**o)
            cyl('SH pin','copper',(u,18.63*b,29.45),.16,3.53,Y,**o)
        for j,col in enumerate(['green','ivory','yellow','blue','wire','red']):
            sx=x+(2.5-j)*b
            sy=17.46*b
            source=name+'.SH.'+str(j+1)
            pts=[(sx,sy,29.45),(sx,12*b,29.45)]
            if j<4:
                if j in (0,3):
                    ex,ey=rail(i,j==0);target='5329.'+('0V' if j==0 else '3V3')+'.'+str(i+1)
                else:
                    ex,ey=sig(i,2-j)
                    target='P%d / GP%d'%(PADS[i][2-j],PINS[i][2-j])
                # Keep the leads from one station together. Route the two decks on
                # opposite sides of the bridge pillars before the vertical pin exits.
                lane=(1.38*(j-1.5))
                yy=8.6 if b>0 else 4.7
                if a<0: yy+=2.4
                if b>0:yy+=10
                if a>0 and b>0:yy=31.7
                lift=38.1+(i%2)*3
                pts.extend([(sx,6*b,32.2),(a*(45+lane),4*b,35.7),
                    (a*36,yy*.74+lane,lift),(a*27,yy+lane,lift),
                    (ex*.7+a*6,ey+(yy-ey)*.54+lane,42.5),(ex,ey,45.4),(ex,ey,47.76)])
            else:
                ex,ey,ez=term(i,5-j);target='M%d%s'%(i+1,'+' if j==5 else '-')
                # Parallel power lanes. Local pair stays below the crossover pair.
                d=1 if j==5 else -1
                mx=x+(-2 if b>0 else 2)+d*.64
                if b>0:
                    pts.extend([(mx,5,33+d*.57),(a*52,-4,40+d*.67),
                       (a*47,-21,48+d*.68),(a*36,-33,52+d*.72),
                       (a*24,-37+d*.73,56),(ex,-37.3+d*.84,64)])
                else:
                    pts.extend([(sx,-7,32),(a*50,-10,38+d*.56),(a*44,-20,42+d*.72),
                       (a*32,-27,46+d*.72),(a*18,-31,51+d*.72),
                       (a*10,-35+d*.86,57),(ex,-36+d*.77,65)])
                pts.extend([(ex,-32,ez),(ex,-23.6,ez)])
            lead(name+str(j+1),name,source,target,col,pts)
    # Fixed 5 V dock. No conductor crosses the cassette withdrawal path.
    for j,col in enumerate(('red','wire')):
        y=-13.78+j*4.38
        ey=[-18.35,-13.27][j]
        z=22.5+2*j-1
        x=-38+j*1.95
        lead('B'+str(j+1),'BAT','5968.'+col,'VIN '+('+' if not j else '-'),col,
             [(0,56.95,z),(0,60,z),(-4,64,z),(-10,59,z+4),(-10,45,z+15),(-12,31,z+20),
              (-19,20,z+22),(-29,14,z+19),(x,10,z+9),(x,3,z+2),(x,y+8,23),
              (x,y+2,25),(x,y,31),(x,y,40),(x,y,49),
              (-41-j*2,ey+1.3*j,57),(-41-j*2,ey,65),(-37,ey,TOP+4.2),(-29.46,ey,TOP+4.2)],.67,'supply')
    # HY black, red, yellow, white. Straight service splices are pinned during relaxation.
    for j,(end,col) in enumerate([('S1.G','wire'),('S1.V','red'),('P6 / GP4','yellow'),('P7 / GP5','ivory')]):
        y=j*2-3
        pts=[(64.1,y,72.2),(64.1,y,67.5)]
        if j<2:
            x=S1[0]+(1-j)*2.54
            if j==1:
                pts.extend([(60,-3,64),(53,-7,69),(51,-11,84),(40.5,-12,88),(34,-12,88),
                            (30,-13,88),(x,-15,87)])
            else:
                pts.extend([(60,-6,64),(53,-10,72),(44,-13,81),(36,-17,88)])
            pts.extend([(x,-16.38,85),(x,-16.38,81.84)])
        else:
            y2=-12+(j-2)*4
            u=SX+(j+2)*2.54
            pts.extend([(57,y,58),(41,y,49),(31,y2,47),(20,y2,47),(8,y2,47),
                        (1,y2,47),(-5,y2,45),(u,6,43),(u,11.6,45),(u,11.6,47.76)])
        lead('C'+str(j), 'CAM','U082-X.HY.'+str(j+1),end,col,pts,.44)
    protection()

def protection():
    # The sleeve can be removed in Harness to inspect the complete series path.
    core=dict(group='loom',node='insert')
    wrap=dict(group='loom',node='sleeve')
    record('F1','Littelfuse 0251002.MXL',(-38,-13.78,40),'Harness','envelope')
    cyl('F1 2A sleeve','wire',(-38,-13.78,40),2.12,18,I,1.67,.14,circuit='B1',**wrap)
    cyl('F1 body','case',(-38,-13.78,40),1.35,7.11,I,0,.18,circuit='B1',**core)
    for sign in [-1,1]:
        cyl('Fuse band','red',(-38,-13.78,40+sign*7.8),2.144,.72,I,2.12,.009,circuit='B1',**wrap)
        cyl('F1 plated end','zinc',(-38,-13.78,40+sign*3.63),1.21,.15,I,0,.05,circuit='B1',**core)
        cyl('F1 lead','zinc',(-38,-13.78,40+sign*5.85),.315,4.3,circuit='B1',**core)
        cyl('F1 splice','steel',(-38,-13.78,40+sign*7.65),.61,.7,bevel=.23,circuit='B1',**core)
    for k,x,y,z in [(1,40.5,-12,88),(2,9,-12,47),(3,9,-8,47)]:
        c='C'+str(k)
        ref='D1' if k==1 else 'R'+str(k-1)
        record(ref,'1N5817' if k==1 else '4k7 series',(x,y,z),'Harness','envelope')
        opts=dict(**core,circuit=c)
        cyl(ref,'black' if k==1 else 'ceramic',(x,y,z),1.32 if k==1 else 1.16,5.2 if k==1 else 6.3,X,0,.25,**opts)
        if k==1:cyl('Cathode','zinc',(x+1.69,y,z),1.34,.85,X,1.31,.01,**opts)
        else:
            for n,t in enumerate((-1.95,-.74,.4,1.95)):
                cyl('Bands',['yellow','purple','red','gold'][n],(x+t,y,z),1.178,.48,X,1.15,.01,**opts)
        for s in [-1,1]:
            cyl('Tinned lead','zinc',(x+s*4.34,y,z),.315,3.38,X,**opts)
            cyl('Splice','zinc',(x+s*5.9,y,z),.5,.8,X,bevel=.16,**opts)
        cyl(ref+' cover','wire',(x,y,z),1.56,14,X,1.39,.07,circuit=c,**wrap)

def relax():
    # Project violations into free space between passes of a short elastic rod smoother.
    lens=[len(w['path']) for w in looms]; start=np.r_[0,np.cumsum(lens)]
    P=np.vstack([w['path'] for w in looms]);P0=P.copy()
    ids=np.repeat(np.arange(len(lens)),lens)
    widths=np.array([w['r'] for w in looms])[ids]
    idx=np.arange(len(P))
    movable=np.minimum(idx-start[ids],start[ids+1]-1-idx)
    move=np.clip((movable-2)/5,0.,1.)[:,None]
    blocks=[((x,y,49.),(5.4,5.4,15.)) for x,y in MOUNTS]
    blocks.extend([((28.25*a,0,32.3),(5,38.5,1.7)) for a in [-1,1]])
    blocks.extend([((28.25*a,36.2*b,24),(5,3.6,10)) for a in [-1,1] for b in [-1,1]])
    blocks.extend([((53*a,37*b,24),(14,15,9)) for a in [-1,1] for b in [-1,1]])
    blocks += [((0,0,64.8),(32.25,26.75,.8)),((0,-7.5,22.5),(18.4,38.5,12.5)),
               ((0,-22.9,70),(20.4,3.89,4.75)),((-28.36,-15.81,70),(3.86,5.08,4.75)),
               ((0,0,15.5),(67,54,1.5))]
    blocks+=[((a*18.8,b*30,36.7),(5.2,4.5,1.45)) for a in (-1,1) for b in (-1,1)]
    blocks+=[((63.1,b*14.5,47),(3.6,3.3,30.5)) for b in (-1,1)]
    blocks+=[((-35.75,-13.78,37.53),(4.3,3.31,4.62)),((0,44,17),(10,9,10))]
    blocks+=[((63.1,b*10.6,82),(9.1,4.4,8)) for b in (-1,1)]
    # End windows apply only to the relevant electrical mates.
    # Keep the resistor splice and axial components on their design centre lines.
    move[(ids>=26)&(movable<5)]=0
    move[(ids==24)&(P[:,2]>31)&(P[:,2]<50)]=0
    def contacts():
        pairs=cKDTree(P).query_pairs(2.,output_type='ndarray')
        ia,ib=pairs.T
        good=ids[ia]!=ids[ib]
        ia,ib=ia[good],ib[good]
        diff=P[ia]-P[ib];d=np.linalg.norm(diff,axis=1)
        return ia,ib,diff,d,d-widths[ia]-widths[ib]
    from scipy.ndimage import gaussian_filter1d
    for iteration in range(168):
        delta=np.zeros_like(P)
        ia,ib,diff,d,gap=contacts()
        push=np.maximum(.38-gap,0)[:,None]*diff/np.maximum(.001,d[:,None])
        np.add.at(delta,ia,.4*push)
        np.add.at(delta,ib,-.4*push)
        if iteration%4==0:
            near=[]
            for i,(center,h) in enumerate(blocks):
                sel=np.flatnonzero(np.all(np.abs(P-center)<(np.array(h)+5),axis=1))
                if i==15:sel=sel[~(np.isin(ids[sel]%6,[4,5])&(ids[sel]<24)&(P[sel,1]<-24))]
                if i==24:sel=sel[ids[sel]!=24]
                if i==16:sel=sel[~np.isin(ids[sel],[24,25])]
                near.append(sel)
        for (center,h),sel in zip(blocks,near):
            v=P[sel]-center
            q=np.abs(v)-h; ax=q.argmax(1)
            pen=np.maximum(0,widths[sel]+.9-q.max(1))
            delta[sel,ax]+=pen*np.sign(v[np.arange(len(v)),ax])*.71
        delta=gaussian_filter1d(delta,1.1,axis=0)
        smooth=(np.roll(P,1,0)+np.roll(P,-1,0)-2*P)
        P+=move*(np.clip(delta,-.63,.63)+.37*smooth+.002*(P0-P))
    # Refine a coarser elastic rod against obstacle, spacing, curvature and length
    # costs together. Sampling is denser in the final verification pass.
    from scipy.optimize import minimize
    control=[]
    for k,w in enumerate(looms):
        v=P[start[k]:start[k+1]]
        d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(v,axis=0),axis=1))]
        v=CubicSpline(d,v)(np.linspace(0,d[-1],int(d[-1]/1.48)+1))
        control.append(v)
    R=np.vstack(control);ns=list(map(len,control))
    label=np.repeat(np.arange(len(ns)),ns)
    m=np.r_[0,np.cumsum(ns)]
    index=np.arange(len(R))
    inner=(index-m[label]>0)&(m[label+1]-index>1)
    l=np.where(inner)[0]
    first=np.flatnonzero(label[1:]==label[:-1])
    rad=np.array([w['r'] for w in looms])[label]
    # aim along the mating axis
    for j in range(24):
        b=np.sign(R[m[j],1])
        R[m[j]+1]=R[m[j]]+[0,-b*1.48,0]
        R[m[j+1]-2]=R[m[j+1]-1]+([0,0,-1.48] if j%6<4 else [0,-1.48,0])
    active=inner.copy()
    for i,(_,a,b) in enumerate([STATIONS[j] for j in (2,3,1,0)]):
        p,d=map(np.array,guide(a,b))
        d/=np.linalg.norm(d)
        n=np.array([0,.41,.38]); n/=np.linalg.norm(n)
        for j in (i*6+4,i*6+5):
            k=m[j]+np.argmin(np.linalg.norm(R[m[j]:m[j+1]]-p,axis=1))
            R[k-2:k+3]=p+(.596 if j%2 else -.596)*n+np.arange(-2,3)[:,None]*1.52*d
            active[k-2:k+3]=False
    active[m[:-1]+1]=active[m[1:]-2]=False
    for j in range(26,30):
        R[m[j]+1]=R[m[j]]-[0,0,1.48]
        R[m[j+1]-2]=R[m[j+1]-1]+[0,0,1.48 if j<28 else -1.48]
    for j,x,y,z in [(27,40.5,-12,88),(28,9,-12,47),(29,9,-8,47)]:
        i=m[j]+np.argmin(abs(R[m[j]:m[j+1],0]-x))
        R[i-4:i+5]=np.array([x,y,z])+np.arange(4,-5,-1)[:,None]*[1.5,0,0]
        active[i-4:i+5]=False
    for j in (24,25):
        R[m[j+1]-2]=R[m[j+1]-1]-[1.48,0,0]
    for j in (*range(4,24,6),*range(5,24,6),24,25):
        end=m[j+1]-1
        R[end-1]=R[end]+([0,-1.48,0] if j<24 else [-1.48,0,0])
        R[end-2]=R[end]+([0,-2.96,0] if j<24 else [-2.96,0,0])
        active[end-2]=False
    i=m[24]+np.argmin(np.linalg.norm(R[m[24]:m[25]]-[-38,-13.78,40],axis=1))
    R[i-6:i+7]=np.array([-38,-13.78,40])+np.arange(-6,7)[:,None]*[0,0,1.5]
    active[i-6:i+7]=False
    boxindex=[]
    for j,(center,h) in enumerate(blocks):
        sel=np.flatnonzero(np.all(np.abs(R-center)<(np.array(h)+10),axis=1))
        if j==15:sel=sel[~(np.isin(label[sel]%6,[4,5])&(label[sel]<24)&(R[sel,1]<-23))]
        if j==24:sel=sel[label[sel]!=24]
        if j==16:sel=sel[~np.isin(label[sel],[24,25])]
        boxindex.append(sel)
    K=R.copy()
    def norm(x):return np.sqrt(np.einsum('ij,ij->i',x,x)+1e-12)
    def cost(y):
        K[active]=y.reshape(-1,3)
        D=K-R
        val=.022*np.sum(D*D);grad=.044*D
        v=K[first+1]-K[first]
        dist=norm(v)
        err=dist-1.52
        val+=9*np.dot(err,err)
        h=(18*err/dist)[:,None]*v
        grad[first+1]+=h;grad[first]-=h
        curv=K[l-1]+K[l+1]-2*K[l]
        d=norm(curv)
        err=np.maximum(d-np.where(rad[l]>.5,.35,.414),0.)
        val+=2*np.sum(d*d)+135*np.dot(err,err)
        h=(4+270*err/d)[:,None]*curv
        grad[l-1]+=h;grad[l+1]+=h;grad[l]-=2*h
        # Include half stations to catch diagonal jacket crossings.
        mid=(K[first]+K[first+1])*.5
        allp=np.vstack([K,mid])
        sidx=np.r_[index,first]
        ia,ib=cKDTree(allp).query_pairs(1.73,output_type='ndarray').T
        omit=(label[sidx[ia]]==label[sidx[ib]])
        ia,ib=ia[~omit],ib[~omit]
        diff=allp[ia]-allp[ib];ds=norm(diff)
        pen=np.maximum(0,rad[sidx[ia]]+rad[sidx[ib]]+.28-ds)
        val+=18*np.dot(pen,pen)
        pressure=(-36*pen/ds)[:,None]*diff
        g=np.zeros_like(allp)
        np.add.at(g,ia,pressure);np.add.at(g,ib,-pressure)
        grad+=g[:len(K)];grad[first]+=g[len(K):]/2;grad[first+1]+=g[len(K):]/2
        for (center,h),sel in zip(blocks,boxindex):
            v=K[sel]-center
            q=np.abs(v)-h; ax=q.argmax(1)
            pen=np.maximum(0,rad[sel]+.65-q.max(1))
            val+=40*np.dot(pen,pen)
            grad[sel,ax]-=80*pen*np.sign(v[np.arange(len(v)),ax])
        return val,grad[active].ravel()
    res=minimize(cost,K[active].ravel(),jac=True,method='L-BFGS-B',options={'maxiter':260,'ftol':1e-10})
    K[active]=res.x.reshape(-1,3)
    for j in range(len(looms)):
        v=K[m[j]:m[j+1]]
        P[start[j]:start[j+1]]=CubicSpline(np.arange(len(v)),v,bc_type='natural')(
            np.linspace(0,len(v)-1,lens[j]))
    # Axial components replace their straight spans in tubing().
    ia,ib,_,_,gap=contacts()
    clashes={}
    for j in np.argsort(gap):
        if gap[j]>.1:break
        key=looms[ids[ia[j]]]['id']+'/'+looms[ids[ib[j]]]['id']
        clashes.setdefault(key,round(float(gap[j]),3))
    for i,w in enumerate(looms):
        v=P[start[i]:start[i+1]]
        w['path']=v.round(4).tolist()
        seg=np.diff(v,axis=0)
        mag=np.linalg.norm(seg,axis=1)
        r=mag[:-1]*mag[1:]*np.linalg.norm(v[2:]-v[:-2],axis=1)/(2*np.linalg.norm(np.cross(seg[:-1],seg[1:]),axis=1)+1.e-10)
        w.update(mm=round(float(mag.sum()),1),bend=round(float(min(r)),2))
    return dict(pairs=clashes,minGap=round(float(min(gap)),3))

def tubing():
    def tube(points,radius):
        points=np.asarray(points)
        t=np.gradient(points,axis=0); t/=np.linalg.norm(t,axis=1)[:,None]
        circles=[]
        normal=np.eye(3)[np.argmin(abs(t[0]))]
        for p,axis in zip(points,t):
            normal-=normal.dot(axis)*axis
            normal/=np.linalg.norm(normal)
            wdir=np.cross(axis,normal)
            q=np.arange(24)*math.tau/24
            circles.append(p+radius*(np.outer(np.cos(q),normal)+np.outer(np.sin(q),wdir)))
        v=np.array(circles);n=np.roll(v,-1,axis=1)
        return np.vstack([np.stack([v[:-1],n[:-1],n[1:]],axis=2),
                                 np.stack([v[:-1],n[1:],v[1:]],axis=2)])
    for w in looms:
        path=np.array(w['path'])
        if w['dest'].startswith(('M','VIN')):
            # Wire insulation ends before the cage. Only stripped copper enters it.
            lengths=np.r_[0,np.cumsum(np.linalg.norm(np.diff(path,axis=0),axis=1))]
            strip=3.6
            k=np.searchsorted(lengths,lengths[-1]-strip)
            at=np.array([np.interp(lengths[-1]-strip,lengths,path[:,i]) for i in range(3)])
            bare=np.vstack([at,path[k:]])
            path=np.vstack([path[:k],at])
            pack('bare'+w['id'],tube(bare,.247 if w['station']=='BAT' else .16))
            put('Stripped conductor','bare'+w['id'],'copper',group='loom',node='loom',circuit=w['id'])
        if w['id']=='B1':
            path1=np.vstack([path[path[:,2]<32],[-38,-13.78,32]])
            path2=np.vstack([[-38,-13.78,48],path[path[:,2]>48]])
            triangles=np.vstack([tube(path1,w['r']),tube(path2,w['r'])])
        elif w['id'] in ('C1','C2','C3'):
            x,y,z={'C1':(40.5,-12,88),'C2':(9,-12,47),'C3':(9,-8,47)}[w['id']]
            path1=np.vstack([path[path[:,0]>x+6],[x+6,y,z]])
            path2=np.vstack([[x-6,y,z],path[path[:,0]<x-6]])
            triangles=np.vstack([tube(path1,w['r']),tube(path2,w['r'])])
        else:triangles=tube(path,w['r'])
        pack(w['id'],triangles)
        put(w['source']+' → '+w['dest'],w['id'],w['color'],group='loom',node=w['owner'],station=w['station'])
def wiring():
    route()
    checks=relax()
    save(OUT/'leads.json',looms)
    with (OUT/'harness.csv').open('w',newline='',encoding='utf8') as f:
        wr=csv.writer(f);wr.writerow(['id','source','to','jacket','centerline_mm','minimum_radius_mm'])
        for w in looms:wr.writerow([w[k] for k in ('id','source','dest','color','mm','bend')])
    tubing()
    return checks
if __name__=='__main__':
    print(wiring())
    print([(w['id'],w['bend']) for w in looms])
