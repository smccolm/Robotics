"""N • locally referenced, hot-cut harness model for a 10 ms mission sample."""

from functools import lru_cache
from itertools import product
import json
import numpy as np
import harness_check as h
from design import OUT, table
from protocol import WAIT, READY, OPENING

LSB = 0.00125
# The screening allowance includes quantization. Endpoints here use 49 mV/mA
# before rounding, leaving 1 mV/mA for conversion and numeric rounding.
ERROR = 0.049


def ocv(soc):
    # Same per-cell interpolation as power.py, balanced pair only.
    return float(
        np.interp(soc, [0, 0.08, 0.2, 0.5, 0.8, 1], [6.1, 6.84, 7.16, 7.44, 7.96, 8.4])
    )


# Effective source resistance at BAT, plus each loaded external switch.
# Y includes 100 mOhm for the pack plus 5 mOhm for the net W001/2/3/14 and
# connector change before the first tap. See series_leads.qualify.
PAIR = (.050, .004)
TRIPLE = (.105, .010)


@lru_cache(maxsize=12)
def responses(window=False, bleed=False, source=PAIR):
    data = json.loads(h.SOURCE.read_text())
    edges = h.passive(data, h.matrix(data), 1.0, *source, False, h.N_PATH)
    if window:
        from window_copper import branches

        # Replace B08's seven internal bonds. Preserve all external leads,
        # including the parallel logic return through the permit board.
        keep = [e for e in edges if not (
            (e[0] == "PCA.GND" and e[1] == "PCA.RET") or
            (e[0] in ("PCA.VS", "PCA.RET") and e[1].startswith("CH"))
        )]
        assert len(edges)-len(keep)==7
        edges = keep + list(branches(bleed))
    for k in "LMS":
        edges.extend([(k + ".3", k + ".4", 0.002, 0), (k + ".5", k + ".4", 0.014, 0)])
    idx, A, rhs = h.stamp(edges)
    # Columns: unit battery, 3 input currents, logic, traction, pan, right, left.
    b = np.zeros((len(A), 13 if bleed else 9))
    b[:, 0] = rhs

    def sink(i, p, n, f=1.0):
        b[idx[p], i] -= f
        b[idx[n], i] += f

    for i, k in enumerate("LMS", 1):
        sink(i, k + ".2", k + ".3")
    for p, n, f in h.LOGIC:
        sink(4, p, n, f)
    for k in ("DRVL", "DRVR"):
        sink(5, k + ".VIN", k + ".PG", 0.5)
    for i, k in enumerate(("PAN", "JAW_R", "JAW_L"), 6):
        sink(i, k + ".VS", k + ".GND")
    if bleed in ("drain","loop","edge"):
        for i in range(3):
            sink(9+i, f"R{i+3}.1", f"U{i+9}.3")
        # The X01 LED branches tap VS upstream of U7. Lump their small
        # board drop separately into the LED current acceptance test.
        sink(12, "PCA.VS", "PCA.RET")
    elif bleed:
        for i in range(4):
            sink(9+i, f"R{i+3}.1", f"R{i+3}.2")
    x = np.linalg.solve(A, b)
    assert np.max(abs(A @ x - b)) < 1.0e-8

    def row(p, n):
        return x[idx[p]] - x[idx[n]]

    return np.stack(
        [
            *(row(k + ".2", k + ".3") for k in "LMS"),
            row("INA.OUT", "INA.GND"),
            row("J2.21", "J2.22"),
            row("CAM.V5", "CAM.GND"),
            *(row(k + ".VS", k + ".GND") for k in ("PAN", "JAW_R", "JAW_L")),
        ]
    )


def sample(v, logic, vm, branches, eff=0.90, servo=5.0, drive=3.3, eta_vm=0.86, *, window=False, bleed=(), opto=None, source=PAIR, loop=False):
    if opto is not None:
        if not window or len(bleed) != 3 or opto < 0:
            raise ValueError("X01 needs three discharge currents and an LED supply current")
        bleed = (*bleed, opto)
    if bleed and (not window or len(bleed) != 4):
        raise ValueError("W01 needs all four bleed port currents")
    if loop and opto is None:
        raise ValueError("Z01 requires monitored contacts")
    a = responses(window, ("edge" if loop=="edge" else "loop" if loop else "drain") if opto is not None else bool(bleed), source)
    w = np.array([logic * 5 / eff, vm * drive / eta_vm, (sum(branches) + sum(bleed)) * servo / eff])
    u = np.array([v, 0.0, 0.0, 0.0, logic, vm, *branches, *bleed])
    # Vout sources each shift an isolated positive rail. Returns and the
    # measured bus voltage are solved directly, including parallel paths.
    fixed = a[:, 0] * v + a[:, 4:] @ u[4:]
    z = a[:3, 1:4]
    vin = fixed[:3]
    for _ in range(9):
        u[1:4] = w / np.maximum(4.0, vin)
        vin = fixed[:3] + z @ u[1:4]
    if np.max(abs(w - u[1:4] * np.maximum(4.0, vin))) > 1e-6:
        raise ArithmeticError("constant-power residual")
    y = fixed[3:] + a[3:, 1:4] @ u[1:4]
    return (
        float(y[0]),
        float(sum(u[1:4])),
        float(min(y[3:]) + servo),
        float(min(y[1:3]) + 5.0),
        *map(float, vin),
    )


