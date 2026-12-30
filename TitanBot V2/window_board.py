"""TB-U01 schematic and harness delta, separate from the installed B08."""

import json
from xml.etree import ElementTree as ET

from sexpdata import Symbol, loads, dumps
from design import ROOT, OUT, table
from pcb import uid

DIR = ROOT / "electronics/window"
PARTS = {}
ITEMS = []
TAPS = {}


def add(ref, name, at, signals, pins="", supplier="", link="", note=""):
    nets = signals.split()
    labels = (
        pins.split() if pins else (nets if ref.startswith("J") else ["~"] * len(nets))
    )
    assert len(nets) == len(labels)
    PARTS[ref] = (name, at, list(zip(nets, labels)))
    if supplier:
        ITEMS.append([ref, name, supplier, link, note])


def ti(ref, part, suffix, at, signals, labels):
    pn = part + suffix
    add(
        ref,
        pn,
        at,
        signals,
        labels,
        "Texas Instruments",
        "https://www.ti.com/product/" + part + "/part-details/" + pn,
        suffix,
    )


def dk(ref, part, page, at, signals, note, pins=""):
    add(
        ref,
        part,
        at,
        signals,
        pins,
        "DigiKey",
        "https://www.digikey.com/en/products/detail/" + page,
        note,
    )


