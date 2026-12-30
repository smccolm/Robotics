"""Dress the short runs under the permit tails and at the jaw housings."""
import numpy as np
from terminals import design


def finish(data):
    pins,parts,links,bonds=design()
    data.update(terminals=pins,parts=parts,bonds=bonds)
    for w in data['wires']:
        if w['name']=='RF':continue
        w.update(next(t for t in links if t['name']==w['name']))
        a=pins[w['start']]
        p=np.array(w['points'])
        if w['start'].startswith(('CR.','CL.')) or w['start'].endswith(('.PG','.VIN')):
            delta=np.array(a['point'])+np.array(a['axis'])*a['exit']-p[1]
            p[0]=a['point']
            dist=np.linalg.norm(p[1:]-p[1],axis=1)
            p[1:-2]+=np.exp(-(dist[:-2,None]/4)**2)*delta
        if w['end'] in ['JAW_R.PWM2','JAW_R.VS']:
            y,amplitude=(-28.5,-.32) if w['end'].endswith('PWM2') else (-15.6,.24)
            delta=(p[2:-2]-[122.3,y,55])/5
            p[2:-2,1]+=amplitude*np.exp(-np.sum(delta**2,axis=1))
        if w['start']=='U5.TRIG':
            t=np.arange(len(p)-2)
            p[2:,1]-=.32*np.minimum((t+1)/3,1)*np.exp(-((t-3)/6)**2)
        w['points']=p.round(4).tolist()
    return data
