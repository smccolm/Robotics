"""Seated wheel option. Units mm. D059 cup, D060 drawbar and B71 catalog spring."""

import math
from functools import lru_cache
import cadquery as cq
from design import ROOT, OUT, save, table, MOTOR_X
from mecanum_cad import tube, X
import retainer as h

LENGTH = 4.80
DEPTH = 4.51
BASE = 1.00
EXTEND = LENGTH + BASE - h.GAP
SEAT = h.CAP_FACE + h.CAP
NUT = SEAT + LENGTH + BASE
SP = ROOT / "fabrication/preload"


@lru_cache(None)
def cup(depth=DEPTH):
    # Local datum on flat face against B70. Internal guide open toward D057.
    s = tube(2.80, -(depth + BASE), 0)
    s = s.faces(">Z").edges().chamfer(0.09).faces("<Z").edges().chamfer(0.045)
    pocket = tube(2.25, -6, -BASE).faces(">Z").edges().fillet(0.06)
    return s.cut(pocket).cut(tube(0.93, -1.5, 0.5))


@lru_cache(None)
def coil(length=LENGTH):
    # Gutekunst D-111, ground ends orthogonal to axis. Approximate transition and clocking.
    # 1 closed turn at either end + 3.5 active. Vary pitch smoothly at both transitions.
    assert 3.94 <= length <= 5.69
    wire = 0.63
    radius = 1.60
    ground = 0.035
    end_pitch = 0.64
    active = (length - 2 * ground - 2 * end_pitch) / 3.5

    def ramp(z):
        w = 0.09
        if z < -w:
            return 0.0
        if z > w:
            return z
        return (z + w) ** 2 / (4 * w)

    def point(t):
        v = t * 2 * math.pi
        rise = end_pitch * t + (active - end_pitch) * (ramp(t - 1) - ramp(t - 4.5))
        return cq.Vector(radius * math.cos(v), radius * math.sin(v), ground + rise)

    path = cq.Edge.makeSpline([point(i / 40) for i in range(221)])
    plane = cq.Plane(origin=point(0), xDir=(1, 0, 0), normal=path.tangentAt(0))
    solid = cq.Workplane(plane).circle(wire / 2).sweep(path, isFrenet=True)
    s = solid.intersect(tube(2.2, 0, length))
    assert s.val().isValid() and len(s.solids().vals()) == 1
    return s


# D061 is relieved behind the original datum. D062 is bored to pass
# over the key. The nominal installed drawing conserves elastomer volume.
RECESS = 1.80
FREE = 2.00

def cushion(installed=True):
    hgt = RECESS if installed else FREE
    mean = (4.95 + 4.125) / 2
    half = (4.95 - 4.125) * FREE / (2*hgt)
    return tube(mean + half, 0, hgt, mean - half)


def modules(buffered=True):
    steel, ring = h.locknut()
    return [
        ("Axle sleeve", h.sleeve(RECESS if buffered else 0), "post", h.g.FACE),
        *([("Axle cushion", cushion(), "tire", h.STOP-RECESS)] if buffered else []),
        ("Axle long drawbar", h.tie(EXTEND), "screw", h.SHAFT_IN),
        ("Axle cap", h.cap(), "post", h.CAP_FACE),
        ("Axle spring", coil(), "screw", SEAT),
        ("Axle cup", cup(), "post", NUT),
        ("Axle locknut", steel, "screw", NUT),
        ("Axle lock ring", ring, "oem", NUT),
    ]


def install(a, u, v, label, buffered=True):
    turn = (X, -90) if v > 0 else ((0, 1, -1), 180)
    for name, p, finish, pos in modules(buffered):
        if getattr(a,'rolling',False) and name=='Axle cup':
            p=cup(4.39)
        a.add(name, p, (u * MOTOR_X, v * pos, 15.15), finish, label, turn)


def mass():
    from wheel_study import estimate

    data = estimate("spring")
    save("spring-inertia.json", data)
    print(data, flush=True)
    save("cushion-inertia.json", estimate("cushion"))