def circuit(bleed=False):
    PARTS.clear()
    ITEMS.clear()
    TAPS.clear()
    add("J1", "Host lands", (12, 15), "GND PWM_OE SCL SDA V33")
    add("J2", "Bias land", (12, 29), "PWM_OE")
    dk(
        "J3",
        "5442248",
        "phoenix-contact/5442248/4390268",
        (12, 37),
        "VS GND",
        "3.5 mm horizontal",
    )
    TAPS.update(
        J1="PCA.GND PCA.PWM_OE PCA.SCL PCA.SDA PCA.V33",
        J2="R_OE.2",
        J3="PCA.VS PCA.RET",
    )
    for i in range(3):
        ref = f"J{i + 4}"
        dk(
            ref,
            "TSW-103-07-G-S",
            "samtec-inc/TSW-103-07-G-S/1101324",
            (96, 15 + 10 * i),
            f"PWM{i} VOUT GND",
            "2.54 mm single row",
        )
        TAPS[ref] = " ".join(f"CH{i}.{j}" for j in range(3))
    dk(
        "U1",
        "PCA9685PW,118",
        "nxp-usa-inc/PCA9685PW-118/2034325",
        (29, 15),
        "GND " * 5
        + "P0 P1 P2 SAMPLE NC NC NC NC GND "
        + "NC " * 8
        + "GND GND XO SCL SDA V33",
        "TSSOP28, OE and A0 to A5 low",
        "A0 A1 A2 A3 A4 "
        + " ".join("LED" + str(i) for i in range(8))
        + " VSS "
        + " ".join("LED" + str(i) for i in range(8, 16))
        + " OE A5 EXTCLK SCL SDA VDD",
    )
    dk(
        "Y1",
        "ASFL1-24.576MHZ-EC-T",
        "abracon-llc/ASFL1-24-576MHZ-EC-T/687864",
        (29, 49),
        "V33 GND XO V33",
        "24.576 MHz 3.3 V",
        "EN GND OUT VDD",
    )
    ti(
        "U2",
        "SN74LVC1G14",
        "DBVR",
        (12, 49),
        "NC PWM_OE GND ALLOW V33",
        "NC A GND Y VCC",
    )
    ti("U3", "SN74LVC1G17", "DBVR", (52, 49), "NC RC GND DELAY V33", "NC A GND Y VCC")
    ti(
        "U4",
        "SN74LVC1G74",
        "DCTR",
        (52, 15),
        "SAMPLE ALLOW NC GND RUN DELAY V33 V33",
        "CLK D ~{Q} GND Q ~{CLR} ~{PRE} VCC",
    )
    ti(
        "U5",
        "SN74LVC08A",
        "PWR",
        (75, 15),
        "P0 RUN PWM0 P1 RUN PWM1 GND PWM2 RUN P2 NC GND GND V33",
        "1A 1B 1Y 2A 2B 2Y GND 3Y 3B 3A 4Y 4A 4B VCC",
    )
    ti(
        "U6",
        "SN74LVC1G32",
        "DBVR",
        (52, 29),
        "ALLOW DELAY GND POWER V33",
        "A B GND Y VCC",
    )
    ti(
        "U7",
        "TPS22990",
        "DMLR",
        (75, 35),
        "SLEW NC VS VS POWER GND GND VOUT VOUT VOUT VS",
        "CT NC VIN VBIAS ON GND PG OUT OUT OUT EP",
    )
    dk(
        "R1",
        "RC0603FR-0724K9L",
        "yageo/RC0603FR-0724K9L/727080",
        (29, 59),
        "ALLOW RC",
        "24.9k 1%",
    )
    dk(
        "R2",
        "RC0603FR-0710KL",
        "yageo/RC0603FR-0710KL/729827",
        (52, 39),
        "POWER GND",
        "10k 1%",
    )
    for i, (x, y, net) in enumerate(
        [(52, 59, "RC"), (75, 57, "VS"), (96, 57, "VOUT")], 1
    ):
        dk(
            "C" + str(i),
            "GRM31CR71H105KA61L",
            "murata-electronics/GRM31CR71H105KA61L/965950",
            (x, y),
            net + " GND",
            "1uF 50V X7R, screen C1 effective 0.90..1.10uF",
        )
    if bleed:
        dk(
            "C4",
            "C0805C333J5RACTU",
            "kemet/C0805C333J5RACTU/2212599",
            (96, 48),
            "SLEW GND",
            "33nF 50V X7R 5%, screen U7 rise under load",
        )
        for i in range(4):
            dk(
                f"R{i+3}",
                "RC1206FR-07240RL",
                "yageo/RC1206FR-07240RL/731660",
                (12 + i*22, 91),
                "VOUT GND",
                "240R 1% 1206 250mW, check mounted temperature",
            )
    else:
        dk(
            "C4",
            "C0805C103J5GACTU",
            "kemet/C0805C103J5GACTU/2211711",
            (96, 48),
            "SLEW GND",
            "10nF 50V C0G",
        )
    for i, target in enumerate(("U1", "U2", "U3", "U4", "U5", "U6", "Y1", "U7")):
        dk(
            "C" + str(i + 5),
            "GRM188R71H104KA93D",
            "murata-electronics/GRM188R71H104KA93D/587143",
            (12 + i % 4 * 22, 65 + i // 4 * 6),
            ("V33" if i < 7 else "VS") + " GND",
            "100nF at " + target,
        )


def sheet(bleed=False):
    dest = DIR.parent / "bleed" if bleed else DIR
    name = "Bleed" if bleed else "Window"
    revision = "W01" if bleed else "U01"
    # 1.27 mm grid. A3 plot at actual component pin numbers. Local labels
    # terminate at pin ends. Exported connectivity is checked independently.
    doc = uid(name)
    a = [
        f'(kicad_sch (version 20231120)(generator "eeschema")(uuid "{doc}")(paper "A3")(title_block(title "Frame permit and switched servo supply")(rev "{revision}")(company "TitanBot V2   |   Schematic review"))(lib_symbols'
    ]
    instances = []

    def prop(key, value, x, y):
        return (
            f'(property "{key}" "{value}"(at {x} {y} 0)(effects(font(size 1.27 1.27))))'
        )

    for ref, (part, (cx, cy), rows) in PARTS.items():
        n = len(rows)
        x, y = round(cx * 2.54, 3), round(cy * 2.54, 3)
        single = ref[0] == "J"
        count = n if single else (n + 1) // 2
        wide = 30.48 if n > 2 else 17.78
        height = 5.08 * (count - 1) + 2.54
        sym = f"TB:{ref}"
        value = (
            part
            if ref[0] not in "RC"
            else next(r[-1].split()[0] for r in ITEMS if r[0] == ref)
        )
        a.extend(
            [
                f'(symbol "{sym}"(pin_names(offset 0.8))(in_bom yes)(on_board yes)',
                prop("Reference", ref, 10, 7.62),
                prop("Value", value, 10, 5.08),
                f'(property "Footprint" "TB:{ref}" (at 0 0 0)(effects(font(size 1 1))(hide yes)))',
                f'(symbol "{ref}_0_1"(rectangle(start 2.54 1.27)(end {wide - 2.54} {1.27 - height})(stroke(width 0.254)(type default))(fill(type background))))',
                f'(symbol "{ref}_1_1"',
            ]
        )
        instances.extend(
            [
                f'(symbol(lib_id "{sym}")(at {x} {y} 0)(unit 1)(in_bom yes)(on_board yes)(uuid "{uid("win" + ref)}")',
                prop("Reference", ref, x + 10, y - 7.62),
                prop("Value", value, x + 10, y - 5.08),
                f'(property "Footprint" "TB:{ref}" (at {x} {y} 0)(effects(font(size 1 1))(hide yes)))',
            ]
        )
        labels = []
        for i, (net, pin) in enumerate(rows, 1):
            right = i > count
            dx = wide if right else 0
            dy = (n - i if right else i - 1) * 5.08
            angle = 180 if right else 0
            typ = "passive"
            if ref.startswith(("U", "Y")):
                if (
                    pin in ("Q", "~{Q}", "Y", "OUT", "1Y", "2Y", "3Y", "4Y")
                    and ref != "U7"
                    or pin.startswith("LED")
                ):
                    typ = "output"
                elif (
                    pin
                    in (
                        "A",
                        "B",
                        "D",
                        "CLK",
                        "~{CLR}",
                        "~{PRE}",
                        "EXTCLK",
                        "OE",
                        "ON",
                        "EN",
                    )
                    or ref == "U5"
                    and pin[-1] in "AB"
                ):
                    typ = "input"
            a.append(
                f'(pin {typ} line(at {dx} {-dy:.3f} {angle})(length 2.54)(name "{pin}"(effects(font(size 1 1))))(number "{i}"(effects(font(size .9 .9)))))'
            )
            instances.append(f'(pin "{i}"(uuid "{uid("win" + ref + "." + str(i))}"))')
            point = f"{x + dx:.3f} {y + dy:.3f}"
            if net == "NC":
                labels.append(
                    f'(no_connect(at {point})(uuid "{uid("nc" + ref + "." + str(i))}"))'
                )
            else:
                labels.append(
                    f'(label "{net}"(at {point} {180 - angle})(effects(font(size 1.1 1.1))(justify {"left" if right else "right"} bottom)))'
                )
        a.append("))")
        instances.append(
            f'(instances(project "{name}"(path "/{doc}"(reference "{ref}")(unit 1)))))'
        )
        instances.extend(labels)
    a.extend([")", *instances])
    for y, msg in [
        (
            15,
            f"TITANBOT V2   /   TB-{revision}    Servo frame gate and power disconnect     |     Schematic review only",
        ),
        (
            22,
            "J1.2 and J2.1 share the existing 10k pull-up to V5 on R_OE. Never connect VS to VOUT outside U7.",
        ),
        (
            203,
            "C5 through C10 at U1 to U6 respectively. C11 at Y1. C12 at U7 VBIAS. U7 exposed pad is VIN.",
        ),
        (
            210,
            f"Fit {revision} in place of B08 only. SAMPLE on LED3 is reserved. Retain the independent upstream actuator disconnect.",
        ),
    ]:
        a.append(
            f'(text "{msg}"(at 24 {y} 0)(effects(font(size 1.7 1.7))(justify left bottom)))'
        )
    for y, msg in enumerate(
        [
            "01     LOGIC      /      3.3 V",
            "U1     0x40, LED0 to LED2 drive P0 to P2.",
            "Y1     24.576 MHz reference, divide by 120.",
            "U2     Invert the active-high 5 V inhibit.",
            "",
            "02     FRAME PERMIT",
            "U4     Sample ALLOW at count 32.",
            "U5     Pass complete pulses when RUN is high.",
            "         V starts pan at 96 and both jaws at 160." if bleed else "         Pan, left, right start at 96, 160, 224.",
            "U3     Independent RC clear if SAMPLE stalls.",
            "",
            "03     POWER      /      5 V",
            "J3     Pin 1 from S.5. Pin 2 returns to S.4.",
            "U6     Keep U7 on until DELAY falls.",
            "U7     Do not fit the N variant without discharge.",
            "J4     Pan               J5     Left               J6     Right",
            "",
            "04     VERIFY ON ISOLATED DUMMY LOADS",
            "Scope SAMPLE, ALLOW, RUN, PWM1 and VOUT.",
            "Check startup and falling thresholds at temperature.",
            "R3 to R6 bleed VOUT. Test decay with one open." if bleed else "Measure output decay with actual load capacitance.",
            "No PCB release. Never bridge the emergency cut.",
        ]
    ):
        if msg:
            a.append(
                f'(text "{msg}"(at 291 {38 + y * 7.62:.2f} 0)(effects(font(size 1.55 1.55))(justify left bottom)))'
            )
    a.append('(sheet_instances(path "/"(page "1"))))')
    sch = "\n".join(a) + "\n"
    (dest / f"{name}.kicad_sch").write_text(sch, encoding="utf8")
    syms = next(row for row in loads(sch)[1:] if row[0] == Symbol("lib_symbols"))[1:]
    for sym in syms:
        sym[1] = sym[1].split(":")[1]
    (dest / "TB.kicad_sym").write_text(
        dumps(
            [
                Symbol("kicad_symbol_lib"),
                loads("(version 20231120)"),
                loads('(generator "kicad_symbol_editor")'),
                *syms,
            ]
        )
        + "\n"
    )
    (dest / "sym-lib-table").write_text(
        '(sym_lib_table (version 7)(lib(name "TB")(type "KiCad")(uri "${KIPRJMOD}/TB.kicad_sym")(options "")(descr "TB-U01")))\n'.replace("U01", revision)
    )


def generate(bleed=False):
    dest = DIR.parent / "bleed" if bleed else DIR
    dest.mkdir(exist_ok=True)
    circuit(bleed)
    sheet(bleed)
    table(dest / "parts.csv", "ref part supplier source specification".split(), ITEMS)
    points = json.loads((OUT / "harness.json").read_text())["terminals"]
    mapping = []
    for ref, keys in TAPS.items():
        for i, key in enumerate(keys.split(), 1):
            t = points[key]
            net = PARTS[ref][2][i - 1][0]
            assert net == (
                "VOUT" if key.startswith("CH") and key.endswith(".1") else t["net"]
            )
            mapping.append([ref, i, key, t["net"], net, *t["point"]])
    table(
        dest / "ports.csv",
        "ref pin endpoint old_net new_net X_mm Y_mm Z_mm".split(),
        mapping,
    )


def check(path=OUT / "Window.xml", bleed=False):
    circuit(bleed)
    tree = ET.parse(path)
    xml = {
        (p.get("ref"), int(p.get("pin"))): net.get("name").lstrip("/")
        for net in tree.findall("./nets/net")
        for p in net.findall("node")
    }
    for ref, (_, _, rows) in PARTS.items():
        for i, (net, _) in enumerate(rows, 1):
            value = xml.get((ref, i), "")
            if net == "NC":
                assert not value or value.startswith("unconnected"), (ref, i, value)
            else:
                assert value == net, (ref, i, net, value)
    return xml


if __name__ == "__main__":
    import sys
    import window_layout

    w = "--bleed" in sys.argv
    generate(w)
    window_layout.generate(w)
