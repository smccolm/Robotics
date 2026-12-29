"""Tool-change sweeps, alternate Uno tray and screw checks in CAD coordinates."""

import math

import cadquery as cq

from design import MOUNTS, save, table
from mechanics import OUT, build, ring, slab
from thread import insert, screw

UNO = [(-26.7, 19.5), (-26.7, -8.5), (23.55, -24.75), (25.55, 24)]


def legacy():
    # Replacement for the control carrier. Boss diameters are coupon
    # dimensions. Install actual inserts only after a pull-out test.
    adapter = slab(94, 72, 3, MOUNTS, r=3)
    for x, y in UNO:
        adapter = adapter.union(ring(4.3, 6.5, 2.3).translate((x, y, 3)))
    for x in [-38, 38]:
        adapter = adapter.cut(slab(7, 33, 5, r=3).translate((x, 0, -1)))
    pcb = slab(68.6, 53.4, 1.6, UNO, dia=3.25)
    kit = cq.Assembly(name="Uno_reference")

    def part(name, obj, col):
        kit.add(obj.val(), name=name, color=cq.Color(col))

    part("Tray", adapter, "orange")
    part("Uno_fit_gauge", pcb.translate((0, 0, 9.5)), "green")
    part("Shield_envelope", slab(68.6, 53.4, 14).translate((0, 0, 23.3)), "blue")
    part("USB_B", slab(17, 12, 11).translate((-32, 12, 11.1)), "gray")
    for i, (x, y) in enumerate(UNO):
        part(f"Insert_{i}", insert().translate((x, y, 4.5)), "gold")
        part(f"M3x6_{i}", screw(6).rotate((0, 0, 0), (0, 0, 1), 72).translate((x, y, 5.1)), "gray")
    for i, (x, y) in enumerate(MOUNTS):
        part(f"M3x8_{i}", screw(8).translate((x, y, -5)), "gray")
    kit.export(str(OUT / "Uno-stack.step"))
    cq.exporters.export(adapter, str(OUT / "Uno-tray.step"))
    cq.exporters.export(adapter, str(OUT / "Uno-tray.stl"))
    # A print fixture for three nominal pilot diameters. Vendor-dependent.
    coupon = slab(44, 16, 8, r=2)
    for x, d in zip([-14, 0, 14], [4.05, 4.20, 4.35]):
        coupon = coupon.cut(ring(d / 2, 7).translate((x, 0, 2)))
    cq.exporters.export(coupon, str(OUT / "insert-coupon.stl"))


