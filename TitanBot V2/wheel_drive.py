"""Revisions G and H. Four relative shaft joints, axisymmetric rollers and measured-input hooks."""

from dataclasses import dataclass, replace
from functools import lru_cache
import json
import math
import random
from xml.etree import ElementTree as ET
from design import OUT, ROLLERS, WHEEL_RHO
import mecanum as g


@dataclass(frozen=True)
class Wheel:
    free: float = g.PLAY  # half of the angular free travel, radians
    offset: float = 0.0  # radial eccentricity mm
    dr: float = 0.0  # loaded radius perturbation mm
    phase: float = 0.0
    reverse: bool = False
    seat: float = 0.0  # error in wheel centre relative to nominal, mm
    friction: float = 0.0  # resisting torque at relative rotation, N m
    travel: float = 0.20  # adjustable end float, mm


@dataclass(frozen=True)
class Drive:
    wheels: tuple = (Wheel(),) * 4
    count: int = g.STATIONS
    reserve: float = 0.16
    retained: bool = True
    seated: bool = False
    buffered: bool = False
    metered: bool = False
    keyed: bool = False
    transitions: int = 0
    rolling: bool = False
    drag_case: str = 'bearing'
    three_series: bool = False
    level: object = None

    def contact_nodes(self):
        return g.nodes(self.count)

    @property
    def inertia(self):
        if self.seated:
            assert self.retained and not any(w.travel for w in self.wheels)
            if self.rolling: return cushion_mass("rolling")
            if self.keyed: return cushion_mass("keyed")
            return cushion_mass() if self.buffered else spring_mass()
        return mass(self.retained)

    @property
    def added_kg(self):
        if not self.retained:
            return 0.
        return .004*(self.inertia['assembly_g']-mass(False)['assembly_g'])


@lru_cache(None)
def cushion_mass(name="cushion"):
    return json.loads((OUT / (name+"-inertia.json")).read_text())


def seated_drive():
    # 9.8 N and a 0.145 friction coefficient at 2 mm effective radius.
    return Drive((Wheel(travel=0.,friction=.002842),)*4,seated=True,buffered=True,transitions=5)


def registered_drive():
    return replace(seated_drive(), keyed=True, metered=True, transitions=9)


def rolling_drive(spec=None, case="bearing"):
    from journal_drag import CASES, GREASE
    if case not in GREASE:
        raise ValueError("Unknown bearing drag case")
    d = registered_drive() if spec is None else spec
    if d.rolling or not d.seated:
        raise ValueError("Expected a seated drive before bearing substitution")
    loss = CASES[case][0]
    return replace(d, rolling=True, drag_case=case, transitions=10, keyed=True,
                   buffered=True, metered=True,
                   wheels=tuple(replace(w, dr=w.dr-loss) for w in d.wheels))


def sample(seed, retained=False):
    rng = random.Random(seed + 760000)

    def build():
        # Bounded design hypotheses. The six-way key shifts the pattern by
        # 60 degrees, equivalent to 20 mod the 40-degree roller pitch.
        u = rng.uniform
        free = g.flat_play(3.76 + u(-0.025, 0.025)) + g.hex_play(
            g.BORE + u(-0.04, 0.04), g.AF + u(-0.04, 0.04)
        )
        return Wheel(free, u(-0.06, 0.06), u(-0.10, 0.10), rng.choice([0.0, g.ALPHA]))

    return Drive(tuple(build() for _ in range(4)), retained=retained)


@lru_cache(None)
def mass(retained=True):
    return json.loads((OUT / "wheel.json").read_text())["mass" if retained else "original_mass"]


@lru_cache(None)
def spring_mass():
    return json.loads((OUT / "spring-inertia.json").read_text())


def vec(*vals):
    return " ".join(format(v, ".12g") for v in vals)


def configure(hub, wi, drive):
    dims = drive.inertia
    name = g.LABELS[wi]
    w = drive.wheels[wi]
    hand = g.HAND[wi] * (-1 if w.reverse else 1)
    side = 1 if wi % 2 == 0 else -1
    rotor = hub.find("inertial")
    # Keep the existing gear armature and friction on the motor joint only.
    # Split a small shaft inertia from the reconstructed fixed hub.
    shaft = 0.00050
    inertia = 1.0e-9
    rotor.attrib.update(mass=str(shaft), diaginertia=vec(inertia, inertia, inertia))
    rim = ET.Element("body", name=name + "_tread")
    for e in list(hub):
        if e.tag in ("body", "geom"):
            hub.remove(e)
            rim.append(e)
    hub.append(rim)
    rim.set("pos",vec(0,side*w.seat*.001,0))
    if drive.retained and w.travel:
        # Positive travel is outboard on both sides. The inboard stop is
        # the sleeve on the shaft, the outboard stop the cap under the nut.
        ET.SubElement(
            rim, "joint",name=name+"_axial",type="slide",axis=vec(0,side,0),
            limited="true",range=vec(0,w.travel*.001),solreflimit=".002 1",
            solimplimit=".999 .9999 .00004",damping=".05")
    if w.free:
        ET.SubElement(
            rim,
            "joint",
            name=name + "_lash",
            axis="0 1 0",
            limited="true",
            range=vec(-w.free, w.free),
            solreflimit=".002 1",
            solimplimit=".995 .999 .0002",
            damping="0.00001",
            frictionloss=vec(w.friction),
        )
    ET.SubElement(
        rim,
        "inertial",
        pos=vec(w.offset * 0.001, side * dims["cg_outboard_m"], 0),
        mass=str(dims["hub_kg"] - shaft),
        diaginertia=vec(*[i - inertia for i in dims["hub_tensor"]]),
    )
    rim.find("geom").set("size", vec(0.01870, 0.01531))
    stations = list(drive.contact_nodes())
    for i, roller in enumerate(rim.findall("body")):
        if i >= ROLLERS:
            rim.remove(roller)
            continue
        a = 2 * math.pi * i / ROLLERS + w.phase
        roller.set(
            "pos",
            vec((w.offset - WHEEL_RHO * math.sin(a)) * 0.001, 0, -WHEEL_RHO * 0.001 * math.cos(a)),
        )
        roller.set("euler", vec(0, a, 0))
        roller.find("joint").set("axis", vec(1, hand, 0))
        # The roller inertia frame has local X on the pin, followed by the
        # two transverse axes. Rotation in XY leaves local Z unchanged.
        roller.find("inertial").attrib.update(
            mass=str(dims["roller_kg"]),
            diaginertia=vec(*dims["roller_tensor"]),
            quat=vec(math.cos(math.pi / 8), 0, 0, hand * math.sin(math.pi / 8)),
        )
        for old in roller.findall("geom"):
            roller.remove(old)
        for t, r in stations:
            ET.SubElement(
                roller,
                "geom",
                type="sphere",
                pos=vec(0.001 * t, 0.001 * t * hand, 0),
                size=vec(0.001 * (r + w.dr)),
            )
    return dims["hub_kg"] + ROLLERS * dims["roller_kg"]
