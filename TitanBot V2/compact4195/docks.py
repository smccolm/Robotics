"""Check service positions against the installed archive AABBs including wheels."""
from service_cad import *
from modules import stations
def bounds(p):
    b=p.BoundingBox()
    return [b.xmin,b.ymin,b.zmin,b.xmax,b.ymax,b.zmax]
def overlap(a,b):
    return all(min(a[i+3],b[i+3])-max(a[i],b[i])>.001 for i in range(3))
def run():
    original=json.loads((cache/"lee-box.json").read_text())
    a=cq.Assembly()
    row=[]
    obstacles=dict(original)
    for key,(x,s,n) in stations.items():
        holder=cq.importers.importStep(str(out/"Dock.step")).val()
        if s<0:holder=holder.rotate((0,0,0),(0,0,1),180)
        holder=holder.translate((x,43*s,46))
        # Full tie-off and 35 mm outward lift before unlatching. Keep the
        # inner face of the box 1 mm outside the deck on installation.
        power=key in ("MON","VS")
        w,d,h=(36,14,15) if power else (26,12,7+2.5*n)
        body=block(x,(44+d/2)*s,49+h/2,w,d,h,.3)
        lift=block(x,(44+(d+35)/2)*s,49+h/2,w,d+35,h)
        a.add(holder,name=key+" saddle",color=cq.Color(.13,.26,.34))
        a.add(body,name=key+" envelope",color=cq.Color(.85,.43,.1) if power else cq.Color(.3,.33,.34))
        sweep,foot=bounds(lift),bounds(holder)
        hits=[k for k,b in obstacles.items() if overlap(b,sweep) or overlap(b,foot)]
        row.append(dict(path=key,compared=len(obstacles),overlaps=hits))
        obstacles[key]=bounds(body)
        obstacles[key+" holder"]=bounds(holder)
    # Include neighbouring housings in both directions and both sides.
    for k,(x,s,n) in stations.items():
        other=[q for q,(_,side,_) in stations.items() if side==s and q!=k]
        gap=min(abs(stations[q][0]-x)-sum((obstacles[j][3]-obstacles[j][0])/2 for j in (q,k)) for q in other)
        assert gap>1
        next(r for r in row if r["path"]==k)["nearest_end_mm"]=round(gap,3)
    for key,dz in [("AWL_card",6.11),("AWR_card",6.11),("AV_board",4.61)]:
        b=list(original[key])
        b[2]+=dz
        b[5]+=dz+1.6
        # Previous copper posts, wires and probe seats are removed.
        hits=[k for k,c in original.items() if overlap(c,b) and not k.startswith(("AW","AV_","Leads/","Thermal/","Link/"))]
        row.append(dict(path=key,compared=len(original),overlaps=hits))
    a.add(read("AF01"),name="AF01 reference substrate",color=cq.Color(.05,.32,.24))
    a.save(str(out/"ServicePositions.step"))
    finish_step(out/"ServicePositions.step")
    put(HERE/"checks/docks.json",json.dumps(row,indent=2)+"\n")
    print(len(row),"positions",[(r['path'],r['overlaps']) for r in row if r['overlaps']])
    assert all(not r['overlaps'] for r in row)
if __name__=="__main__":run()
