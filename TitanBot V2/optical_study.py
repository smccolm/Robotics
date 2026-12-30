"""Compare the released and corrected shutter, simulate a collector and verify feedback."""

import csv
import math
import sys
from xml.etree import ElementTree
import numpy as np
from scipy.stats import beta
from sexpdata import loads, Symbol

import axle as g
from design import OUT, ROOT, table, save
from optics import APERTURE, PITCH, VCC, IC, R, RISE, FALL, Encoder

DIR = ROOT / "electronics/encoder"


def electrical():
    # Compare actual KiCad exported schematic nets against board pads and the harness.
    nets = ElementTree.parse(OUT / "Encoder.xml").findall(".//nets/net")
    sch = {
        (n.get("ref"), n.get("pin")): net.get("name").lstrip("/")
        for net in nets
        for n in net.findall("node")
    }
    board = loads((DIR / "Encoder.kicad_pcb").read_text())

    def seq(p, name):
        return [a for a in p if isinstance(a, list) and a[0] == Symbol(name)]

    pcb = {}
    for fp in seq(board, "footprint"):
        ref = seq(fp, "fp_text")[0][2]
        for pad in seq(fp, "pad"):
            if pad[1]:
                pcb[ref, pad[1]] = seq(pad, "net")[0][2]
    assert (
        pcb
        == sch
        == {
            (ref, str(i)): n
            for ref, (_, pins) in g.PARTS.items()
            for i, (n, *_) in enumerate(pins, 1)
        }
    )
    # DBV top view, TI figure 4-1. Independent of circuit generator.
    assert [pcb["U1", str(i + 1)] for i in range(6)] == ["QA", "GND", "QB", "B", "V33", "A"]
    exported = ElementTree.parse(OUT / "Encoder.xml").findall(".//components/comp")
    values = {c.get("ref"): c.findtext("value") for c in exported}
    assert values == {k: v[0] for k, v in g.PARTS.items()}
    assert values["R2"] == values["R4"] == f"{R // 1000}k"
    assert "Found 0 DRC violations" in (OUT / "encoder-drc.txt").read_text()
    assert "Errors 0  Warnings 0" in (OUT / "encoder-erc.txt").read_text()
    with (DIR.parent / "harness.csv").open() as f:
        h = {int(i): net for j, i, net, *_ in list(csv.reader(f))[1:] if j == "J2"}
    assert [[h[n] for n in g.DEST[end]] for end in ("F", "R")] == [
        ["ENC_FR", "GND", "V33", "ENC_FL"],
        ["ENC_RL", "GND", "V33", "ENC_RR"],
    ]
    return dict(pads=len(pcb), nets=len(nets), erc=0, drc=0)


def illumination(angle, radius=g.READ_RADIUS, disk=g.DISK, width=g.SLOT):
    phase = (angle + PITCH / 2) % PITCH - PITCH / 2
    distance = np.abs(radius * np.sin(phase))
    return np.where(
        radius >= disk,
        1.0,
        np.where(
            radius * np.cos(phase) < g.ROOT_RADIUS,
            0.0,
            np.clip(0.5 + (width / 2 - distance) / APERTURE, 0, 1),
        ),
    )


def circuit():
    # 180 rpm. Starts with opaque material at the middle of the optical axis.
    t = np.linspace(0, 0.05, 1001)
    light = illumination(6 * math.pi * t + PITCH / 2)
    pwl = "\n".join(f"+ {x:.7f} {y:.7f}" for x, y in zip(t, light))
    # Parallel probes share the beam and LED current, not the collector loads.
    probes = []
    names = []
    for name, res, ua, window in [
        ("old", 47000, 30, 1.15),
        ("bright", R, 30, g.WINDOW),
        ("excess", R, 50, g.WINDOW),
        ("blind", R, 80, g.WINDOW),
    ]:
        names.extend([f"v({name})", f"v(io{name})"])
        probes.append(f"""R{name} V33 {name} {res}
C{name} {name} 0 80p
B{name} {name} 0 I=100n+min(max(0,(v({name})-.30)/200),{ua}u+{IC * window / g.WINDOW}*v(filtered)*i(Vsense)/.02)
S{name} V33 y{name} {name} 0 schmitt
Rb{name} y{name} 0 1k
E{name} out{name} 0 y{name} 0 1
Ro{name} out{name} io{name} 40
Cl{name} io{name} 0 150p
Rd{name} io{name} 0 45k""")
    extra = "\n".join(probes)
    (DIR / "encoder.cir").write_text(
        f"""TitanBot V2, one optical fork, behavioural edge model
V33 V33 0 {VCC}
R1 V33 led 100
D1 led dummy ir
.model ir D(Is=1.8p N=2)
Vbeam beam 0 PWL(
{pwl}
+ )
* 15us 10-90 proxy optical dynamics. Unknown delay vs IF, VCE and temperature.
Rdelay beam filtered 1k
Cdelay filtered 0 6.83n
R2 V33 QA {R}
Cpar QA 0 80p
Bdet QA 0 I=100n+min(max(0,(v(QA)-.30)/200),{IC}*v(filtered)*i(Vsense)/.02)
Vsense dummy 0 0
* Non-inverting Schmitt with explicit hysteresis, plus output and line loading.
Sgate V33 Y QA 0 schmitt
.model schmitt SW(Ron=.01 Roff=1T Vt={(RISE + FALL) / 2} Vh={(RISE - FALL) / 2:.3f})
Rbias Y 0 1k
Ebuf out 0 Y 0 1
Rout out gpio 40
Cline gpio 0 150p
Rdown gpio 0 45k
{extra}
.control
set wr_singlescale
set wr_vecnames
tran 2u 50m 0 2u
wrdata exports/encoder.dat v(beam) v(QA) v(gpio) i(Vsense) {" ".join(names)}
quit
.endc
.end
""",
        encoding="ascii",
    )


