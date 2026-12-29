"""Permissive logic model from the actual KiCad netlist. Low-voltage signal analysis only."""

import sys
from itertools import product
from xml.etree import ElementTree as ET

import numpy as np

from design import OUT, ROOT, save, table
from permit import DIR, GATES


def wiring():
    xml = ET.parse(OUT / "Permit.xml")
    pins = {}
    for net in xml.findall("nets/net"):
        for pad in net.findall("node"):
            key = pad.get("ref"), int(pad.get("pin"))
            assert key not in pins
            pins[key] = net.get("name").lstrip("/")
    assert len(pins) == 32
    values = {part.get("ref"): part.findtext("value") for part in xml.findall("components/comp")}
    assert values["U1"] == "SN74AHCT00N"
    assert [pins["U1", i] for i in (7, 14)] == ["GND", "V5"]
    assert [pins["J1", i] for i in range(1, 7)] == ["GND", "V33", "V5", "SERVO_OE", "ENABLE", "RUN_OK"]
    assert [pins["J2", i] for i in range(1, 5)] == ["SLEEP", "GND", "GND", "PWM_OE"]
    return pins, values


def logic(pins):
    table_rows = []
    for en, run, oe in product([0, 1], repeat=3):
        nets = dict(ENABLE=en, RUN_OK=run, SERVO_OE=oe)
        for _ in range(4):
            for a, b, y in GATES:
                x1, x2, out = [pins["U1", i] for i in [a, b, y]]
                if x1 in nets and x2 in nets:
                    nets[out] = int(not (nets[x1] and nets[x2]))
        assert nets["SLEEP"] == (en and run)
        assert nets["PWM_OE"] == (oe or not (en and run))
        table_rows.append([en, run, oe, nets["SLEEP"], nets["PWM_OE"]])
    table(OUT / "permit-truth.csv", ["enable", "run_ok", "servo_oe", "sleep_pin", "pca_oe"], table_rows)
    return table_rows


def write():
    pins, values = wiring()
    logic(pins)
    net = [
        "Titan V2 hardware permit bench | AHCT threshold model with loaded outputs",
        "* 5V and 3.3V logic valid. Deliberate stuck request during interlock open.",
        "* Contact transition and return at 2/3 ms. Release ENABLE via open wire at 4 ms.",
        "* At 5 ms interrupt only the enable line near the motor pair.",
        "Vlogic V5 0 5",
        "V3 V33 0 3.3",
        "Vvm vm 0 8.55",
        "Ven cmd 0 PWL(0 0 .9999m 0 1m 3.3 2.7499m 3.3 2.75m 0 3.4999m 0 3.5m 3.3)",
        "Voe cmdOE 0 PWL(0 3.3 1.2999m 3.3 1.3m 0 2.7499m 0 2.75m 3.3 3.5999m 3.3 3.6m 0)",
        "Vcontact sw 0 PWL(0 0 .4999m 0 .5m 3.3 1.9999m 3.3 2m 0 2.9999m 0 3m 3.3)",
        "Vwire wire 0 PWL(0 3.3 3.9999m 3.3 4m 0 4.4999m 0 4.5m 3.3)",
        "Vopen link 0 PWL(0 3.3 4.9999m 3.3 5m 0)",
        ".model contact sw(Ron=1 Roff=1G Vt=1.6 Vh=.05)",
        "Srun RUN_OK V33 sw 0 contact",
        "Sen ENABLE cmd wire 0 contact",
        "Ro SERVO_OE cmdOE 30",
        "Cin1 ENABLE 0 130p",
        "Cin2 RUN_OK 0 150p",
        "Cin3 SERVO_OE 0 150p",
        "Sconnect SLEEP remote link 0 contact",
        "Ch remote 0 240p",
        "Rhigh1 vm remote 44.65k",
        "Rhigh2 vm remote 44.65k",
        "Rdown1 remote 0 1818",
        "Rdown2 remote 0 1818",
        "Roe PWM_OE V5 10k",
        "Cp PWM_OE 0 200p",
    ]

    def pad(ref, i):
        name = pins[ref, i]
        return "0" if name == "GND" else name

    for ref in ["R1", "R2", "R3", "C1"]:
        net.append(f"{ref} {pad(ref, 1)} {pad(ref, 2)} {values[ref]}")
    for j, (a, b, y) in enumerate(GATES):
        # Static low and high headroom, output and line charging are behavioral.
        out = pad("U1", y)
        net.extend(
            [
                f"B{j} logic{j} 0 V=0.15+4.35*(1-(V({pad('U1', a)})>1.5)*(V({pad('U1', b)})>1.5))",
                f"Rgate{j} logic{j} {out} 42",
                f"Cgate{j} {out} 0 32p",
            ]
        )
    net.extend(
        [
            ".control",
            "set wr_singlescale",
            "set wr_vecnames",
            "tran .2u 5.5m 0 .2u",
            "wrdata exports/permit.dat v(ENABLE) v(RUN_OK) v(SERVO_OE) v(SLEEP) v(remote) v(PWM_OE)",
            "quit",
            ".endc",
            ".end",
        ]
    )
    (DIR / "permit.cir").write_text("\n".join(net) + "\n", encoding="ascii")


