"""Independent checks of the purchased wheel reconstruction. CAD mm, dynamics SI."""

import math
import numpy as np
import cadquery as cq

from design import OUT, MOTOR_X, MOTOR_Y, ROLLERS, WHEEL_RHO, save, table
import mecanum as g
import mecanum_cad as cad
from mechanics import Assembly, oem


def estimate(retained=True):
    # Plausible densities, not measurements of the actual product.
    density = {"Wheel pin": 7.85, "Wheel screw": 7.85, "Roller": 1.13, "TT coupling": 1.41}
    if retained:
        density.update({"Axle drawbar":7.8,"Axle locknut":7.9,"Axle lock ring":1.15,"Axle sleeve":2.70,"Axle cap":2.70})
    if retained in ("spring","cushion","keyed","rolling"):
        density["Axle cushion"] = 1.15
        density["Axle cup"] = 2.70
        density["Axle long drawbar"] = 7.8
    a = Assembly()
    rolling = retained=="rolling"
    cad.install(a, 1, 1, "FL","keyed" if rolling else retained)
    if rolling:
        import rolling_cad as o
        density["Wheel pin"]=7.80
        replacement={k:cq.importers.importStep(str(o.DEST/(tag+"-FL-RR.step"))).val() for k,tag in (("Hub","O01"),("Rim","O02"))}
        replacement["Wheel pin"]=cad.orient_journal(o.pin(),-45).val()
        principal_mass,principal_tensor=o.measure()
    rows = []
    hub = []
    origin = np.array([MOTOR_X, MOTOR_Y, 15.15])
    for name, part, loc, _, _, _ in a.items:
        item = name.rsplit(" ", 1 if name.startswith("Axle ") else 2)[0]
        if rolling:
            part=replacement.get(item,part)
        p = part.moved(loc)
        cg = np.array(p.Center().toTuple()) - origin
        # Volume mm³ and unit-density principal tensor mm^5 to SI.
        d = density.get(item, 1.13) * 1e-6
        if item == "Axle spring":
            d = 0.0001362 / p.Volume()  # retain supplier mass despite illustrative ground ends
        m = p.Volume() * d
        I = np.array(cq.Shape.matrixOfInertia(p)) * d * 1e-6
        if rolling and item=="Roller":
            principal,roller_mass=principal_tensor,principal_mass
            rows.append([name,"","",round(roller_mass*1000,7),*np.round(cg,5)])
            continue
        rows.append([name, round(p.Volume(), 5), d * 1e6, round(m * 1000, 7), *np.round(cg, 5)])
        if item == "Roller":
            principal = np.linalg.eigvalsh(I)
            roller_mass = m
        else:
            hub.append((m, cg * 0.001, I))
    mass = sum(m for m, _, _ in hub)
    centre = sum(m * c for m, c, _ in hub) / mass
    tensor = np.zeros((3, 3))
    for m, c, I in hub:
        v = c - centre
        tensor += I + m * (np.eye(3) * np.dot(v, v) - np.outer(v, v))
    assert np.max(np.abs(centre[[0, 2]])) < 0.00001
    assert np.max(abs(tensor - np.diag(np.diag(tensor)))) < 2e-9
    table(
        OUT / ("rolling-mass.csv" if rolling else "keyed-mass.csv" if retained=="keyed" else "cushion-mass.csv" if retained=="cushion" else "spring-mass.csv" if retained == "spring" else "axle-mass.csv" if retained else "wheel-mass.csv"),
        ["component", "mm3", "assumed_g_cc", "grams", "cg_x_mm", "cg_y_mm", "cg_z_mm"],
        rows,
    )
    return dict(
        hub_kg=mass,
        cg_outboard_m=centre[1],
        hub_tensor=np.diag(tensor).tolist(),
        roller_kg=roller_mass,
        roller_tensor=principal.tolist(),
        assembly_g=round((mass + ROLLERS * roller_mass) * 1000, 3),
    )


