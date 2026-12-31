"""Route the axle card on a 0.125 mm grid. Keep via drill centres off all pads."""
from heapq import heappush, heappop
from itertools import count
import numpy as np

def routes(width,height,pads):
    step=.125
    yy,xx=np.mgrid[:height+step:step,:width+step:step]
    index=lambda x,y:(round(y/step),round(x/step))
    edges=np.minimum.reduce([yy,xx,height-yy,width-xx])
    terminals={}
    obstacles=[]
    def obstacle(net,x,y,w,h,sides,round_pad):
        i,j=index(x,y)
        size=int(max(w,h)/step/2+10)
        ys=slice(max(0,i-size),i+size+1)
        xs=slice(max(0,j-size),j+size+1)
        dx,dy=abs(xx[ys,xs]-x),abs(yy[ys,xs]-y)
        d=(np.hypot(dx,dy)-w/2 if round_pad else
           np.hypot(np.maximum(0,dx-w/2),np.maximum(0,dy-h/2)))
        obstacles.append((net,sides,ys,xs,d))
    for net,x,y,w,h,drill in pads:
        sides=(0,1) if drill else (0,)
        obstacle(net,x,y,w,h,sides,bool(drill))
        if net:
            terminals.setdefault(net,[]).append([(s,*index(x,y)) for s in sides])
    for net,pins in sorted(terminals.items(),key=lambda p:len(p[1])):
        if len(pins)<2: continue
        wall=np.stack([edges<.55]*2)
        via=edges<.76
        for name,sides,ys,xs,d in obstacles:
            if name!=net:
                for layer in sides:
                    wall[layer,ys,xs]|=d<.305
            via[ys,xs]|=d<.51
        tree=set(pins.pop(0))
        while pins:
            goals={p for pin in pins for p in pin}
            back={}
            costs={}
            q=[]
            for p in sorted(tree):
                costs[p]=0
                heappush(q,(0,p))
            while q:
                dist,p=heappop(q)
                if costs[p]<dist:continue
                if p in goals:break
                z,y,x=p
                for a,b,c,w in [(z,y-1,x,10),(z,y+1,x,10),(z,y,x-1,10),(z,y,x+1,10),
                                (z,y-1,x-1,14),(z,y-1,x+1,14),(z,y+1,x-1,14),(z,y+1,x+1,14),
                                (1-z,y,x,180)]:
                    t=(a,b,c)
                    if wall[t] or (a!=z and via[y,x]):continue
                    if costs.get(t,10**8)>dist+w:
                        costs[t]=dist+w
                        back[t]=p
                        heappush(q,(dist+w,t))
            else:raise ValueError(("unrouted",net,goals))
            pin=next(v for v in pins if p in v)
            pins.remove(pin)
            tree.update(pin)
            end=p
            direction=None
            def point(pt):return pt[2]*step,pt[1]*step
            while p in back:
                prev=back[p]
                d=tuple(i-j for i,j in zip(p,prev))
                if direction and direction!=d:
                    if p!=end:yield net,p[0],point(p),point(end)
                    end=p
                tree.add(p)
                if p[0]!=prev[0]:
                    yield net,2,point(p),None
                    end=prev
                    obstacle(net,*point(p),.65,.65,(0,1),True)
                    via|=np.hypot(xx-p[2]*step,yy-p[1]*step)<.8
                else:
                    obstacle(net,*point(p),.20,.20,(p[0],),True)
                direction=d
                p=prev
            if end!=p:yield net,p[0],point(p),point(end)