def quantize(x):
    return round(x / LSB) * LSB


def update(r, vm):
    supply = r.drive_supply
    # Fitted motor module controls its own cap and terminal loop. Use the
    # solved M input on the next tick, without adding the motor loop twice.
    if r.tool:
        b = r.tool.branches
    elif getattr(r,"gate",None) is not None and r.gate.current is None:
        b = (0.,0.,0.)
    elif r.armed and r.ctrl.jaw_phase not in (WAIT, READY):
        # Manual drive has no payload contact solver. Bound motion current
        # with the upper jaw loads used by the grasp model.
        pan = 0.28 if abs(r.axes[3]-r.out[4]) > 0.02 else 0.08
        jaw = 0.585 if abs(r.axes[4]-r.out[5]) > 0.01 else 0.055
        b = (0.0, 0.585, 0.585) if r.ctrl.jaw_phase == OPENING else (pan, jaw, jaw)
    else:
        b = (0.,0.,0.)
    # Integrate the initial C*V charge over one host step. C is in uF
    # and the open-loop 750 us startup finishes before any admitted pulse.
    # Equal thirds approximate a distributed load on the three headers.
    if getattr(r,"gate",None) is not None and r.gate.charge:
        b = tuple(x+r.gate.charge/3 for x in b)
    # Upper bound the added draw at the source setpoint on each W01 tap.
    # Include a full step on either transition. The passive decay itself
    # consumes energy stored downstream, with the source disconnected.
    bleed = r.gate.bleed_A if getattr(r,"gate",None) is not None else ()
    opto = getattr(getattr(r, "gate", None), "led_A", None)
    load = sum(b) + sum(bleed) + (opto or 0.0)
    triple = getattr(supply,"three_series",False)
    source_v = ocv(r.soc)*(1.5 if triple else 1)
    load5 = (0.90 if r.fan else 0.69) + getattr(supply, "extra_logic_A", 0.0)
    switch = {}
    if getattr(r,"compact",False):
        from compact_bus import solve, LEAK, PACK
        from ag_profile import LOCAL_LEAK
        if r.gate.power:
            b=tuple(x+LOCAL_LEAK for x in b)
            load+=3*LOCAL_LEAK
        pack_r=getattr(supply,"pack_R",PACK)
        af = solve(source_v,load5,vm,b,bleed,opto,drive=supply.setpoint,
                   eta_vm=supply.eff,servo=supply.servo_setting,logic_v=r.gate.p.logic_v,
                   reservoir_A=LEAK,pack=pack_r,mj1=getattr(supply,"mj1",False))
        load += af["reservoir_A"]
        v, i = af["bus"], af["pack_A"]
        vs,logic = min(af["servos"]),min(af["logic"])
        vl, supply.vin, servo_in = af["inputs"]
        # Battery terminal power excludes cell/PCM heating. The measured bus
        # is farther downstream, past the fuse, switch, leads and monitor.
        terminal = source_v - pack_r*i
        switch = dict(ocv_V=source_v, terminal_V=terminal, terminal_W=terminal*i,
                      pack_A=i, bus_V=v, vm_A=vm, logic_A=load5,
                      act_A=af["act_A"], source_loss_W=af["source_loss_W"],
                      return_mV=af["return_mV"], pack_drop_V=source_v-v,
                      servos_V=af["servos"], logic_nodes_V=af["logic"],
                      reservoir_V=af["reservoir_V"], aa_input_V=af["aa_input_V"])
    else:
        v, i, vs, logic, vl, supply.vin, servo_in = sample(
            source_v,load5,vm,b,drive=supply.setpoint,eta_vm=supply.eff,
            servo=getattr(supply, "servo_setting", 5.0),
            window=getattr(supply, "window_board", False),
            bleed=bleed, opto=opto, source=TRIPLE if triple else PAIR,
            loop="edge" if getattr(getattr(r,"gate",None),"paired_jaws",False) else getattr(getattr(r,"gate",None),"loop",False),
        )
    r.volts, r.amps = quantize(v), quantize(i)
    if r.tool:
        r.tool.rail = vs
        r.tool.min_rail = min(r.tool.min_rail, vs)
    r.low = min(r.low, v)
    r.max_a = max(r.max_a, i)
    r.soc = max(0.0, r.soc - i * 0.010 / (getattr(supply,"capacity_Ah",2.9) * 3600))
    servo_margin = servo_in - max(6.0, 5.75 + 0.16 * load + max(0, getattr(supply, "servo_setting", 5.0)-5.0))
    margin = min(vl - 6.0, supply.vin - 4.5, servo_margin)
    r.power_sample = dict(servo_V=vs, logic_V=logic, servo_input_V=servo_in,
                          servo_margin_V=servo_margin, servo_A=load, margin_V=margin,
                          contact_solver=bool(r.tool), **switch)
    supply.minima = [
        min(x, y) for x, y in zip(supply.minima, (v, vs, logic, margin), strict=True)
    ]


