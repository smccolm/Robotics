"""Power distribution and PWM edge transients. Run netlists in ngspice 44+."""

import numpy as np

from design import DUTY, OUT, PWM, ROOT, save, table

ELEC = ROOT / "electronics"


def write(case, cap, wire):
    # Worst aligned channels. Fast decay: diode bridge returns winding energy
    # to VM in the off interval. Use zero back EMF for a startup edge study.
    period = 1e6 / PWM
    net = [
        f"Titan V2 | {case} | four simultaneously switched inductive loads",
        "Vpack cell 0 7.4",
        "Rcell cell fuse 0.105",
        f"Rloom fuse lead {wire}",
        "Lloom lead vm 1.3u",
        "Resr vm bulk 0.028",
        f"Cbulk bulk 0 {cap}u",
        "Cbypass vm 0 1u",
        "Ilogic vm 0 PWL(0 0.38 2m 0.38 2.005m 1.55 4m 1.55 4.005m 0.38 7m 0.38)",
        f"Vpwm gate 0 pulse(0 3.3 200u 40n 40n {period * DUTY}u {period}u)",
        "Vrun run 0 PWL(0 3.3 4.93m 3.3 4.9301m 0)",
        "Bctrl pwm 0 V=V(gate)*V(run)/3.3",
        ".model FET sw(Ron=0.18 Roff=100Meg Vt=1.65 Vh=0.05)",
        ".model free D(IS=2e-8 RS=.05 N=1.2 Cjo=40p)",
    ]
    for i in range(4):
        net.extend(
            [
                f"Sh{i} vm a{i} pwm 0 FET",
                f"Sl{i} b{i} 0 pwm 0 FET",
                f"Dh{i} b{i} vm free",
                f"Dl{i} 0 a{i} free",
                f"Rw{i} a{i} c{i} 4.0",
                f"Lw{i} c{i} b{i} 190u",
                f"Cw{i} a{i} b{i} 10n",
            ]
        )
    # Separate echo conversion and I2C pull-up/R-C rise demonstration.
    net.extend(
        [
            "Vecho echo5 0 PULSE(0 5 1m 40n 40n 1.2m 10m)",
            "R9 echo5 echo3 10k",
            "R5 echo3 0 15k",
            "Cpin echo3 0 25p",
            "V33 logic 0 3.3",
            "R7 logic sda 3300",
            "Cbus sda 0 140p",
            "Sdata sda 0 gate 0 FET",
            ".options method=gear reltol=0.0005",
            ".control",
            "set wr_singlescale",
            "set wr_vecnames",
            "tran 0.25u 6m 0 0.25u",
            f"wrdata exports/{case}.dat v(vm) v(pwm) i(Lw0) i(Lloom) v(echo3) v(sda) v(run)",
            "quit",
            ".endc",
            ".end",
        ]
    )
    (ELEC / f"{case}.cir").write_text("\n".join(net) + "\n", encoding="ascii")


def circuits():
    (ROOT / "exports").mkdir(exist_ok=True)
    write("unbuffered", 22, 0.11)
    write("buffered", 940, 0.042)


def report():
    results = {}
    for case in ("unbuffered", "buffered"):
        a = np.loadtxt(ROOT / "exports" / f"{case}.dat", skiprows=1)
        assert a[-1, 0] > 0.00599 and np.isfinite(a).all()
        t, vm, pwm, coil, source, echo, sda, run = a.T
        # Measure one rising edge between 30% and 70%.
        start = np.where(np.diff((pwm > 1.65).astype(int)) < 0)[0][10]

        def rising(v):
            j = start + int(np.flatnonzero(sda[start:] > v)[0])
            return np.interp(v, sda[j - 1 : j + 1], t[j - 1 : j + 1])

        tr = (rising(2.31) - rising(0.99)) * 1e9
        metrics = dict(
            min_bus=vm.min(),
            peak_bus=vm.max(),
            peak_coil=coil.max(),
            peak_source=source.max(),
            max_echo=echo.max(),
            rise_ns=tr,
            stop_tail_ma=1000 * max(abs(coil[t > 0.0053])),
        )
        results[case] = {k: round(float(v), 5) for k, v in metrics.items()}
        if case == "buffered":
            axis = np.arange(0, 0.006, 1e-6)
            data = np.column_stack([axis * 1e6] + [np.interp(axis, t, x) for x in a.T[1:]]).round(6)
            table(
                OUT / "scope.csv",
                ["us", "VM_V", "PWM_V", "FL_A", "source_A", "echo_V", "SDA_V", "enable_V"],
                data,
            )
            save("scope.json", {"rows": data[1950:2301].tolist(), "stop": data[4700:5051].tolist()})
    save("spice.json", results)
    print(results)


if __name__ == "__main__":
    import sys

    report() if "--read" in sys.argv else circuits()
