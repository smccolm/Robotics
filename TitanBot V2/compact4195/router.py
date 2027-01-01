"""Voxel search for the service loom, followed by sub-mm relaxation."""
import ctypes as ct
import sys
import numpy as np
from scipy.ndimage import distance_transform_edt, gaussian_filter1d, map_coordinates
from .viewer_release import ROOT, HERE, read
from .service_motion import DOCKS
from .flex import jacket, length

ORIGIN=np.array([-109.013,-51.017,44.891])
PITCH=.30
SHAPE=(750,342,165)
class Grid(ct.Structure):
    _fields_=[(k,ct.c_int) for k in "xyz"]
GRID=Grid(*SHAPE)

def engine():
    lib=ROOT/".cache"/("routing.dll" if sys.platform=="win32" else "routing.so")
    if lib.stat().st_mtime<(HERE/"routing.cpp").stat().st_mtime:
        raise ValueError("Rebuild routing.cpp")
    dll=ct.CDLL(str(lib))
    arr=lambda t:np.ctypeslib.ndpointer(t,flags="C_CONTIGUOUS")
    real,f32,i32=map(arr,(np.float64,np.float32,np.int32))
    dll.raster.argtypes=[Grid,arr(np.uint8),real,i32,ct.c_int]
    dll.lay.argtypes=[Grid,f32,real,ct.c_int,ct.c_float,ct.c_float]
    dll.route.argtypes=[Grid,f32,ct.c_float,i32,i32,i32]
    return dll

def cells(p):
    return np.ascontiguousarray((p-ORIGIN)/PITCH)
def occupancy(dll,parts):
    from .check_service import solids
    mask=np.zeros(SHAPE,np.uint8)
    # AF01 forms the floor. Build from the actual fitted solid for every
    # other object that reaches the routing region.
    active=[p for p in parts if p[0]!="AF01" and
            p[5][2]+65535*p[6][2]>45 and p[5][2]<95]
    for name,v,f in solids(active):
        dll.raster(GRID,mask,cells(v),f,len(f))
    mask[:,:,:4]=1
    mask[:,0,:]=mask[:,-1,:]=mask[:,:,-1]=1
    return np.ascontiguousarray(distance_transform_edt(mask==0).astype('f')*PITCH-.16)

def resample(p,step=.65):
    s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
    d=np.linspace(0,s[-1],int(np.ceil(s[-1]/step))+1)
    return np.stack([np.interp(d,s,x) for x in np.asarray(p).T],axis=1)

def relax(route,field,r):
    p=resample(route,.55)
    # Fair the grid stairs while keeping the fixed ends, spacing and
    # signed clearance from all previously laid jackets.
    base=p.copy()
    smooth=gaussian_filter1d(p,5,axis=0,mode="nearest")
    inner=np.minimum(np.arange(len(p)),np.arange(len(p))[::-1])
    p+=np.minimum(1,inner[:,None]*.16)*(smooth-p)
    def at(v):
        return map_coordinates(field,v.T,order=1,mode="nearest",prefilter=False)
    weight=np.minimum(1,inner[:,None]*.31)
    for k in range(56):
        force=(base-p)*.007
        force[1:-1]+=.34*(p[:-2]+p[2:]-2*p[1:-1])
        pos=cells(p)
        gap=at(pos)-r
        idx=gap<.34
        v=pos[idx]
        grad=np.stack([at(v+e)-at(v-e) for e in np.eye(3)],axis=1)
        force[idx]+=grad*(.42*(.34-gap[idx])/np.maximum(.14,np.linalg.norm(grad,axis=1)))[:,None]
        p+=weight*np.clip(force,-.1,.1)
    return resample(p)

