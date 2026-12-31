"""AF01 hot DC ground return. Eliminate the filled inner sheet to its loaded pins."""
from collections import Counter
import csv
import hashlib
import json

import numpy as np
import shapely as sh
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import splu
from sexpdata import loads

from design import ROOT, OUT, save
from window_copper import fields, field

PCB = ROOT / "electronics/deck/Deck.kicad_pcb"
CONTACTS = PCB.with_name("contacts.csv")
RHO = 1.724e-5 * (1 + .00393 * 50)   # ohm mm at 70 C
PORTS = ("BAT.2 L.3 L.4 M.3 M.4 S.3 S.4 SENSE.2 AA1.1 AA2.2 DRVL.8 DRVL.16 "
         "DRVR.8 DRVR.16 J1.22 J3.1 J3.21 J3.22 CAM.2 PING.4 FAN.1 U5.7 Z1.1 Z2.2 Z2.3 C4.2 C5.2").split()


def thickness(board):
    layers=fields(fields(fields(board,"setup")[0],"stackup")[0],"layer")
    return {p[1]:float(field(p,"thickness")[0]) for p in layers if field(p,"type")[0]=="copper"}


def artwork(*,with_foil=False):
    board = loads(PCB.read_text(encoding="utf8"))
    gauges=thickness(board)
    nets = {p[1]: p[2].lstrip("/") for p in fields(board,"net")}
    with CONTACTS.open() as f:
        pins = {r["ref"]+"."+r["pin"]:r for r in csv.DictReader(f)}
    def pos(x,y):
        return round(x-180,5),round(115-y,5)
    pads = {}
    for fp in fields(board,"footprint"):
        ref = fp[1].split(":")[-1]
        ox,oy = field(fp,"at")
        for p in fields(fp,"pad"):
            if not p[1]:
                continue
            x,y = field(p,"at")
            r = pins[ref+"."+p[1]]
            xy = pos(x+ox,y+oy)
            assert xy == (float(r["x_mm"]),float(r["y_mm"]))
            net = nets[field(p,"net")[0]]
            assert net == r["net"] or (not r["net"] and net.startswith("unconnected-"))
            pads[r["group"]+"."+p[1]] = (net,xy,field(p,"drill")[0]/2)
    assert len(pads) == len(pins)
    # Check each segment's layer against the flat-layout routes.
    # Supply and motor paths contain no vias.
    copper = Counter((nets[field(s,"net")[0]],field(s,"width")[0],field(s,"layer")[0],
                      pos(*field(s,"start")),pos(*field(s,"end"))) for s in fields(board,"segment"))
    expected = Counter()
    routed = []
    for r in json.loads((OUT/"af-routes.json").read_bytes()):
        path = r["path"]
        for name,end in zip(("a","b"),(path[0],path[-1])):
            net,xy,radius = pads[r[name]]
            # The router terminates on a 0.25 mm grid inside the annulus.
            assert net == r["net"] and np.linalg.norm(np.subtract(xy,end[:2])) < radius
        for (x,y,l),(u,v,m) in zip(path,path[1:]):
            if l == m:
                expected[r["net"],r["width"],("F.Cu","B.Cu","In2.Cu")[l],(x,y),(u,v)] += 1
        if r["width"] >= .85:
            assert len({p[2] for p in path}) == 1
            foil = gauges[("F.Cu","B.Cu","In2.Cu")[path[0][2]]]
            length = np.linalg.norm(np.diff(path,axis=0),axis=1).sum()
            routed.append([r["net"],r["a"],r["b"],RHO*length/(foil*r["width"]),path[0][2]])
    assert expected == copper
    zones={nets[field(z,"net")[0]]:z for z in fields(board,"zone")}
    zone=zones["GND"]
    assert field(zone,"layer")[0] == "In1.Cu" and nets[field(zone,"net")[0]] == "GND"
    fills = [sh.Polygon([pos(x,y) for _,x,y in field(p,"pts")]).buffer(0)
             for p in fields(zone,"filled_polygon")]
    assert fills
    # Non-plated holes and other nets have antipads already in the fill.
    # Suppress drills even at unused GND pads. Loaded pins are equipotential
    # out to the plated wall, the other holes remain open.
    holes = sh.union_all([sh.Point(xy).buffer(radius) for name,(net,xy,radius) in pads.items()
                          if net=="GND" and name not in PORTS])
    region = sh.union_all(fills).difference(holes)
    assert all(pads[n][0]=="GND" and region.covers(sh.Point(pads[n][1])) for n in PORTS)
    regions={"GND":region}
    for net,layer in (("VS","F.Cu"),("V5","B.Cu")):
        assert field(zones[net],"layer")[0]==layer
        fills=[sh.Polygon([pos(x,y) for _,x,y in field(p,"pts")]).buffer(0)
               for p in fields(zones[net],"filled_polygon")]
        regions[net]=sh.union_all(fills)
        assert all(regions[net].covers(sh.Point(xy)) for n,xy,_ in pads.values() if n==net)
    if with_foil:return regions,pads,routed,gauges
    return regions,pads,routed


