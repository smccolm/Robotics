"""B14 power pair. All coordinates in mm, camera facing robot +X at zero pan."""
import numpy as np
from math import cos,sin,radians
from scipy.optimize import brentq

PIVOT=np.array([106.,0.,0.])
HEAD=104.0
STRIP=1.15
BOT=110.7
RUN=(87.6,90.3)
PITCH=22.5
ORIGIN=np.array([99.,0.,111.38])  # PCB rear plane at the card end


def tilt(degrees):
    a=radians(degrees)
    return np.array([[cos(a),0.,sin(a)],[0.,1.,0.],[-sin(a),0.,cos(a)]])


FRAME=tilt(PITCH)
NORMAL=FRAME[:,0]


def mounted(p):
    return ORIGIN+FRAME@(np.asarray(p)-[HEAD,0.,BOT])


def rotation(degrees):
    a=radians(degrees)
    return np.array([[cos(a),-sin(a),0.],[sin(a),cos(a),0.],[0.,0.,1.]])


def land(j):
    return np.array([HEAD,-11.43,BOT+4.61+2.54*j])


def end(j):
    return mounted(land(j))


def point(p,angle):
    return PIVOT+rotation(angle)@(np.asarray(p)-PIVOT)


def shape(j,angle,k):
    x=97.+j*2.5
    pad=end(j)
    v=point(pad-8*NORMAL,angle)
    # Rise diagonally around the outboard edge of the tool bridge. Lift
    # the free bend toward the tipped PCB instead of adding a longer loop.
    return np.array([[x,-33,55.8],[x,-33,59.5],[x-1,-41.28,68],[x-4,-41.28,80.2],
                    [x-6,-26,91+2*j],[x-k,-11-4*j,108+2*j],v,point(pad,angle)])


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
    k=brentq(lambda v:length(shape(j,angle,v))[0]-RUN[j],3.,25.)
    return shape(j,angle,k)