def mounting(retained=True):
    import retainer
    # Import Adafruit's actual solids. Check the two shaft interfaces in the
    # freely centered state, and again just beyond each predicted contact.
    stock = retainer.through_shaft().val() if retained else oem(3777)[1]
    p = stock.rotate(cad.O, cad.Y, -90).translate((0, 25.5 - g.FACE, 0))
    shaft = p.rotate(cad.O, cad.X, 90)
    a = (retainer.sleeve() if retained else cad.adapter()).val()
    hub = cad.socket().val().translate((0, 0, MOTOR_Y - g.FACE))
    measured = []
    for title, plug, sleeve, limit in [
        ("double D", shaft, a, g.flat_play()),
        ("hex", a, hub, g.hex_play()),
    ]:
        assert plug.intersect(sleeve).Volume() < 1e-6
        for s in (-1, 1):
            for offset in (-0.12, 0.12):
                angle = math.degrees(limit) + offset
                common = plug.rotate(cad.O, cad.Z, s * angle).intersect(sleeve).Volume()
                assert (common > 1e-6) == (offset > 0), (title, angle, common)
                measured.append([title, round(s * angle, 6), round(common, 8)])
    table(OUT / ("axle-play.csv" if retained else "wheel-play.csv"), ["interface", "deg", "common_mm3"], measured)
    # Full revolution radial clearance between the stationary housing and
    # the adapter, using a bounding cylinder at the motor end.
    envelope = (
        cad.tube(5.1 if retained else 4.38, 0, retainer.SHOULDER if retained else g.SHOULDER).val().rotate(cad.O, cad.X, -90).translate((0, g.FACE, 0))
    )
    housing = [oem(3777)[k].rotate(cad.O, cad.Y, -90).translate((0, 25.5, 0)) for k in (0, 5)]
    return dict(
        flat_engaged_mm=round(shaft.BoundingBox().zmax, 4),
        hex_engaged_mm=round(g.LENGTH + g.FACE - (MOTOR_Y - g.LAND), 4),
        housing_gap_mm=round(min(envelope.distance(h) for h in housing), 5),
        shaft_half_deg=math.degrees(g.flat_play()),
        hex_half_deg=math.degrees(g.hex_play()),
        lash_deg=math.degrees(2 * g.PLAY),
        rim_motion_mm=2 * g.PLAY * g.R,
        encoder_pitch_deg=18,
    )


def envelope():
    # Project the CAD surface onto a plane perpendicular to the shaft. Each
    # sphere's radial extent is exact. Compare continuously over one sector.
    theta = np.linspace(-g.ALPHA, g.ALPHA, 1601)
    profile = np.linspace(-g.HALF, g.HALF, 501)
    radii = np.array([g.radius(x) for x in profile])
    geom = {}
    curves = []
    for count in [0, 5, 7, 9, 11, 15, 21]:
        if count == 0:
            xs = np.linspace(-12.5, 12.5, 7) / math.sqrt(2)
            points = list(zip(xs, 30 - np.hypot(WHEEL_RHO, xs)))
        else:
            points = list(g.nodes(count))
        # Max projection uses all rollers including neighbours across seams.
        samples = [
            (WHEEL_RHO * np.cos(theta + t) + x * np.sin(theta + t) + r)
            for t in (-2 * g.ALPHA, 0, 2 * g.ALPHA)
            for x, r in points
        ]
        error = (g.R - np.max(samples, axis=0)) * 1000
        curves.append(error)
        geom[str(count)] = dict(
            max_dip_um=round(float(error.max()), 4),
            rms_um=round(float(np.sqrt(np.mean(error**2))), 4),
        )
    t = theta[:, None]
    k = np.sin(t) / math.sqrt(2)
    full = WHEEL_RHO * np.cos(t) + k * profile + np.sqrt(1 - k * k) * radii
    design_error = (g.R - full.max(axis=1)) * 1e3
    assert np.max(abs(design_error)) < 0.05
    legacy = np.linspace(-12.5, 12.5, 501)
    dr = 5.2 - 3.67
    ar = (12.5**2 + dr**2) / (2 * dr)
    old = 5.2 - ar + np.sqrt(ar**2 - legacy**2)
    old_error = (
        g.R - (WHEEL_RHO * np.cos(t) + k * legacy + np.sqrt(1 - k * k) * old).max(axis=1)
    ) * 1000
    table(
        OUT / "wheel-contact.csv",
        [
            "degrees",
            "F_cad_um",
            "G_profile_um",
            "F_7_um",
            "G_5_um",
            "G_7_um",
            "G_9_um",
            "G_11_um",
            "G_15_um",
            "G_21_um",
        ],
        np.column_stack([np.degrees(theta), old_error, design_error, *curves]).round(5).tolist(),
    )
    return dict(
        stations=geom,
        profile_error_um=float(np.max(abs(design_error))),
        old_profile_error_um=float(np.max(abs(old_error))),
        tangent_end_mm=g.tangent(g.ALPHA)[0],
    )