def pulses():
    raw = np.loadtxt(ROOT / "exports/encoder.dat", skiprows=1)
    t, beam, collector, gpio, current = raw[:, :5].T
    edges = t[1:][np.diff((gpio > 1.65).astype(int)) > 0]
    assert len(edges) == 3 and np.allclose(np.diff(edges), 1 / 60, atol=5e-6)
    live = Encoder()
    live.advance(PITCH / 2)
    live.count = 0
    predicted = []
    for ti in t:
        live.advance(PITCH / 2 + ti * 6 * math.pi)
        if live.count > len(predicted):
            predicted.append(ti)
    deviation = float(np.max(abs(edges - predicted)) * 1e6)
    assert deviation < 250
    step = np.linspace(0, 0.05, 1001)
    rows = (
        np.stack([step * 1e3, *[np.interp(step, t, ch) for ch in (beam, collector, gpio)]], axis=1)
        .round(6)
        .tolist()
    )
    table(OUT / "encoder-scope.csv", ["ms", "transmission", "collector_V", "gpio_V"], rows)
    ambient = {}
    columns = ["ms"]
    light = [step * 1000]
    for i, name in enumerate(["E_30", "F_30", "F_50", "F_80"]):
        qa, io = raw[:, 5 + i * 2 : 7 + i * 2].T
        ambient[name] = dict(
            high=round(float(qa.max()), 5),
            low=round(float(qa.min()), 5),
            edges=int(np.count_nonzero(np.diff((io > 1.65).astype(int)) > 0)),
            margin=bool(qa.max() > 2.4 and qa.min() < 0.7),
        )
        columns.extend([name + "_V", name + "_GPIO"])
        light.extend([np.interp(step, t, x) for x in (qa, io)])
    traces = np.stack(light, axis=1).round(6).tolist()
    table(OUT / "encoder-light.csv", columns, traces)
    return dict(
        ambient=ambient,
        light=traces,
        rows=rows,
        edges_ms=(edges * 1e3).round(5).tolist(),
        error_us=round(deviation, 2),
        IF_mA=round(float(np.mean(current)) * 1000, 3),
        low_V=round(float(collector.min()), 4),
        high_V=round(float(collector.max()), 4),
    )


def motion():
    from rig import Rig
    from regulated import Supply

    summary = {}
    for name in ["original", "revised", "lead_open"]:
        r = Rig()
        r.drive_supply = Supply(5, "installed")
        if name == "original":
            r.encoders = [Encoder(10.30, 9.60) for _ in range(4)]
        if name == "lead_open":
            r.encoder_mask = 14
        r.arm()
        r.axes[0] = 1
        for _ in range(100):
            r.step()
            if not r.armed:
                break
        summary[name] = dict(
            ticks=r.ticks.tolist(),
            ms=r.now,
            state=r.state()["trip"],
            distance_mm=round(float(r.pose()[0] * 1000), 3),
        )
    assert [r["state"] for r in summary.values()] == ["stall", "armed", "stall"]
    return summary


