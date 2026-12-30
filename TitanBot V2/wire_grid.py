"""Rasterize the assembly on a physical grid for routing. Origin and angles as in mechanics.py."""
from pathlib import Path
from ctypes import CDLL, c_int, c_float, c_void_p
import sys
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
import json,struct,numpy as np
from scipy.spatial.transform import Rotation
def meshes(file="exports/assembly.bin"):
 with open(file,'rb') as f:
  m=json.loads(f.read(struct.unpack('<I',f.read(4))[0]))
  b=f.read()
 for a in m:
  start,n=a['span']
  p=np.frombuffer(b,'<f4',n*3,start).reshape(-1,3) @ Rotation.from_euler("xyz",a['rot'],degrees=True).as_matrix().T + a['pos']
  yield a['name'],p,a


ORIGIN = np.array([-187, -55, 0])
STEP = .65
DIM = np.ceil((np.array([148,55,126])-ORIGIN)/STEP).astype(np.int32)
CACHE = Path('.cache')
FIELD = CACHE/'routing-field.npy'


def raster():
    lib=CDLL(str((CACHE/('wire_search.dll' if sys.platform=='win32' else 'wire_search.so')).resolve()))
    lib.surface.argtypes=[c_void_p]*3+[c_int]
    lib.surface.restype=None
    solid=np.zeros(DIM,np.uint8)
    for name,p,a in meshes():
        if name.startswith(('Roller ', 'Wheel pin ', 'Inboard web ', 'Outboard web ', 'Spider ', 'Rim ', 'Hub ', 'Wheel screw ', 'Wheel boss ')):
            continue
        pts=np.ascontiguousarray((p-ORIGIN)/STEP,np.float64)
        lib.surface(DIM.ctypes.data, solid.ctypes.data, pts.ctypes.data,len(pts)//3)
    x,y,z=np.ogrid[0:DIM[0],0:DIM[1],0:DIM[2]]
    x,y,z=[a*STEP+b for a,b in zip((x,y,z),ORIGIN)]
    swept=((abs(x)-60.4)**2+(z-15.15)**2<32**2)&(abs(y)>44.5)
    solid[swept]=1
    np.save(FIELD,ndi.binary_fill_holes(solid).astype(np.uint8))


def sample(path, pitch=.25):
    p=np.asarray(path)
    d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
    return np.array([np.interp(np.linspace(0,d[-1],int(d[-1]/pitch)+2),d,q) for q in p.T]).T


def field(additions):
    solid=np.load(FIELD)
    for obj in additions:
        a=np.array(obj['at'])
        b=np.array(obj['size'])/2
        low,high=np.rint((np.array([a-b,a+b])-ORIGIN)/STEP).astype(int)
        solid[tuple(slice(i,j+1) for i,j in zip(low,high))]=1
    return np.ascontiguousarray(ndi.distance_transform_edt(solid==0)*STEP,dtype=np.float32)


class Routing:
    def __init__(self, additions):
        self.room=field(additions)
        self.busy=np.full_like(self.room,8.)
        lib=CDLL(str((CACHE/('wire_search.dll' if sys.platform=='win32' else 'wire_search.so')).resolve()))
        self.search=lib.route
        self.search.argtypes=[c_void_p]*3+[c_float]*2+[c_void_p]*3+[c_int]
        self.search.restype=c_int

    def reserve(self,p,r):
        for chunk in np.array_split(p,max(1,len(p)//50)):
            low,high=[np.rint((v-ORIGIN)/STEP).astype(int).clip(0,DIM-1) for v in [chunk.min(0)-r-2,chunk.max(0)+r+2]]
            sub=self.busy[tuple(slice(i,j+1) for i,j in zip(low,high))]
            xyz=np.indices(sub.shape).reshape(3,-1).T
            dist=cKDTree(chunk).query((low+xyz)*STEP+ORIGIN)[0].reshape(sub.shape)
            np.minimum(sub,dist-r,out=sub)

    def start(self,p,r):
        x=np.round((p-ORIGIN)/STEP).astype(int)
        idx=x+np.indices((11,11,11)).reshape(3,-1).T-5
        gaps=np.minimum(self.room[tuple(idx.T)]-.16,self.busy[tuple(idx.T)])-r
        d=np.linalg.norm(idx*STEP+ORIGIN-p,axis=1)
        return idx[np.argmin(d+30*np.maximum(.15-gaps,0))].astype(np.int32)

    def connect(self,start,end,r):
        a,b=[self.start(p,r) for p in (start,end)]
        out=np.zeros(4000,dtype=np.int32)
        n=self.search(DIM.ctypes.data,self.room.ctypes.data,self.busy.ctypes.data,r,STEP,
                      a.ctypes.data,b.ctypes.data,out.ctypes.data,len(out))
        if n<=0:
            raise ValueError((n,a*STEP+ORIGIN,b*STEP+ORIGIN))
        return np.array(np.unravel_index(out[:n][::-1],DIM)).T*STEP+ORIGIN


if __name__=='__main__':
    raster()
