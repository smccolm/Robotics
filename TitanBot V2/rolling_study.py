"""Paired load, geometry and controller comparisons. No field probability claim."""

import math
from collections import Counter
from design import OUT, save, table
from journal_study import rows, vm, PROOF
from journal_drag import start, N, critical
from journal_loads import reference
import mecanum as g


def alignment(dx, dy, theta, hand, i):
    """Rigid displacement of blind bore relative to stationary tapped axis.
    Project the two limiting bore stations normal to the fixed pin line.
    Max norm on a straight segment is attained at an endpoint.
    """
    t = math.radians(40 * i)
    ux = dx * math.cos(t) + dy * math.sin(t)
    uy = dy * math.cos(t) - dx * math.sin(t)

    def offset(s):
        x, y = hand * s / math.sqrt(2), 24.8
        a = ux + x * (math.cos(theta) - 1) - y * math.sin(theta)
        b = uy + x * math.sin(theta) + y * (math.cos(theta) - 1)
        return math.hypot(a / math.sqrt(2), b)

    return max(offset(s) for s in (-16.45, -14.10, -13.98))


def fixture():
    records = []
    for case, dx, dy, yaw in (
        ("datum", 0, 0, 0),
        ("shift", 0.04, 0, 0),
        ("clock", 0, 0, 0.10),
        ("paired", 0.003, 0.002, 0.01),
    ):
        angle = math.radians(yaw)
        # Upper bounds, including the effects of rotation at outer radii.
        shift = math.hypot(dx, dy)
        assert shift < 0.12 and shift + 2 * 18.70 * abs(math.sin(angle / 2)) < 0.10
        for name, h in zip(g.LABELS, g.HAND):
            for i in range(9):
                e = alignment(dx, dy, angle, h, i)
                records.append(
                    [
                        case,
                        name,
                        i + 1,
                        dx,
                        dy,
                        yaw,
                        round(e * 1000, 6),
                        int(e <= 0.020),
                        int(e <= 0.010),
                        int(e <= 0.024),
                        int(e <= 0.012),
                    ]
                )
    table(
        OUT / "journal-register.csv",
        "case wheel station dx_mm dy_mm yaw_deg offset_um N03 N04 O03 O06".split(),
        records,
    )
    return {
        s: dict(
            max_um=max(p[6] for p in records if p[0] == s),
            N04_slots=sum(p[-3] for p in records if p[0] == s),
            O06_slots=sum(p[-1] for p in records if p[0] == s),
        )
        for s in sorted({r[0] for r in records})
    }


def assess(batch):
    def metric(op, k):
        return op(float(r[k]) for r in batch)

    return dict(
        n=len(batch),
        passed=sum(r["status"] == "ok" for r in batch),
        status=dict(Counter(q["status"] for q in batch)),
        low={
            k: metric(min, k)
            for k in ("forward_m", "strafe_m", "yaw_rad", "servo_V", "pack_V")
        },
        high={
            k: metric(max, k)
            for k in (
                "peak_coil_A",
                "peak_pack_A",
                "drag_Nmm",
                "radial_N",
                "thrust_N",
                "end_screen_N",
            )
        },
    )


def report():
    series = {}
    chart = [[int(r["seed"]), float(r["strafe_m"]) * 1000] for r in reference("broad")]
    for name in (
        "journal-sliding",
        "journal-bearing",
        "journal-thick",
        "rolling-drive",
        "rolling-stress",
    ):
        batch = rows(name)
        beams = (
            ("broad", "narrow")
            if name in ("journal-bearing", "rolling-drive", "rolling-stress")
            else ("broad",)
        )
        assert len(batch) == N * len(beams)
        for i, b in enumerate(beams):
            a = batch[i * N : (i + 1) * N]
            assert [int(r["seed"]) for r in a] == list(range(start, start + N))
            assert all(r["beam"] == b and float(r["dt_ms"]) == 1 for r in a)
            series[name + "-" + b] = assess(a)
        for i, r in enumerate(batch[:N]):
            chart[i].append(round(1000 * float(r["strafe_m"]), 4))
    refine = rows("rolling-refine")
    assert [
        (int(r["seed"]), r["case"], r["beam"], float(r["dt_ms"]), 10) for r in refine
    ] == critical()
    for dt in (0.5, 0.25):
        series[str(dt) + "ms"] = assess([r for r in refine if float(r["dt_ms"]) == dt])
    all_o = refine + rows("rolling-drive") + rows("rolling-stress")
    highest = assess(all_o)["high"]
    # Bound the transverse seat reaction for two separate radial loads.
    # Sum the absolute influence coefficients rather than assuming cancellation.
    a, b, c = (16.45 + 13.98) / 2, (14.42 + 13.98) / 2, 12.65
    load = highest["end_screen_N"]
    ra, rb = load * 2 * b / (a + b), load * 2 * a / (a + b)
    moment = max((a - c) * ra, (b - c) * rb)
    # The short neck is outside the idealised support. Report the shank only.
    # Include the highest drag plus a separate 2 N mm viscous torque allowance.
    d = 1.990
    stress = vm(moment, highest["thrust_N"], max(ra, rb), highest["drag_Nmm"] + 2, d)
    screen = dict(
        end_N=load,
        reference_N=50,
        blind_N=ra,
        entry_N=rb,
        moment_Nmm=moment,
        shaft_MPa=stress,
        shaft_proof_ratio=PROOF / stress,
        entry_MPa=rb / ((14.42 - 13.98) * d),
        land_MPa=highest["thrust_N"] / (math.pi * (1.30**2 - 1.10**2)),
    )
    rows_out = []
    for key, r in series.items():
        rows_out.append(
            [key, r["passed"], r["n"], *r["low"].values(), *r["high"].values()]
        )
    table(
        OUT / "journal-comparison.csv",
        ["series", "passed", "n", *r["low"], *r["high"]],
        rows_out,
    )
    table(
        OUT / "journal-strafe.csv",
        "seed datum_mm sliding_mm bearing_mm thick_mm revised_mm revised_thick_mm".split(),
        chart,
    )
    save(
        "journal-motion.json",
        dict(
            series=series,
            chart=chart,
            screen=screen,
            alignment=fixture(),
            fine_failures=[q for q in refine if q["status"] != "ok"],
            field_evidence=False,
        ),
    )
    print(rows_out, screen)


if __name__ == "__main__":
    report()
