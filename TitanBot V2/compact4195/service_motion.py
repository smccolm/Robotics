"""4195 fixture choreography. Coordinates in mm. Order is removal, playback reversible."""
import re
from collections import defaultdict
from .motor import PULL

# The end screws retain the frame during service. Only the side screws move.
FRAME_MOUNTS=((-18,-42.05),(18,42.05),(18,-42.05),(-18,42.05))
STATIONS=((-36,-22),(36,22),(36,-22),(-36,22))
CORNERS = ("FL", "FR", "RL", "RR")
PROBES = ("DRVR", "DRVL", "L", "S", "M")
SERVOS = ("PAN", "JAW_L", "JAW_R")
UNDER = (*CORNERS, "ENCF", "ENCR", "PING")
DOCKS = tuple(f"NT{i}" for i in range(5))


def bay_group(n):
    if n.startswith(("Bay/Y22_", "PackLeads/XF_", "PackLeads/W00")):return "pack"
    if n.startswith(("Bay/Y11_","Bay/Y15_")):return "hatch"
    if n.startswith("Bay/Y18_"):return "screw"+n[-1]
    if n.startswith("PackLeads/XM"):return "BAT"


def battery_steps():
    # Mounted upright on a service stand. Keep the hatch supported throughout.
    yield ("Separate XT30 with MAIN off","Mate XT30 by the housings with MAIN off",
           {"BAT":[0,10,0]},"plug",2.8)
    for i in range(1,5):
        yield (f"Support hatch and undo M3 screw {i}",f"Seat M3 screw {i} in side locknut",
               {f"screw{i}":[0,0,-32]},f"bolt{i}",2.8)
    yield ("Park four screws below wheels","Align screws under the hatch",
           {f"screw{i}":[25 if x>0 else -25,0,0] for i,(x,y) in enumerate(STATIONS,1)},"park",1.6)
    yield ("Lower hatch and pack straight down","Raise pack vertically through keel",
           {"pack":[0,0,-90],"hatch":[0,0,-90]},"lower",3.6)
    yield ("Withdraw below the wheels","Center hatch beneath the opening",
           {"pack":[0,-112,0],"hatch":[0,-112,0]},"slide",3.1)
    yield ("Lift pack off cushion","Center sealed pack on cushion",{"pack":[0,0,25]},"load",2.1)