def read():
    pins, _ = wiring()
    truth = logic(pins)
    data = np.loadtxt(ROOT / "exports/permit.dat", skiprows=1)
    assert np.isfinite(data).all() and data[-1, 0] >= 0.005499
    t = data[:, 0] * 1e6

    def at(us, col):
        return float(np.interp(us, t, data[:, col]))

    # AHCT load per pair at worst logic supply. Two independent driver-end
    # pulldowns are essential. Open-circuit test keeps VM powered.
    corners = []
    for vm, pu, pd in product([6.4, 8.55], [44650, 49350], [1782, 1818]):
        open_v = vm * pd / (pu + pd)
        load_ma = 1000 * 2 * 5.25 / pd + 1000 * 2 * 5.25 / 500000
        # Include two AHCT input leakage allowances in microamps.
        load_ma += 0.002
        assert open_v < 0.5 and load_ma < 8.0
        corners.append([vm, pu, pd, open_v, load_ma])
    table(
        OUT / "permit-corners.csv",
        ["VM_V", "pullup_ohm", "pulldown_ohm", "open_V", "upper_source_mA"],
        corners,
    )
    samples = []
    for label, us, motor, servo in [
        ("reset", 100, 0, 0),
        ("run only", 750, 0, 0),
        ("drive", 1100, 1, 0),
        ("both", 1600, 1, 1),
        ("open contact", 2030, 0, 0),
        ("contact restored", 3230, 0, 0),
        ("deliberate enable", 3800, 1, 1),
        ("open enable", 4050, 0, 0),
        ("enable restored", 4660, 1, 1),
        ("open sleep", 5200, 0, 1),
    ]:
        v = at(us, 5)
        oe = at(us, 6)
        assert (v >= 2.5 if motor else v <= 0.5) and (oe < 0.9 if servo else oe > 2.6), (label, v, oe)
        samples.append([label, us, motor, servo, round(v, 4), round(oe, 4)])

    def delay(start, col, thresh, rising):
        vals = data[:, col]
        ix = np.flatnonzero(
            (t >= start - 0.05) & (t < start + 30) & ((vals >= thresh) if rising else (vals <= thresh))
        )
        assert len(ix)
        return round(float(t[ix[0]] - start + 0.05), 4)

    results = dict(
        truth=truth,
        samples=samples,
        opencircuit_max_V=round(max(x[3] for x in corners), 4),
        drive_max_mA=round(max(x[4] for x in corners), 4),
        contact_sleep_us=delay(2000, 5, 0.5, False),
        contact_oe_us=delay(2000, 6, 2.6, True),
        enable_open_us=delay(4000, 5, 0.5, False),
        remote_open_us=delay(5000, 5, 0.5, False),
    )
    axis = np.arange(0, 5500.5, 0.5)
    wave = np.column_stack([axis] + [np.interp(axis, t, col) for col in data.T[1:]]).round(5)
    table(
        OUT / "permit-scope.csv",
        ["us", "enable", "run_ok", "servo_oe", "sleep_local", "sleep_remote", "pca_oe"],
        wave,
    )
    # Keep a low-density overview and raw edge samples separately.
    results["overview"] = wave[::10].tolist()
    results["edges"] = [
        np.column_stack([t[m], data[m, 1:]]).round(6).tolist()
        for m in [(t > k - 3) & (t < k + 15) for k in (2000, 4000, 5000)]
    ]
    print({k: v for k, v in results.items() if k not in ("overview", "edges", "truth", "samples")})
    save("permit.json", results)


if __name__ == "__main__":
    if "--read" in sys.argv:
        read()
    else:
        write()
