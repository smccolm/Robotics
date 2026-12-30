"""Kinematic service loops and cable-to-moving-part screens in millimetres."""
import json
from math import radians,cos,sin
import numpy as np
from scipy.optimize import brentq
from harness_check import SOURCE,OUT,measure,distances,table
from wire_grid import sample
from design import MOTOR_X,MOTOR_Y,WHEEL_WIDTH,save

def length(p):
    return np.linalg.norm(np.diff(p,axis=0),axis=1).sum()

def pan(w,angle):
    # Preserve the same fixed tangent at the electronics end for every pose.
    p=np.array(w['points'])
    i=121 if 'panAnchor' in w else np.flatnonzero(p[:,0]<53)[0]
    pin=np.array([103.75,-11.40 if w['start']=='CAM.V5' else -8.86,113.])
    origin=np.array([106.,0.,0.])
    a=radians(angle)
    R=np.array([[cos(a),-sin(a),0],[sin(a),cos(a),0],[0,0,1.]])
    tip=origin+R@(pin-origin)
    head=tip-2*R[:,0]
    end=p[i]
    tangent=(end-p[i+1])/np.linalg.norm(end-p[i+1])
    t=np.linspace(0,1,121)[:,None]
    u=1-t
    arm,depth=16,8
    def path(h):
        c=head-arm*R[:,0]
        e=end+arm*tangent
        return (u**5*head+5*t*u**4*c+10*t**2*u**3*(c+depth*R[:,0]+[0,0,h])+
                10*t**3*u**2*(e-depth*tangent+[0,0,h])+5*t**4*u*e+t**5*end)
    h=brentq(lambda h:length(path(h))-59.0,0,90)
    return {**w,'panAnchor':121,'points':np.vstack((tip,path(h),p[i+1:])).round(4).tolist()}


def run(write=False):
    import surface_check as sc
    d=json.loads(SOURCE.read_bytes())
    def mobile(w): return w['start'].startswith('CAM.')
    candidate=[pan(w,0) if mobile(w) else w for w in d['wires']]
    if not write: assert candidate==d['wires']
    d['wires']=candidate
    runs=[w for w in candidate if not mobile(w)]
    def fixed_path(w):
        return sample(w['points'][1:-1] if w['name']!='RF' else w['points'],.10)
    # Include both stationary continuations of the camera wires.
    stationary=runs+[{**w,'points':w['points'][120:]} for w in candidate if mobile(w)]
    pts=[fixed_path(w) for w in stationary]
    points=np.vstack(pts)
    sizes=np.concatenate([np.full(len(p),w['width']) for p,w in zip(pts,stationary)])
    # Revolved body, including 0.20 mm radial reserve.
    r=np.hypot(abs(points[:,0])-MOTOR_X,points[:,2]-15.15)-30.2
    axial=abs(abs(points[:,1])-MOTOR_Y)-WHEEL_WIDTH/2
    wheel=float(np.min(np.hypot(r.clip(0),axial.clip(0))-sizes))-.05
    masks={'camera':(106,0),'left':(116,22),'right':(116,-22)}
    group={k:sc.index_mesh(lambda a:a['layer']==k)[0] for k in masks}
    top=sc.index_mesh(lambda a:a['layer'] not in masks and a['pos'][2]>70)[0]
    cid,sid,dist=sc.reference(0),sc.reference(0),sc.reference(0.)
    near=[0.,0.,0.]
    def clearance(loc,p,r):
        result=1e4
        for pt,width in zip(p,r):
            loc.FindClosestPoint(pt,near,cid,sid,dist)
            result=min(result,float(dist)**.5-width)
        return result
    rows=[]; frames=[]
    for i in range(49):
        theta=-36+1.5*i
        jaws=-10+23*i/48
        moving=[pan(w,theta) for w in candidate if mobile(w)]
        frames.append([w['points'][:122] for w in moving])
        # Only the free 59 mm arch changes. Check it against every wire,
        # the camera solid in local coordinates, and the fixed upper deck.
        wires=distances(moving+runs)[0]
        a=np.vstack([sample(w['points'][1:122],.10) for w in moving])
        radius=np.full(len(a),moving[0]['width'])
        gaps=[clearance(top,a,radius)]
        for k,(x,y) in masks.items():
            ang=radians(theta if k=='camera' else jaws*(1 if k=='right' else -1))
            c,s=cos(ang),sin(ang)
            p=np.vstack((points,a))
            widths=np.r_[sizes,radius]
            mask=(p[:,0]>78)&(p[:,2]>98) if k=='camera' else (p[:,0]>94)&(p[:,2]>50)&(p[:,2]<100)
            o=np.array([x,y,0])
            local=(p[mask]-o)@np.array([[c,-s,0],[s,c,0],[0,0,1]])+o
            gaps.append(clearance(group[k],local,widths[mask]))
        rows.append([theta,jaws,*[measure(w)[0] for w in moving],min(measure(w)[3] for w in moving),wires,*gaps])
    data=np.array(rows)
    result=dict(poses=len(rows),wheel_envelope_mm=round(wheel,4),
        length_change_mm=round(float(np.ptp(data[:,2:4],axis=0).max()),5),
        bend_mm=round(float(data[:,4].min()),4),wire_mm=round(float(data[:,5].min()),5),
        sampled_gaps_mm=dict(zip(['fixed','pan','left','right'],data[:,6:].min(axis=0).round(5).tolist())))
    print(result,flush=True)
    table(OUT/'cable-motion.csv','pan_deg jaw_deg supply_mm return_mm radius_mm wire_mm fixed_mm camera_mm left_mm right_mm'.split(),data.round(5))
    assert result['length_change_mm']<.01 and result['bend_mm']>6.1 and wheel>.4
    assert min(result['sampled_gaps_mm'].values())>=.45 and result['wire_mm']>=.4
    save('cable-motion.json',result)
    (OUT/'pan-paths.json').write_bytes((json.dumps(frames,separators=(',',':'))+'\n').encode())
    if write: SOURCE.write_bytes((json.dumps(d,separators=(',',':'))+'\n').encode())


if __name__=='__main__':
    import sys
    run('--update' in sys.argv)