def component(p):
    """Classify solids by actual detachable unit. Soldered ends stay on their board."""
    n, group = p[:2]
    if n.startswith("Probe/"):
        return PROBES[int(n.split("/")[1][1])]
    if n.startswith("Dock/"):
        _, port, tag = n.split("/")
        return "deck" if tag.startswith(("header","pin")) else PROBES[int(port[-1])]
    if n.startswith("Post/"):
        _, port, _, tag = n.split("/")
        if port in ("AA1","AA2","AA3","AA4"):
            return "deck" if tag.startswith(("socket","tail","spring")) else "AA01"
        if tag.startswith(("socket","tail","spring")):
            return "deck"
        if port in ("MON","SENSE"):return "N01"
        if port in ("TEMP","ADC0","ADC1"):return "Q01"
        return "Z02" if port in ("Z1", "Z2") else port
    unit=bay_group(n)
    if unit:return unit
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
    if n.startswith("Base/Monitor_CB"):return "monitor bolts"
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
            return axle+("RL" if axle=="F" else "LR")[j//2]+("-H" if j%2 else "-M")
        return "AX"+axle
    if n[:2] in CORNERS and n[2] == "/":
        corner, tag = n.split("/")
        if tag.startswith("PH ") and not tag.startswith(("PH header", "PH blade")):
            return corner+".PH"
        if tag.startswith(("TT_", "PH header", "PH blade", "Drive_", "Wheel_nut_", "Magnet_", "Axle_shaft")):
            return "base"
        if tag.startswith("Wheel_screw_"):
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
        return (PROBES[int(g[-1])],)*2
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
    parked = {k for *_,move,cam,sec in battery_steps() for k in move if k!="BAT"}
    above = set(groups) - parked - {"base", "AXF", "AXR", "boltsF", "boltsR", *UNDER}
    above = {g for g in above if not g.endswith(("-M","-H",".PH",".retainer",".wheel"))}
    def step(label, changes, port=""):
        assert set(changes) <= set(groups), set(changes)-set(groups)
        steps.append(dict(label=label, move=changes, port=port))
    def lift(label, h, *names, port=""):
        step(label, dict.fromkeys(names, [0,0,h]), port)
    for title,fit,move,cam,seconds in battery_steps():
        step("BAT "+chr(183)+" "+title,move,"BAT" if cam=="plug" else "")
    lift("Bridge · release screws", 12, "bridge bolts")
    lift("Bridge · unplug CAM and PAN together", 9, "bridge","bridge bolts","CAM","PAN", port="CAM + PAN")
    lift("Bridge · clear the servo exits", 7, "bridge", "bridge bolts", "CAM","PAN")
    for i, name in enumerate(SERVOS[1:],5):
        lift(f"{name} · J{i}", 8, name, port=name)
    lift("Bridge · camera and pan", 50, "bridge","bridge bolts","PAN","CAM")
    lift("AA01 · lift J1, J2, J3 and J7", 6.2, "AA01","JAW_L","JAW_R",port="AA1 + AA2 + AA3 + AA4")
    lift("Permit · release screws", 5.2, "permit bolts")
    lift("Z02 · Z1 and Z2 sockets", 5.2, "Z02","permit bolts",port="Z1 + Z2")
    lift("Q01 · lift both ADC rows and I2C", 4, "Q01",port="ADC0 + ADC1 + TEMP")
    for i, name in enumerate(PROBES[:2]):
        lift(name+f" · driver and NT{i}", 5, name, port=name+f" + NT{i}")
    lift("Tray · release screws", 13, "tray bolts")
    lift("Tray · unplug blower, BLE and coax", 9, "tray bolts","tray","RF","BLE","FAN",port="FAN + BLE + RF")
    lift("Tray · blower and antenna", 44, "tray bolts","tray","RF","BLE","FAN")
    lift("Converters · release screws", 22, "converter bolts")
    for i, name in enumerate(PROBES[2:], 2):
        lift(name+f" · converter and NT{i}", 5, name, port=name+f" + NT{i}")
    lift("Monitor · release M2 screws", 7, "monitor bolts")
    lift("N01 · supply and sense sockets", 6, "N01","monitor bolts",port="MON + SENSE")
    lift("B10 · dual headers", 7.5, "B10",port="B10")
    lift("IMU · release nut and retain screw", 3, "IMU bolt")
    lift("IMU · four-way socket", 4.6, "IMU","IMU bolt",port="IMU")
    lift("Deck · release fasteners", 14, "deck bolts")
    lift("Deck · support at 12 mm", 12, *sorted(above.union(UNDER)))
    for name in UNDER:
        lift(name+" · underside XH", -9, name,port=name)
    lift("Deck · raise the fixture clear", 29, *sorted(above))
    lift("Underside · lower the free harness", -3, *UNDER)
    # Horizontal screws run parallel to X. Release each pair from the outside.
    for axle, sign in (("F",1),("R",-1)):
        key = "AX"+axle
        step(key+" · cross screws", {"bolts"+axle:[12*sign,0,0]})
        ports = [axle+side+"-"+kind for side in "LR" for kind in "MH"]
        # Pull parallel to the header axes before raising the PCB. Grip all
        # four bodies together so a loose plug cannot sweep the row below.
        step(key+" · ZH group",dict.fromkeys(ports,[sign*3.25,0,0])," + ".join(ports))
        lift(key+" · lift decoder", 19, key, "ENC"+axle)
        for side in "LR":
            name = axle+side+".PH"
            step(name+" · pull inboard", {name:[0,-PULL if side=="L" else PULL,0]},name)
            if side=="L":
                step(name+" · clear the opposite plug", {name:[-sign*7.8,0,0]})
                step(name+" · park beside the sleeve", {name:[0,6.1,0]})
    for suffix, travel, title in (("retainer",68,"P60 - remove three M2 screws per wheel"),("wheel",37,"P60 - lift assemblies off drive hexes")):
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