def tolerance(holdout=False):
    """Frozen E reproduction for the two historic cohorts, 47k and a 1.15 mm window."""
    rng = np.random.default_rng(730294 if holdout else 9608)
    with (OUT / ("axle-acm.csv" if holdout else "acm-fit.csv")).open() as f:
        prior = [row for row in csv.DictReader(f) if row["process"] == "finished"]
    results = {}
    records = []
    n = len(prior)
    previous = np.array([int(row["passed"]) for row in prior], bool)

    sample = optical_inputs(n, rng)
    (
        location,
        stack,
        tip,
        centre,
        bottom,
        disk,
        axial,
        v,
        pull_error,
        current,
        stray,
        placement,
        transmission_loss,
    ) = sample
    for mode in ("loose", "gauged", "broad", "first", "masked", "narrow", "sunlight"):
        masked = mode in ("first", "masked", "narrow", "sunlight")
        pull = (47000 if masked else 10000) * (1 + pull_error)
        # A fixture sets the physical tip against the real shaft. This removes
        # common offsets in the sensor body, plate and mounting stack.
        err = location - stack - tip if mode == "loose" else location * 0.25
        axis = g.AXIS + err + centre
        clearance = g.FLOOR + err + tip - bottom - disk
        overlap = disk - axis
        # Uniform radial optical footprint. Do not infer this from the window height.
        half = 1.8 if mode == "broad" or (masked and mode != "narrow") else 0.40
        leak = np.clip(0.5 - overlap / (2 * half), 0, 1)
        transmission = 1 - np.clip(0.5 - (axis - g.ROOT_RADIUS - 0.27) / (2 * half), 0, 1)
        dark = 1e-7
        if masked:
            # Foils sit at the slot floor. Integrate the overlap of the
            # 3.6 mm strip, two aligned apertures and the opaque annulus.
            at = 1.65 if mode == "first" else 1.90
            far = clearance + disk - at + placement + 1.15 / 2
            near = far - 1.15
            top = np.minimum(far, axis + half)
            low = np.maximum(near, axis - half)
            leak = np.maximum(0, top - np.maximum(low, disk)) / (2 * half)
            transmission = np.maximum(0, top - np.maximum(low, g.ROOT_RADIUS + 0.27)) / (2 * half)
            dark = 30e-6 if mode == "sunlight" else stray
            transmission *= transmission_loss
        opened = np.maximum(0.4, v - current * transmission * pull)
        blocked = np.maximum(0.4, v - (current * leak + dark) * pull)
        margin = np.minimum(0.80 - opened, blocked - 2.30)
        mech = np.minimum(clearance, axial - (0.15 if masked else 0))
        if masked:
            # Reject inward foil tip fouling the R4 boss.
            mech = np.minimum(mech, clearance + disk - g.MASK_LENGTH - 4)
        valid = (mech > 0.10) & (margin > 0.10)
        accepted = valid.all(axis=1)
        k = int(np.sum(accepted & previous))
        results[mode] = dict(
            n=n,
            passed=int(accepted.sum()),
            combined=k,
            lower=float(beta.ppf(0.05, k, n - k + 1)) if k else 0.0,
            clearance_fail=int((mech <= 0.10).any(axis=1).sum()),
            contrast_fail=int((margin <= 0.1).any(axis=1).sum()),
        )
        for i, row in enumerate(prior):
            records.append(
                [
                    row["seed"],
                    mode,
                    int(previous[i]),
                    round(mech[i].min(), 5),
                    round(overlap[i].min(), 5),
                    round(margin[i].min(), 5),
                    int(accepted[i]),
                    int(accepted[i] and previous[i]),
                ]
            )
    table(
        OUT / ("axle-fit.csv" if holdout else "encoder-fit.csv"),
        [
            "seed",
            "route",
            "prior",
            "min_clearance_mm",
            "min_overlap_mm",
            "min_margin_V",
            "four_forks",
            "combined",
        ],
        records,
    )
    return results


def optical_inputs(n, rng, *, parts=None):
    def spread(a):
        return rng.uniform(-a, a, (n, 4))

    # Uniform assumptions, same random draw across each process comparison.
    location = spread(0.30) + spread(0.15) + spread(0.10)  # assembly shift, axle and runout
    stack = spread(0.08) + spread(0.16) + spread(0.06)  # bracket, FR4 and spacer
    tip = spread(0.30)
    centre = spread(0.2)
    bottom = spread(0.30)
    disk = g.DISK + spread(0.03)
    axial = 1.1 + spread(0.1) + spread(0.2) + spread(0.25) + spread(0.15)
    v = 3.3 + spread(0.15)
    vf = 1.275 + spread(0.225)
    resistance = 100 + spread(1)
    emitter = (v - vf) / resistance
    pull_error = spread(0.01)
    # 0.5 mA at IF=20 mA and VCE=5 V. Include a high-gain and a weak channel.
    current = (0.00125 + spread(0.00075)) * (emitter / 0.02) * (0.9 + spread(0.1))
    if parts is not None:
        # A sorted fork carries its own LED and detector between stations.
        parts.update(vf=vf, resistance=resistance, at20=current * (0.02 / emitter))
    stray = 2.55e-6 + spread(2.45e-6)
    placement = spread(0.08)
    transmission_loss = 0.825 + spread(0.125)
    return (
        location,
        stack,
        tip,
        centre,
        bottom,
        disk,
        axial,
        v,
        pull_error,
        current,
        stray,
        placement,
        transmission_loss,
    )


def run():
    report = dict(
        board=electrical(),
        motion=motion(),
        fit=tolerance(),
        holdout=tolerance(True),
        read_radius=round(g.READ_RADIUS, 3),
        radius=round(g.AXIS, 3),
        overlap=round(g.DISK - g.AXIS, 3),
        gap=round(g.FLOOR - g.DISK, 3),
        **pulses(),
    )
    with (OUT / "axle-fit.csv").open() as f:
        rows = list(csv.DictReader(f))
    tests = {
        k: [int(r["combined"]) for r in rows if r["route"] == k]
        for k in ("first", "masked", "narrow", "sunlight")
    }
    report["trials"] = [
        [int(r["seed"]), int(r["prior"]), *[v[i] for v in tests.values()]]
        for i, r in enumerate(rows[: len(tests["first"])])
    ]
    save("encoder.json", report)
    print({k: v for k, v in report.items() if k not in ("rows", "trials", "light")})


if __name__ == "__main__":
    run() if "--read" in sys.argv else circuit()