def reduce_plane(region,pads,h,ports,foil):
    a,b,c,d = region.bounds
    xx,yy = np.arange(a+h/2,c,h),np.arange(b+h/2,d,h)
    mask = sh.contains_xy(region,xx[None,:],yy[:,None])
    ids = np.full(mask.shape,-1,dtype=int)
    n = len(ports)
    for i,key in enumerate(ports):
        _,(x,y),radius = pads[key]
        touch = mask & ((xx[None,:]-x)**2+(yy[:,None]-y)**2 < radius**2)
        assert touch.any() and (ids[touch]<0).all()
        ids[touch] = i
    free = mask & (ids<0)
    ids[free] = np.arange(free.sum())+n
    i = np.r_[ids[:-1].ravel(),ids[:,:-1].ravel()]
    j = np.r_[ids[1:].ravel(),ids[:,1:].ravel()]
    keep = (i>=0)&(j>=0)&(i!=j)
    i,j = i[keep],j[keep]
    w = np.ones_like(i,dtype=float)
    mat = coo_matrix((np.r_[w,w,-w,-w],(np.r_[i,j,i,j],np.r_[i,j,j,i]))).tocsc()
    # Solve one amp from each pin to BAT.2 with one reusable factorization.
    from scipy.sparse.csgraph import connected_components
    count, labels = connected_components(mat,directed=False)
    assert (labels[:n]==labels[0]).all()
    use = labels==labels[0]
    A = mat[use,:][:,use][1:,1:].tocsc()
    lu = splu(A,permc_spec="MMD_AT_PLUS_A")
    cols = []
    error = 0.
    for k in range(0,n-1,4):
        unit = np.eye(A.shape[0],min(n-1-k,4),k=-k)
        v = lu.solve(unit)
        error = max(error,abs(A@v-unit).max())
        cols.append(v[:n-1])
    z = np.hstack(cols) * (RHO/foil)
    assert error<1e-7 and np.allclose(z,z.T) and np.min(np.linalg.eigvalsh(z))>0
    return dict(step_mm=h, cells=int(use.sum()), residual_A=error,
                ignored_cells=int((~use).sum()), impedance=z.tolist())


def build():
    before=hashlib.sha256(PCB.read_bytes().replace(b"\r\n",b"\n")).hexdigest()
    regions,pads,routed,gauges = artwork(with_foil=True)
    results={}
    for net,steps in (("V5",(.24,.20,.17)),("VS",(.30,.20,.14)),("GND",(.50,.32,.22))):
        ports=PORTS if net=="GND" else [k for k,v in pads.items() if v[0]==net]
        levels=[]
        for h in steps:
            layer={"VS":"F.Cu","V5":"B.Cu","GND":"In1.Cu"}[net]
            level=reduce_plane(regions[net],pads,h,ports,gauges[layer])
            print(net,h,level["cells"],level["residual_A"],flush=True)
            levels.append(level)
        delta = abs(np.array(levels[-1]["impedance"])-levels[-2]["impedance"]).max()
        results[net]=dict(ports=ports,levels=levels,max_change_mOhm=1000*delta)
        print("Largest final change in mOhm",delta*1000,flush=True)
    assert before==hashlib.sha256(PCB.read_bytes().replace(b"\r\n",b"\n")).hexdigest()
    save("af-plane.json",dict(pcb=before,copper_mm=gauges,
         sheets=results,tracks=routed))


if __name__=="__main__":
    build()