def screen(a):
    moving = {"left", "right", "camera", "latch"}
    check = []
    fixed = []
    for name, obj, loc, _, layer, _ in a.items:
        if layer == "fasteners":
            length = int(name.split("x")[1].split()[0])
            obj = ring(2.75, 3).translate((0, 0, length)).val()
        if "pillar" in name.lower() or name.startswith(("ACM column", "Tool column")):
            b = obj.BoundingBox()
            obj = ring(round(b.xlen / 2, 2), round(b.zlen, 2)).val()
        s = obj.moved(loc)
        if layer in moving:
            check.append((layer, name, s))
        elif not name.startswith(("Pack 2S", "Sled", "Foam", "End cushion")):
            fixed.append((name, s, s.BoundingBox()))
    fails = []

    def test(tag, name, s, others):
        b = s.BoundingBox()
        for label, t, c in others:
            if any(
                min(getattr(b, k + "max"), getattr(c, k + "max"))
                - max(getattr(b, k + "min"), getattr(c, k + "min"))
                < 1e-5
                for k in "xyz"
            ):
                continue
            if s.intersect(t).Volume() > 0.001:
                fails.append([tag, name, label])

    # Off-vehicle ACM service. Remove the post screws, disconnect the
    # leads, remove B63/B64 and lift D050. Check the full continuous
    # +X envelope, including stops, as the slide clears both guides.
    mounted = [
        entry
        for entry in fixed
        if entry[0].startswith(
            (
                "ACM plate",
                "BLE rail",
                "Blower",
                "Impeller",
                "M4 ",
                "M4x",
                "Outlet loft",
                "2G4",
                "UFL mast",
            )
        )
    ]
    test("slide", "D032 bottom", slab(66, 25, 2).translate((-69, -27, 72)).val(), mounted)
    test(
        "slide", "D032 stops plus B13", slab(66, 13.6, 2.2).translate((-69, -27, 74)).val(), mounted
    )
    # Test the socket driver above each screw and nut driver below the loose tray.
    from acm import FASTEN

    for x, y in FASTEN:
        test("slide", "M2 hex tool", ring(1.5, 20).translate((x, y, 80.2)).val(), mounted)
        test("slide", "M2 nut tool", ring(4, 18).translate((x, y, 49.4)).val(), mounted)
    # Battery and keeper withdrawal along separate axes. Includes a
    # conservative solid cuboid with square corners and no holes.
    test("egress", "pack + sled", slab(50, 194, 24.5).translate((0, -59.5, 3)).val(), fixed)
    gate = slab(50, 45, 21).translate((0, -60.25, 3)).val()
    for x in [-19, 19]:
        test("egress", "clip", slab(5, 36, 0.4).translate((x, -55.7, 24.30)).val(), fixed)
        test("egress", "pin", ring(1.5, 75).translate((x, -40.25, -48)).val(), fixed)
        test("egress", "button", ring(4, 48).translate((x, -40.25, -48)).val(), fixed)
    test("egress", "keeper", gate, fixed)
    # z envelopes separate the pan head and gripper, so their sweeps are independent.
    for i in range(49):
        moving_now = []
        for group, name, shape in check:
            if group == "latch":
                continue
            if group == "camera":
                x, y, deg = 106, 0, -36 + i * 1.5
            else:
                side = 1 if group == "left" else -1
                x, y, deg = 116, side * 22, -side * (-10 + 23 * i / 48)
            pos = shape.rotate((x, y, 0), (x, y, 1), deg)
            test(i, name, pos, fixed)
            test(i, name, pos, [p for g, p in moving_now if g != group])
            moving_now.append((group, (name, pos, pos.BoundingBox())))
    return fails


def joints():
    # Static load screen, no torque recommendation. Conservative single-shear
    # and stripped-thread areas with explicit assumed allowables in MPa.
    tensile = math.pi / 4 * (3 - 0.9382 * 0.5) ** 2
    out = []
    for name, load, length in [
        ("mast", 1.95 * 9.81 * 4 / 2, 4.4),
        ("tool", 0.35 * 9.81 * 4 * 91 / 34, 5),
        ("clamp", 0.15 / 0.025, 5),
    ]:
        strip = 0.5 * math.pi * 2.46 * length
        out.append(
            [
                name,
                round(load, 3),
                length,
                round(load / tensile, 3),
                round(load / strip, 3),
                round(min(tensile * 90, strip * 35) / load, 2),
            ]
        )
    table(
        OUT / "joint-loads.csv",
        ["group", "N", "engaged_mm", "axial_MPa", "thread_shear_MPa", "static_factor"],
        out,
    )
    return min(row[-1] for row in out)


def run():
    legacy()
    a = build()
    failures = screen(a)
    # One exemplar per tap family and bolt direction, including top grip offset.
    pairs = []
    for key, shape, loc, _, _, _ in a.items:
        if key not in ("Pillar40 1", "Logic pillar14 1", "Permit pillar15 1"):
            continue
        pillar = shape.moved(loc)
        px, py, _ = loc.toTuple()[0]
        for name, bolt, where, _, layer, _ in a.items:
            if layer == "fasteners" and where.toTuple()[0][:2] == (px, py):
                # Actual helical shapes. Bounding boxes just filter other joints.
                if (
                    where.toTuple()[0][2] < pillar.BoundingBox().zmin - 0.1
                    or where.toTuple()[0][2] > pillar.BoundingBox().zmax + 0.1
                ):
                    continue
                common = pillar.intersect(bolt.moved(where)).Volume()
                pairs.append([key, name, round(common, 6)])
    report = dict(
        motion_samples=49,
        slide_egress_mm=34,
        jaw_range_deg=[-10, 13],
        intersections=failures,
        thread_common_mm3=pairs,
        min_static_factor=joints(),
        battery_egress_mm=119,
        carrier_replacement="Uno-stack.step",
    )
    save("service.json", report)
    print(report, flush=True)
    assert not failures and len(pairs) == 6 and all(p[-1] < 1e-4 for p in pairs)


if __name__ == "__main__":
    run()
