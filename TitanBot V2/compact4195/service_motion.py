"""4195 fixture choreography. Coordinates in mm. Order is removal, playback reversible."""
import re
from collections import defaultdict

CORNERS = ("FL", "FR", "RL", "RR")
PROBES = ("DRVR", "DRVL", "L", "S", "M")
SERVOS = ("PAN", "JAW_L", "JAW_R")
UNDER = (*CORNERS, "ENCF", "ENCR", "PING")
DOCKS = ("EDGE", "VS", "TEMP", "NT0", "NT1", "NT2", "NT3", "NT4", "MON", "SENSE")
FEED_RIGHT = ("EDGE", "VS")
CARDS = {"EDGE":"AA01", "VS":"AA01", "MON":"N01", "SENSE":"N01"}


def component(p):
    """Classify solids by actual detachable unit. Soldered ends stay on their board."""
    n, group = p[:2]
    if n.startswith("Bank/"):
        tag=n.split("/")[-1]
        if tag.startswith("Cap35"):return "bank screws"
        if tag=="cover":return "covers"
        return "deck"
    if n.startswith("Dock/"):
        _, port, tag = n.split("/")
        positive = tag in ("1", "latch", "pilot", "hinge") or tag.endswith(".1")
        return port + (".A" if positive == (port in FEED_RIGHT) else ".B")
    if n.startswith("Post/"):
        _, port, _, tag = n.split("/")
        if tag in ("socket", "tail"):
            return "deck"
        return "Z02" if port in ("Z1", "Z2") else port
    if n.startswith("PackLeads/XM"):
        return "BAT"
    if n.startswith(("AQ_plug","AQ_crimp")):
        return "RF"
    if n.startswith("AQ_ferrule"):
        return "tray"
    if n.startswith(("AQ_", "Base/DevKit_", "Base/B10_", "Base/ESP32_")):
        return "B10"
    if n.startswith(("Plug_", "Core_", "Terminal_", "Sleeve_")):
        return n.split("_")[1].split(".")[0]
    if n.startswith("ServoPlug_"):
        return SERVOS[int(n[-1])]
    hit = re.match(r"AZ_W(\d+)_(A|sleeve)$", n)
    if hit:
        return SERVOS[(int(hit[1])-42)//3]
    if n.startswith(("AZ_PING", "Base/Sonar")):
        return "base"
    if n.startswith(("Servo/", "ROE")):
        return "AA01"
    if n.startswith("Permit/"):
        return "Z02"
    if n.startswith("Base/M3x6_"):
        return "permit bolts"
    if n.startswith("Base/M1.6x5_"):
        return "converter bolts"
    if n.startswith("Base/M3x8_"):
        number = int(n.split("_")[-1])
        if number in (64,66,68,70):
            return "bridge bolts"
        if number in (55,57,58,60):
            return "tray bolts"
        if number in (2,6,10,12,14,16):
            return "deck bolts"
        if number > 50 and number not in (61,62):
            return "deck"
    if n.startswith("PostTop"):
        return "deck bolts"
    if n == "AV_screw":
        return "IMU bolt"
    if n.startswith("AV_") and not n.startswith(("AV_nut","AV_bottom")):
        return "IMU"
    if n.startswith("Base/Monitor"):
        return "N01"
    if n.startswith(("AG_", "AU02_", "AU03_")):
        return n.split("_")[1]
    if n.startswith("Base/R2850"):
        return "M"
    if n.startswith(("AWL_", "AWR_")) and "_back" not in n:
        return "DRV"+n[2]
    if n.startswith("Thermal/"):
        if n.startswith(("Thermal/Bond-", "Thermal/Bead-")):
            return PROBES[int(n.split("-")[1]) % 5]
        if n.startswith("Thermal/Q02-"):
            return PROBES[int(n.split("-")[1])-1]
        return "Q01"
    if n.startswith(("Axle/", "Decoder/")):
        _, axle, *rest = n.split("/")
        hit = re.match(r"(?:ZH|Latch|J(?=\d\.))([2-5])", rest[0]) if rest else None
        if hit:
            j = int(hit[1])-2
            return axle+"LR"[j//2]+("-H" if j%2 else "-M")
        return "AX"+axle
    if n[:2] in CORNERS and n[2] == "/":
        corner, tag = n.split("/")
        if tag.startswith("PH ") and not tag.startswith(("PH header", "PH blade")):
            return corner+".PH"
        if tag.startswith(("TT_", "PH header", "PH blade", "Axle_stud", "Axle_shaft")):
            return "base"
        if tag.startswith(("Axle_lock", "Axle_cup", "Axle_spring", "Axle_cap")):
            return corner+".retainer"
        return corner+".wheel"
    if n.startswith("Base/M2x8_") and int(n[-1])%2 == 0:
        return "axle bolts"
    if n.startswith(("AM_", "AK_PAN", "Base/Tool_bridge","Base/Pan", "Base/M2x4_", "Base/Friction", "Jaws/")):
        return "bridge"
    if group == "roof":
        return "bridge" if n.startswith(("Base/MG90D","AZ_W")) else "tray"
    if n == "AU01":
        return "tray"
    if n.startswith(("Base/Tool_column", "Base/ACM", "Base/M3x10", "Base/Servo", "Base/MG90D", "AK_JAW", "AF05", "AF06")):
        return "deck"
    return "base" if group in ("frame","feedback") else "deck"


def anchors(w):
    g = w["group"]
    if g in DOCKS:
        source = PROBES[int(g[-1])] if g.startswith("NT") else "deck"
        return (source, g+".A") if w["name"].endswith(".feed") else (g+".B", CARDS.get(g,"Q01"))
    if g in CORNERS:
        return g, g+".PH"
    if g.endswith(("-M","-H")):
        return (g[:2]+".PH" if g.endswith("-M") else "base"), g
    if g.startswith("ENC"):
        return "AX"+g[-1], g
    if g == "BAT":
        return "deck", g
    return g, dict(CAM="bridge",PAN="bridge",JAW_L="deck",JAW_R="deck",RF="tray",
                   FAN="tray",BLE="tray",PING="base")[g]


def sequence(groups):
    """Fixture supports removed parts above their mates. Relative poses never reset."""
    steps = []
    above = set(groups) - {"base", "AXF", "AXR", "boltsF", "boltsR", *UNDER}
    above = {g for g in above if not g.endswith(("-M","-H",".PH",".retainer",".wheel"))}
    def step(label, changes, port=""):
        assert set(changes) <= set(groups), set(changes)-set(groups)
        steps.append(dict(label=label, move=changes, port=port))
    def lift(label, h, *names, port=""):
        step(label, dict.fromkeys(names, [0,0,h]), port)
    def dock(port):
        a, b = port+".A", port+".B"
        side = -1 if port in ("EDGE","TEMP","NT0","NT2","NT4") else 1
        sign = side if port in FEED_RIGHT else -side
        lift(port+" · lift from pocket", 1.8, a,b)
        step(port+" · inline latch", {a:[0,2.1*sign,0], b:[0,-2.1*sign,0]},port)
    step("BAT · pack coupling", {"BAT":[0,10,0]}, "BAT")
    lift("CAM · X58", 9, "CAM", port="CAM")
    lift("Bridge · release screws", 12, "bridge bolts")
    lift("Bridge · clear the servo exits", 16, "bridge", "bridge bolts", "CAM")
    for i, name in enumerate(SERVOS):
        lift(f"{name} · J{i+4}", 8, name, port=name)
    lift("Bridge · camera and pan", 50, "bridge","bridge bolts","PAN","CAM")
    lift("Banks · withdraw four M3 screws", 38, "bank screws")
    lift("Banks · lift both covers", 56, "covers","bank screws")
    for port in ("EDGE","VS"):
        dock(port)
    lift("AA01 · servo carrier", 13, "AA01","JAW_L","JAW_R")
    lift("Permit · release screws", 11, "permit bolts")
    lift("Z02 · Z1 and Z2 sockets", 12, "Z02","permit bolts",port="Z1 + Z2")
    for port in ("TEMP","NT0","NT1","NT2","NT3","NT4"):
        dock(port)
    lift("Q01 · ADC and probe tails", 4.8, "Q01")
    for i, name in enumerate(PROBES[:2]):
        lift(name+" · driver socket", 5, name, port=name)
    for name in ("FAN","BLE","RF"):
        lift(name+" · "+("coax snap" if name=="RF" else "XH"), 5 if name=="RF" else 9, name, port=name)
    lift("Tray · release screws", 13, "tray bolts")
    lift("Tray · blower and antenna", 53, "tray bolts","tray","RF","BLE","FAN")
    lift("Converters · release screws", 22, "converter bolts")
    for i, name in enumerate(PROBES[2:], 2):
        lift(name+" · regulator socket", 5, name, port=name)
    for port in ("MON","SENSE"):
        dock(port)
    lift("N01 · monitor", 6, "N01")
    lift("B10 · dual headers", 7.5, "B10",port="B10")
    lift("IMU · release nut and retain screw", 3, "IMU bolt")
    lift("IMU · four-way socket", 4.6, "IMU","IMU bolt",port="IMU")
    lift("Deck · release fasteners", 14, "deck bolts")
    lift("Deck · support at 25 mm", 25, *sorted(above.union(UNDER)))
    for name in UNDER:
        lift(name+" · underside XH", -9, name,port=name)
    lift("Deck · raise the fixture clear", 16, *sorted(above))
    lift("Underside · lower the free harness", -12, *UNDER)
    # Horizontal screws run parallel to X. Release each pair from the outside.
    for axle, sign in (("F",1),("R",-1)):
        key = "AX"+axle
        step(key+" · cross screws", {"bolts"+axle:[12*sign,0,0]})
        ports = [axle+side+"-"+kind for side in "LR" for kind in "MH"]
        lift(key+" · lift decoder", 19, key, "ENC"+axle, *ports)
        for name in ports:
            step(name+" · ZH", {name:[sign*6,0,0]}, name)
        for side in "LR":
            name = axle+side+".PH"
            lift(name+" · six contacts", 8, name,port=name)
    for suffix, travel, title in (("retainer",54,"Axle retainers"),("wheel",37,"Wheel assemblies")):
        step(title, {k+"."+suffix:[0,travel*(1 if k[1]=="L" else -1),0] for k in CORNERS})
    return steps


def classify(parts):
    groups = defaultdict(list)
    for part in parts:
        key = component(part)
        if key == "axle bolts":
            key = "bolts"+("F" if part[5][0]>0 else "R")
        groups[key].append(part[0])
    return dict(groups)
