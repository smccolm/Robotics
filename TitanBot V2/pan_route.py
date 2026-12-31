"""B14 power pair. All coordinates in mm, camera facing robot +X at zero pan."""
import numpy as np
from math import cos,sin,radians
from scipy.optimize import brentq

PIVOT=np.array([106.,0.,0.])
HEAD=104.0
STRIP=1.15
BOT=110.7
RUN=(88.29,87.87)


def rotation(degrees):
    a=radians(degrees)
    return np.array([[cos(a),-sin(a),0.],[sin(a),cos(a),0.],[0.,0.,1.]])


def end(j):
    return np.array([HEAD,-11.43,BOT+4.61+2.54*j])


def point(p,angle):
    return PIVOT+rotation(angle)@(np.asarray(p)-PIVOT)


def shape(j,angle,k):
    x=97.+j*2.5
    pad=end(j)
    v=point(pad-[8.,0,0],angle)
    return np.array([[x,-33,55.8],[x,-33,60],[x,-41.8,63],[x,-41.8,79.8],
                    [x,-28,87+j],[x-k,-10.5-7*j,99+j],v,point(pad,angle)])


def length(path,trim=6.):
    d=np.diff(path,axis=0)
    l=np.linalg.norm(d,axis=1)
    d/=l[:,None]
    a=np.arccos(np.clip((d[:-1]*d[1:]).sum(axis=1),-1,1))
    f=.49*l
    f[0]=.99*l[0]
    f[-1]=.99*l[-1]
    t=np.minimum(trim,np.minimum(f[:-1],f[1:]))
    r=t/np.tan(.5*a)
    return l.sum()+np.sum(r*a-2*t),min(r)

def route(j,angle):
    k=brentq(lambda v:length(shape(j,angle,v))[0]-RUN[j],3.,16.)
    return shape(j,angle,k)
