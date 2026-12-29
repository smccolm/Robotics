"""Synthetic switched bridge comparison. Four synchronous motors at rest."""

import sys

import numpy as np

from design import ROOT, OUT, DUTY, PWM, table, save

CASES = ("pack", "fast", "slow", "low")


def emit(mode):
    slow = mode in ("slow", "low")
    period = 1e6 / PWM
    # 5.2 V is the high-side accuracy corner. No negative current through
    # the idealized regulator port. Rsrc represents wiring and output impedance.
    lines = [f"Titan V2 | {mode} | 4 aligned drives, hard disable at 1.325 ms"]
    if mode == "pack":
        lines.extend(["Vpack cell 0 8.4", "Rsrc cell vm 0.147"])
    else:
        v = 3.432 if mode == "low" else 5.2
        lines.append(f"Bsrc 0 vm I=max(0,({v}-v(vm))/0.042)")
    lines.extend(
        [
            "Resr vm bulk 0 0.028",
            "Cbulk bulk 0 940u",
            "Cbypass vm 0 1u",
            f"Vpwm gate 0 pulse(0 3.3 200u 40n 40n {period * DUTY}u {period}u)",
            "Vrun run 0 PWL(0 3.3 1.325m 3.3 1.32504m 0)",
            "Bhi hi 0 V=V(gate)*V(run)/3.3",
            "Brec rec 0 V=V(run)*(1-V(gate)/3.3)" if slow else "Vrec rec 0 0",
            ".model FET sw(Ron=0.18 Roff=100Meg Vt=1.65 Vh=0.05)",
            ".model free D(IS=2e-8 RS=.05 N=1.2 Cjo=40p)",
        ]
    )
    for i in range(4):
        lines.extend(
            [
                f"Sh{i} vm a{i} hi 0 FET",
                f"Sl{i} b{i} 0 {'run' if slow else 'hi'} 0 FET",
                f"Sr{i} a{i} 0 rec 0 FET",
                f"Dh{i} b{i} vm free",
                f"Dl{i} 0 a{i} free",
                f"Rw{i} a{i} c{i} 4.0",
                f"Lw{i} c{i} b{i} 190u",
                f"Cw{i} a{i} b{i} 10n",
            ]
        )
    lines.extend(
        [
            ".options method=gear reltol=0.0005",
            ".control",
            "set wr_singlescale",
            "set wr_vecnames",
            "tran 0.1u 1.6m 0 0.1u",
            f"wrdata exports/vm-{mode}.dat v(vm) v(a0,b0) i(Lw0) v(run)",
            "quit",
            ".endc",
            ".end",
        ]
    )
    (ROOT / "electronics" / f"vm-{mode}.cir").write_text("\n".join(lines) + "\n", encoding="ascii")


def parse():
    result = {}
    # Adaptive samples for extrema. Interpolate only for the shared display axis.
    us = np.arange(11500, 14251) / 10
    cols = [us]
    headers = ["us"]
    for case in CASES:
        a = np.loadtxt(ROOT / "exports" / f"vm-{case}.dat", skiprows=1)
        t, vm, motor, coil, run = a.T
        assert t[-1] >= 0.001599 and np.isfinite(a).all()
        on = (t > 0.0007) & (t < 0.001325)
        off = t >= 0.001325
        stats = dict(
            vm_max_V=vm.max(),
            drive_max_V=motor[on].max(),
            recirculation_min_V=motor[on].min(),
            cutoff_min_V=motor[off].min(),
            peak_coil_A=coil.max(),
            final_coil_mA=abs(coil[-1]) * 1e3,
        )
        result[case] = {k: round(float(v), 5) for k, v in stats.items()}
        cols.extend(np.interp(us, t * 1e6, c) for c in (vm, motor, coil))
        headers.extend(case + u for u in ("_vm_V", "_motor_V", "_coil_A"))
    rows = np.column_stack([*cols, np.interp(us, t * 1e6, run)]).round(5)
    table(OUT / "vm-scope.csv", [*headers, "run_V"], rows)
    print(result)
    save("vm-scope.json", {"metrics": result, "rows": rows.tolist()})


if __name__ == "__main__":
    if "--read" in sys.argv:
        parse()
    else:
        for case in CASES:
            emit(case)