def sweep():
    data = json.loads(h.SOURCE.read_text())
    wires = h.matrix(data)
    rows = []
    for v, eff, setpoint, j in product(
        (7.4, 7.6, 8.4), (0.85, 0.90, 0.95), (4.98, 5.0, 5.02), range(4)
    ):
        b = [1.0] * 3 if j == 3 else [1.5 if i == j else 0.75 for i in range(3)]
        t = h.dc(
            data,
            wires,
            v,
            2.3,
            3.0,
            1.5,
            revision="N",
            efficiency=eff,
            servo_v=setpoint,
            split=[i / 3 for i in b],
        )
        y = sample(v, 1.5, 2.3, b, eff, setpoint)
        expected = [
            t["shunt_V"],
            t["pack_A"],
            t["servo_min"],
            min(t["esp"], t["cam"]),
            t["logic_in"],
            t["drive_in"],
            t["servo_in"],
        ]
        assert max(abs(x - z) for x, z in zip(y, expected, strict=True)) < 0.000006
        for dv, di in product((-ERROR, ERROR), repeat=2):
            sensed = {"shunt_V": quantize(y[0] + dv), "pack_A": quantize(y[1] + di)}
            ms, state = h.pulse_test(sensed, metered=True)
            rows.append(
                [
                    v,
                    eff,
                    setpoint,
                    *b,
                    t["servo_margin"],
                    t["servo_min"],
                    t["shunt_V"],
                    t["pack_A"],
                    dv,
                    di,
                    round(sensed["shunt_V"], 5),
                    round(sensed["pack_A"], 5),
                    ms,
                    state,
                ]
            )
    table(
        OUT / "meter-corners.csv",
        "ocv efficiency setpoint pan_A right_A left_A margin_V low_servo_V local_V pack_A bias_V bias_A sensed_V sensed_A disable_ms state".split(),
        rows,
    )
    from collections import Counter

    print(Counter((r[0], r[-2], r[-1]) for r in rows))


def summary():
    import csv
    from design import save

    def read(name):
        with (OUT / (name + ".csv")).open() as f:
            return list(csv.DictReader(f))

    corners = read("meter-corners")
    peak = [r for r in corners if r["ocv"] == "7.6"]
    mission = read("keyed-broad") + read("keyed-narrow")
    damping = read("keyed-damping")
    failed = {r["seed"] for r in damping if r["zeta"] == "0.05" and r["pass"] == "0"}
    result = dict(
        low_damping_fail=len(failed),
        blocked=sum(r["ocv"] == "7.4" and r["state"] == "3" for r in corners),
        pulse=sum(r["disable_ms"] == "200" for r in peak),
        margin=min(float(r["margin_V"]) for r in peak),
        terminal=min(float(r["low_servo_V"]) for r in peak),
        servo_V=min(float(r["min_servo_V"]) for r in mission),
        monitor_V=min(float(r["min_monitor_V"]) for r in mission),
        peak_A=max(float(r["peak_pack_A"]) for r in mission),
        strafe_mm=min(float(r["strafe_m"]) * 1000 for r in mission),
        sweep=[],
    )
    for v in np.linspace(6.8, 8.4, 161):
        local, current, _, _, _, _, source = sample(v, 1.5, 2.3, (1.0, 1.0, 1.0))
        result["sweep"].append(
            [round(float(z), 6) for z in (v, current, local, source, source - 6.23)]
        )
    save("meter-report.json", result)


if __name__ == "__main__":
    sweep()
    summary()
