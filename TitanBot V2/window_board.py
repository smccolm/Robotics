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


def variant(bleed):
    if bleed == "edge":
        return DIR.parent / "edge", "Edge", "AA01"
    if bleed == "loop":
        return DIR.parent / "loop", "Loop", "Z01"
    if bleed == "drain":
        return DIR.parent / "drain", "Drain", "X01"
    if bleed is True:
        return DIR.parent / "bleed", "Bleed", "W01"
    if bleed is False:
        return DIR, "Window", "U01"
    raise ValueError(bleed)


def option(argv):
    if "--edge" in argv:
        return "edge"
    if "--loop" in argv:
        return "loop"
    return "drain" if "--drain" in argv else "--bleed" in argv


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
        + ("GND V33 XO SCL SDA V33" if bleed=="edge" else "GND GND XO SCL SDA V33"),
        "TSSOP28, A5 high, OE and A0 to A4 low" if bleed=="edge" else "TSSOP28, OE and A0 to A5 low",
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
        ("SAMPLE ALLOW NC GND RUN CLR_OK V33 V33" if bleed in ("drain", "loop", "edge") else
         "SAMPLE ALLOW NC GND RUN DELAY V33 V33"),
        "CLK D ~{Q} GND Q ~{CLR} ~{PRE} VCC",
    )
    ti(
        "U5",
        "SN74LVC08A",
        "PWR",
        (75, 15),
        ("P0 RUN PWM0 P1 RUN PWM1 GND PWM2 RUN RIGHT CLR_OK DELAY SAFE V33" if bleed=="edge" else
         "P0 RUN PWM0 P1 RUN PWM1 GND PWM2 RUN P2 CLR_OK DELAY SAFE V33" if bleed in ("drain", "loop", "edge") else
         "P0 RUN PWM0 P1 RUN PWM1 GND PWM2 RUN P2 NC GND GND V33"),
        "1A 1B 1Y 2A 2B 2Y GND 3Y 3B 3A 4Y 4A 4B VCC",
    )
    ti(
        "U6",
        "SN74LVC1G32",
        "DBVR",
        (52, 29),
        "ALLOW DELAY GND REQ V33" if bleed in ("drain", "loop", "edge") else "ALLOW DELAY GND POWER V33",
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
            "C0805C473J5RACTU" if bleed in ("drain", "loop", "edge") else "C0805C333J5RACTU",
            "kemet/C0805C473J5RACTU/2212856" if bleed in ("drain", "loop", "edge") else "kemet/C0805C333J5RACTU/2212599",
            (96, 48),
            "SLEW GND",
            ("47nF" if bleed in ("drain", "loop", "edge") else "33nF") + " 50V X7R 5%, screen U7 rise under load",
        )
        if bleed in ("drain", "loop", "edge"):
            # Separate open-drain outputs. All three gates sense the U7 ON line.
            ti("U8", "SN74LVC3G06", "DCUR", (12, 91),
               "POWER K3 POWER GND K2 POWER K1 V33",
               "1A 3Y 2A GND 2Y 3A 1Y VCC")
            dk("C13", "GRM188R71H104KA93D",
               "murata-electronics/GRM188R71H104KA93D/587143",
               (12, 104), "V33 GND", "100nF at U8")
            # A slow rising rail needs Schmitt inputs before the digital NAND.
            ti("U12", "SN74LVC3G17", "DCUR", (12, 119),
               "D1 OK3 D2 GND OK2 D3 OK1 V33", "1A 3Y 2A GND 2Y 3A 1Y VCC")
            ti("U13", "SN74LVC1G10", "DBVR", (38, 119),
               "OK1 GND OK2 BAD V33 OK3", "A GND B Y VCC C")
            ti("U14", "SN74LVC2G08", "DCUR", (63, 119),
               "BAD DELAY POWER GND SAFE REQ TRIP V33", "1A 1B 2Y GND 2A 2B 1Y VCC")
            ti("U15", "SN74LVC1G74", "DCTR", (88, 119),
               ("TRIP V33 HEALTH GND NC RESET_N V33 V33" if bleed in ("loop","edge")
                else "TRIP V33 SAFE GND NC REQ V33 V33"),
               "CLK D ~{Q} GND Q ~{CLR} ~{PRE} VCC")
            if bleed in ("loop","edge"):
                # Independent outputs keep the off-board driver off the internal SAFE net.
                ti("U16", "SN74LVC2G08", "DCUR", (12,145),
                   "HEALTH RESET_N SEND GND HEALTH RESET_N SAFE V33",
                   "1A 1B 2Y GND 2A 2B 1Y VCC")
                ti("U17","TLV809","K33DBZR",(38,145),
                   "GND RESET_N V33","GND ~{RESET} VDD")
                for i in (18,19):
                    dk("C"+str(i), "GRM188R71H104KA93D",
                       "murata-electronics/GRM188R71H104KA93D/587143",
                       (65+(i-18)*20,145), "V33 GND", f"100nF at U{i-2}")
                dk("R12","RC0603FR-07150RL","yageo/RC0603FR-07150RL/726958",
                   (105,145),"SEND LOOP","150R 1% 0603")
                add("J7","Return source",(130,145),"LOOP")
                TAPS["J7"]="PCA.LOOP"
                if bleed=="edge":
                    # TI 1G58 table 7-1, C=0 makes Y = A AND NOT B.
                    ti("U18","SN74LVC1G58","DBVR",(12,169),
                       "P1 GND P2 RIGHT V33 GND","B GND A Y VCC C")
                    dk("C20","GRM188R71H104KA93D",
                       "murata-electronics/GRM188R71H104KA93D/587143",
                       (38,169),"V33 GND","100nF at U18")
            for j in range(4):
                dk(f"C{j+14}", "GRM188R71H104KA93D",
                   "murata-electronics/GRM188R71H104KA93D/587143",
                   (12+j*25, 131), "V33 GND", f"100nF at U{j+12}")
            for i in range(3):
                dk(f"R{i+9}", "RC0603FR-0710KL", "yageo/RC0603FR-0710KL/729827",
                   (116+i*14, 119), f"D{i+1} GND", "10k 1% sense bias")
                x = 36 + i * 25
                dk(f"U{i+9}", "AQY412S", "panasonic-industry/AQY412S/2125662",
                   (x, 97), f"A{i+1} K{i+1} GND D{i+1}",
                   "SOP4 Form B normally closed PhotoMOS", "A K B1 B2")
                dk(f"R{i+3}", "CRCW120647R0FKEAHP",
                   "vishay-dale/CRCW120647R0FKEAHP/2227609", (x, 89),
                   f"VOUT D{i+1}", "47R 1% 1206 high power. Verify pulse and mounted temperature")
                dk(f"R{i+6}", "RC0603FR-07499RL", "yageo/RC0603FR-07499RL/727266",
                   (x, 105), f"VS A{i+1}", "499R 1% 0603 LED feed")
        else:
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
    dest, name, revision = variant(bleed)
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
                    or ref in ("U5", "U8")
                    and pin[-1] in "AB"
                ):
                    typ = "input"
            if ref == "U17" and i == 2:
                typ = "output"
            if ref == "U16" and pin[-1] in "AB":
                typ = "input"
            if ref == "U8" and pin.endswith("Y"):
                typ = "open_collector"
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
            "U6     Hold REQ until DELAY falls." if bleed in ("drain", "loop", "edge") else "U6     Keep U7 on until DELAY falls.",
            "U7     Do not fit the N variant without discharge.",
            "J4     Pan               J5     Left               J6     Right",
            "",
            "04     VERIFY ON ISOLATED DUMMY LOADS",
            "Scope SAMPLE, ALLOW, RUN, PWM1 and VOUT.",
            "Check startup and falling thresholds at temperature.",
            "U8 drives U9 to U11. Check two open paths." if bleed in ("drain", "loop", "edge") else "R3 to R6 bleed VOUT. Test decay with one open." if bleed else "Measure output decay with actual load capacitance.",
            "No PCB release. Never bridge the emergency cut.",
            *(["", "05     CONTACT SUPERVISION",
               "U12   Sense D1, D2 and D3 with Schmitt inputs.",
               "U13   Assert BAD for any low contact.",
               "U14   DELAY and BAD clock U15.",
               "U15   Hold SAFE low until REQ drops.",
               "U14   Gate POWER with SAFE. U5 clears U4.",
               "C14 to C17 bypass U12 to U15 respectively.",
               "No fault readback on the existing harness."]
              if bleed in ("drain", "loop", "edge") else []),
        ]
    ):
        if msg:
            a.append(
                f'(text "{msg}"(at 291 {38 + y * 7.62:.2f} 0)(effects(font(size 1.55 1.55))(justify left bottom)))'
            )
    if bleed in ("drain", "loop", "edge"):
        a.append('(text "POWER high opens U9 to U11. Each dark contact connects one 47 ohm branch to GND. C13 bypasses U8."(at 24 284 0)(effects(font(size 1.55 1.55))(justify left bottom)))')
    a.append('(sheet_instances(path "/"(page "1"))))')
    sch = "\n".join(a) + "\n"
    if bleed in ("drain", "loop", "edge"):
        sch = sch.replace('(paper "A3")', '(paper "User" 420 355)')
    if bleed in ("loop","edge"):
        sch = (sch.replace("420 355", "420 412")
               .replace("U15   Hold SAFE low until REQ drops.", "U15   Lock until U17 asserts reset.")
               .replace("No fault readback on the existing harness.", "U16   SAFE and SEND require HEALTH and RESET_N.")
               .replace("(sheet_instances", '(text "J7 via W087 to CUT auxiliary contact. Remove its old V33 feed. Return RUN_OK to Permit and GPIO39."(at 24 395 0)(effects(font(size 1.65 1.65))(justify left bottom)))\n(sheet_instances'))
    if bleed=="edge":
        sch=(sch.replace("420 412","420 468").replace("0x40","0x60")
             .replace("V starts pan at 96 and both jaws at 160.", "AA starts pan at 96 and left jaw at 160.")
             .replace("(sheet_instances", '(text "U18 passes P2 only after P1 falls. Hold P2 at 440 to 774. Strap A5 high. Use edge_3v3 only." (at 155 428 0)(effects(font(size 1.6 1.6))(justify left bottom)))\n(sheet_instances'))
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
    dest, _, _ = variant(bleed)
    dest.mkdir(exist_ok=True)
    circuit(bleed)
    sheet(bleed)
    table(dest / "parts.csv", "ref part supplier source specification".split(), ITEMS)
    points = json.loads((OUT / "harness.json").read_text())["terminals"]
    if bleed in ("loop","edge"):
        from window_layout import Layout, WORLD
        pad = Layout(bleed).pads["J7.1"]
        points["PCA.LOOP"] = dict(net=pad.net, point=[round(WORLD[0]+pad.x,4),
                                  round(WORLD[1]-pad.y,4),59.57])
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

    w = option(sys.argv)
    generate(w)
    window_layout.generate(w)