def wire_bank(wires,parts,cache=None):
    dll=engine()
    if cache is not None and cache.exists():field=np.load(cache)
    else:
        field=occupancy(dll,parts)
        if cache is not None:np.save(cache,field)
    path=np.empty(4096,np.int32)
    def mark(route,r):
        dll.lay(GRID,field,cells(route),len(route),PITCH,r)
    def search(a,b,r):
        ends=np.rint(cells(np.array([a,b]))).astype(np.int32)
        n=dll.route(GRID,field,r,*ends,path)
        if not n:raise ValueError((a,b))
        return np.array(np.unravel_index(path[:n][::-1],SHAPE)).T*PITCH+ORIGIN
    jobs=[]
    for w in wires:
        if w["group"] not in DOCKS:
            mark(jacket(w),w["r"])
            continue
        flip=w["name"].endswith(".plug")
        p,contact=np.array(w["points"])[[-1,0] if flip else [0,-1]]
        t=np.sign(contact[1])
        side=t if abs(contact[1])>26 else -t
        end=contact+[0,side*3,0]
        jobs.append((w,p,contact,end,flip))
    def priority(job):
        w,p,c,end,j=job
        return -w["r"],-(w["group"]=="TEMP" and not j),np.linalg.norm(p-c)
    # The AA01 power leads move with the board. Other signal runs must
    # leave the vertical withdrawal volume free. Inflate the permit posts
    # separately to keep the returning bundle clear of their shoulders.
    masked=False
    for w,p,contact,end,flip in sorted(jobs,key=priority):
        if not masked and w["group"] not in ("VS","MON"):
            masked=True
            lo,hi=cells(np.array([[42.6,-38.4,58.12],[74.1,31.515,82.]])).round().astype(int)
            field[lo[0]:hi[0],lo[1]:hi[1],lo[2]:hi[2]]=-.5
            lo2,hi2=cells(np.array([[74.,-27.,45.],[86.,27.,64.]])).round().astype(int)
            field[lo2[0]:hi2[0],lo2[1]:hi2[1],lo2[2]:hi2[2]]-=.10
        r=w["r"]
        g=w["group"]
        # Start just beyond the crimp run reserved for this contact.
        waypoint=end+(end-contact)*.52
        path1=search(p,waypoint,r)
        route=relax(np.vstack([p,path1,end,contact]),field,r)
        if g=="TEMP" and not flip:
            # The 1.4 mm channel between AF01 and Q01 has a 46.7 mm midplane.
            mask=(route[:,0]>=84)&(abs(route[:,1])<8)&(route[:,2]<47.4)
            d=np.linalg.norm(route[:,:2]-p[:2],axis=1)
            route[mask,2]=46+.70*np.minimum(1,d[mask]/1.1)
        if flip:route=route[::-1].copy()
        w["points"]=route.round(5).tolist()
        w["mm"]=round(float(length(route))+w.get("strip",0),2)
        mark(route,r)
    for w in wires:outlets(w)

def outlets(w):
    # At the near driver probe leave the package top before curving
    # behind it. Keep the thermistor end fixed on the bonded bead.
    if w["name"]=="Q0B.feed":
        p=np.array(w["points"])
        p[1:6,2]=np.maximum(p[1:6,2],[56.08,56.03,55.90,55.74,55.61])
        w["points"]=p.round(5).tolist()
        w["mm"]=round(float(length(p)),2)
    if w["name"]=="TEMP3.feed":
        p=np.array(w["points"])
        d=np.linalg.norm(p-[64.9,-12.25,56.88],axis=1)
        p[:,2]+=.29*np.exp(-(d/3.45)**2)
        w["points"]=p.round(5).tolist()
        w["mm"]=round(float(length(p)),2)
    if w["name"]=="Q1A.plug":
        p=np.array(w["points"])
        # Follow the outside corner of the servo carrier during lift.
        d=np.linalg.norm(p[:,:2]-[73.7,31.115],axis=1)
        p[:,:2]+=.65*np.maximum(0,1-d[:,None]/3.5)**2
        w["points"]=p.round(5).tolist()
        w["mm"]=round(float(length(p)),2)
    # Keep curves inside the monitor outlet centre planes until the jackets
    # clear the support. Blend back to the routed path over the next 4 mm.
    g=w["group"]
    if g not in ("MON","SENSE") or not w["name"].endswith(".feed"):return
    p=np.array(w["points"])
    s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
    u=np.clip((s-(6.8 if g=="MON" else 4.9))/4,0,1)
    i=1 if g=="MON" else 0
    p[:,i]=p[0,i]+u*u*(3-2*u)*(p[:,i]-p[0,i])
    if g=="MON":
        # Stay axial through the bottom land of the bore.
        p[:3,0]=p[0,0]
        p[3,0]=p[0,0]-.14
        p[:,2]=np.minimum(p[:,2],49.16+np.maximum(0,s-7))
    else:
        p[:3,1]=p[0,1]
        p[3,1]=p[0,1]+.36
        if w["name"]=="SENSE4.feed":
            p[5:14,1]=np.maximum(p[5:14,1],[30.94,31.56,32.12,32.59,32.88,33,33,32.89,32.59])
    w["points"]=p.round(5).tolist()
    w["mm"]=round(float(length(p)),2)