def sweep():
    """Clear a solid rotary envelope against the actual neighbour shapes."""
    from mechanics import build
    from design import WHEEL_WIDTH

    parts = [(n, layer, p.moved(loc)) for n, p, loc, _, layer, _ in build().items]
    boxes = [p.BoundingBox() for _, _, p in parts]
    results = {}
    for i, label in enumerate(g.LABELS):
        cx = MOTOR_X if i < 2 else -MOTOR_X
        cy = MOTOR_Y if i % 2 == 0 else -MOTOR_Y
        pad = 0.20  # offset, loaded radius and discretization reserve
        hh = WHEEL_WIDTH / 2
        bound = cq.Solid.makeCylinder(g.R + pad, 2 * hh, (cx, cy - hh, 15.15), (0, 1, 0))
        # Rotation preserves radius and axial extent. One complete check
        # covers every wheel angle. Nose of adapter checked in mounting().
        close = []
        for (name, layer, obj), b in zip(parts, boxes, strict=True):
            if layer == label:
                if name.startswith(("Axle ", "TT coupling ", "TT shaft ", "Encoder ")):
                    continue
                assert max(b.ymax - cy, cy - b.ymin) <= hh + 0.001, (name, b.ymax, b.ymin)
                if label == "FL":
                    outside = obj.cut(bound).Volume()
                    assert outside < 1e-5, (name, outside)
                continue
            dx = max(0, cx - b.xmax, b.xmin - cx)
            dy = max(0, abs(cy - b.ymax) if b.ymax < cy else b.ymin - cy) - hh
            dz = max(0, 15.15 - b.zmax, b.zmin - 15.15)
            if math.hypot(dx, dz) > g.R + pad + 5 or dy > 5:
                continue
            gap = bound.distance(obj)
            close.append((round(gap, 5), name))
            assert gap > 1e-4 and bound.intersect(obj).Volume() < 1e-6, (name, label, gap)
        assert close
        results[label] = dict(nearest=sorted(close)[:4], candidates=len(close))
    return dict(radius_mm=g.R + pad, width_mm=WHEEL_WIDTH, stations=results)


def check_mesh(file,expected):
    # Require two opposed triangles at each edge, with no collapsed facets.
    facets=np.fromfile(file,offset=84,dtype=[("normal","<f4",3),("v","<f4",(3,3)),("tag","<u2")])
    a=facets["v"].astype(float)
    _,idx=np.unique(a.reshape(-1,3),axis=0,return_inverse=True)
    t=idx.reshape(-1,3)
    edges=np.stack((t,t[:,[1,2,0]]),axis=-1).reshape(-1,2)
    assert not (edges[:,0]==edges[:,1]).any(),file
    direction=(edges[:,0]<edges[:,1]).astype(int)*2-1
    _,inv,counts=np.unique(np.sort(edges,axis=1),axis=0,return_inverse=True,return_counts=True)
    assert (counts==2).all() and not np.bincount(inv.ravel(),direction).any(),file
    vol=np.einsum("ij,ij->i",a[:,0],np.cross(a[:,1],a[:,2])).sum()/6
    assert abs(vol-expected)<.001*expected,(file,vol,expected)
    return len(t),round(float(vol),4)