def audit():
    from axle_section import geometry

    SP.mkdir(exist_ok=True, parents=True)
    parts = h.prove(modules())
    result = {
        "pairs": len(parts) * (len(parts) - 1) // 2,
        "section_sha256": geometry(parts, "spring-section.json"),
        "spring_mass_g": 0.1362,
        "spring_solid_mm3": coil().val().Volume(),
        "installed_length_mm": LENGTH,
        "depth_mm": DEPTH,
        "tip_mm": h.END + EXTEND,
        "grip_mm": NUT - h.SHAFT_IN,
        "projection_mm": h.END + EXTEND - NUT - h.NUT,
    }
    a = cq.Assembly(name="Wheel_retention_L")
    for tag, solid in parts.items():
        a.add(solid, name=tag.replace(" ", "_"))
    a.export(str(SP / "Seated-wheel.step"))
    check = cq.importers.importStep(str(SP / "Seated-wheel.step")).val()
    assert check.isValid() and len(check.Solids()) == len(parts)
    for filename, p in [("D059_Cup.step", cup()), ("D060_Drawbar.step", h.tie(EXTEND)), ("D061_Sleeve.step", h.sleeve(RECESS)), ("D062_Cushion.step", cushion(False))]:
        path = SP / filename
        cq.exporters.export(p, str(path))
        s = cq.importers.importStep(str(path)).val()
        assert len(s.Solids()) == 1 and s.isValid() and abs(s.Volume() - p.val().Volume()) < 1e-5
        result[filename] = dict(volume_mm3=s.Volume(), length_mm=s.BoundingBox().zlen)
    # Sweep a Ø1.60 insertion mandrel before nut fit. Test full stroke, wrench and thread phase.
    mandrel = tube(0.80, h.SHAFT_IN, h.END + EXTEND).val()
    for tag, solid in parts.items():
        if tag not in ["Axle long drawbar", "Axle locknut", "Axle lock ring"]:
            assert mandrel.intersect(solid).Volume() < 1.0e-6, tag
    socket = tube(2.50, NUT + 0.05, NUT + 16, 1.65).val()
    for name, p in parts.items():
        assert socket.intersect(p).Volume() < 1.0e-6, name
    out = []
    for x in [0.0, 0.15, LENGTH - DEPTH, LENGTH - DEPTH + 0.02]:
        cap = parts["Axle cap"].translate((0, 0, x))
        common = cap.intersect(parts["Axle cup"]).Volume()
        assert (common > 1.0e-6) == (x > LENGTH - DEPTH + 0.001)
        # Update helix and ground face locations at the measured stop.
        if x <= LENGTH - DEPTH:
            spring = coil(LENGTH - x).val().translate((0, 0, SEAT + x))
            for other in [cap, parts["Axle cup"], parts["Axle long drawbar"]]:
                assert spring.intersect(other).Volume() < 1.0e-6
        out.append(["cap to cup", x, 0, common])
    for name in ("Axle locknut", "Axle lock ring"):
        for turn, extra in [(-0.25, 0), (0, 0), (0.25, 0), (1, 0), (0, h.PITCH / 2)]:
            dz = h.PITCH * turn + extra
            p = parts[name].rotate((0, 0, 0), (0, 0, 1), turn * 360).translate((0, 0, dz))
            common = p.intersect(parts["Axle long drawbar"]).Volume()
            assert (common > 1.0e-6) == bool(extra)
            out.append([name, dz, turn * 360, common])
    table(OUT / "spring-stops.csv", ["pair", "shift_mm", "turn_deg", "interference_mm3"], out)
    result["stops"] = len(out)
    save("spring-cad.json", result)
    print(result)


def assembly():
    import mechanics
    import csv
    import hashlib

    a = mechanics.build(seated=True)
    result = mechanics.inspect(a, seated=True)
    assert not result["clashes"] and result["checked_solids"] == result["parts"]
    print(result, flush=True)
    full = cq.Assembly(name="Titan_V2_L")
    addon = mechanics.Assembly()
    for item in a.items:
        name, p, loc, finish, *_ = item
        full.add(p, name=name.replace(" ", "_"), loc=loc, color=cq.Color(mechanics.C[finish]))
        if name.startswith(("Axle long drawbar", "Axle cup", "Axle spring", "Axle lock", "Axle sleeve", "Axle cushion")):
            addon.items.append(item)
    assert len(addon.items) == 28
    full.export(str(SP / "Titan-V2-I.step"))
    mesh = SP / "spring.bin"
    mechanics.export(addon, target=mesh)
    mapping = {}
    with (ROOT / "sourcing/coverage.csv").open(encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            mapping[r["model_item"]] = r["references"]
    mapping.update({"Axle sleeve": "D061", "Axle cushion": "D062", "Axle long drawbar": "D060", "Axle cup": "D059", "Axle spring": "B71"})
    table(
        SP / "coverage.csv",
        ["item", "instances", "references"],
        [[k, v, mapping[k]] for k, v in sorted(a.names.items())],
    )
    save(
        "spring-build.json",
        dict(
            mesh_sha256=hashlib.sha256(mesh.read_bytes()).hexdigest(),
            supplement=len(addon.items),
            groups=len(a.names),
        ),
    )


if __name__ == "__main__":
    import sys

    if "--assembly" in sys.argv:
        assembly()
    elif "--mesh" in sys.argv:
        audit()
    elif "--mass" in sys.argv:
        mass()
    else:
        mass()
        audit()
        assembly()