def hub_schedule(folder):
    import csv
    entries=[]
    with (folder/'parts.csv').open() as stream:
        for row in csv.DictReader(stream):
            file=row['file']
            if not file.endswith('.stl'): continue
            a=np.fromfile(folder/file,offset=84,dtype=[('n','<f4',3),('v','<f4',(3,3)),('tag','<u2')])
            dims=np.ptp(a['v'].reshape(-1,3),axis=0)
            code=file[:-4]
            item={'K01-cap':'White turbine hubcap','K02-inboard':'Hub fit coupon'}.get(code)
            if not item:
                item='Wheel '+code[4:9]+(' inner' if code.endswith('-in') else ' outer')
            entries.append([code,item,'optional' if code.startswith('K02') else row['per_robot'],
                            'PA12','Prototype only. Gauge fits and machine bearing features.',
                            *[round(float(v),3) for v in dims],row['volume_mm3'],code+'.step',file])
    extra=folder/'assembly-parts.csv'
    if extra.is_file():
        with extra.open() as stream:
            for row in csv.DictReader(stream):
                file=row['file']
                if not file.endswith('.stl'): continue
                a=np.fromfile(folder/file,offset=84,dtype=[('n','<f4',3),('v','<f4',(3,3)),('tag','<u2')])
                dims=np.ptp(a['v'].reshape(-1,3),axis=0)
                code=file[:-4]
                item,mat,route={
                    'L04':('Drilled outer '+code[4:9],'PA12','Machine 45 degree outer passages in an indexing fixture'),
                    'L05':('Pin closure plug','PA12','Machine from rod. Qualify bonding and positive retention.'),
                    'L06':('Ground roller pin','Stainless steel','Centreless grind and polish. Gauge both seats and chamfer.'),
                    'L07':('Barrel roller','TPU','Mould and finish bore. Verify durometer, friction, bearing wear.'),
                    'L08':('Cross drive M2 screw','Stainless steel','Swiss turn and roll or chase M2 x 0.4. Inspect drive recess.'),
                }[code[:3]]
                entries.append([code,item,row['qty'],mat,route,*[round(float(v),3) for v in dims],row['mm3'],code+'.step',file])
    table(folder/'make.csv','id item quantity material route x_mm y_mm z_mm volume_mm3 solid additional'.split(),entries)


def hub_parts():
    """Export one local wheel set with the original shared axle datum."""
    import hashlib
    folder=OUT.parent/'fabrication/hub'
    folder.mkdir(parents=True,exist_ok=True)
    rows=[]
    meshes=[]
    def mouldings():
        yield 'K01-cap',4,cad.insert()
        yield 'K02-inboard',0,cad.socket()
        # The interactive assembly keeps its roller supports as named
        # groups. Join the nine seats to each rim for a single printable
        # solid and verify the shared cylindrical boundary by volume.
        for hand,tag in [(-1,'FL-RR'),(1,'FR-RL')]:
            for side,base,label in [(-1,cad.socket(),'in'),(1,cad.body(),'out')]:
                rim=base.val().Solids()[0]
                webs=cad.web(hand,side).val().Solids()
                items=list(webs)
                if side==1:
                    items.extend(cad.receiver().val().translate((x,y,0)) for x,y in g.positions())
                fused=rim.fuse(*items)
                expected=rim.Volume()+sum(s.Volume() for s in items)
                assert fused.isValid() and len(fused.Solids())==1,(tag,label)
                assert abs(fused.Volume()-expected)<.25,(tag,label,fused.Volume(),expected)
                yield 'K03-'+tag+'-'+label,2,cq.Workplane("XY").add(fused)
    for name,qty,shape in mouldings():
        step,stl=[folder/(name+suffix) for suffix in ('.step','.stl')]
        cq.exporters.export(shape,str(step))
        check=cq.importers.importStep(str(step)).val()
        assert check.isValid() and len(check.Solids())==1
        assert abs(check.Volume()-shape.val().Volume())<.01
        # Tessellate the actual exchange model at an absolute tolerance.
        # Relative meshing collapsed a pair of triangles on a cap fillet.
        check.exportStl(str(stl),tolerance=.008,angularTolerance=.075,relative=False)
        meshes.append([stl.name,*check_mesh(stl,check.Volume())])
        for path in (step,stl):
            rows.append([path.name,qty,round(check.Volume(),4),hashlib.sha256(path.read_bytes()).hexdigest()])
    table(folder/'mesh-checks.csv',['file','triangles','signed_volume_mm3'],meshes)
    table(folder/'parts.csv',['file','per_robot','volume_mm3','sha256'],rows)
    hub_schedule(folder)


def run():
    data = dict(mass=estimate(), mount=mounting(), original_mass=estimate(False),original_mount=mounting(False),contact=envelope(), sweep=sweep())
    save("wheel.json", data)
    print(data, flush=True)
    # Mesh last. OCC triangulation can inflate subsequent bounding boxes.
    hub_parts()


if __name__ == "__main__":
    run()
