"""D062 load path, drawn directly from the current O and D061 CAD sections."""

import os
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", str(Path(__file__).resolve().parent / ".cache" / "mpl"))
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Rectangle
import cadquery as cq

import retainer as axle
import spring_cad as spring
from design import ROOT, MOTOR_Y

NAVY = "#112a42"
BLUE = "#235773"
GREY = "#45627a"
GOLD = "#ffa928"
CYAN = "#b6d4e4"


def imported(name, datum):
    part = cq.importers.importStep(str(ROOT / "fabrication" / name)).val()
    return part.translate((0, 0, datum - axle.STOP))


def section(ax, shape, face, color, projection, outline=NAVY):
    for polygon in shape.intersect(face).Faces():
        for wire in [polygon.outerWire(), *polygon.innerWires()]:
            points = wire.sample(0.001)[0]
            fill = color if wire.isSame(polygon.outerWire()) else "white"
            ax.add_patch(
                Polygon(
                    [projection(p) for p in points],
                    closed=True,
                    facecolor=fill,
                    edgecolor=outline,
                    linewidth=1.1,
                    joinstyle="round",
                )
            )


def render():
    fig = plt.figure(figsize=(13.6, 7.6), facecolor="white")

    def label(x, y, s, size=12, c=NAVY, weight="normal"):
        fig.text(x, y, s, fontsize=size, color=c, weight=weight)

    label(
        0.045,
        0.926,
        "TITANBOT   /   V2      •      WHEEL O      /      STEP 10",
        11,
        BLUE,
        "bold",
    )
    label(
        0.045, 0.849, "The gold ring cushions the hub along the axle", 23, NAVY, "bold"
    )
    label(
        0.045,
        0.795,
        "D062   /   Solid silicone     ·     Free thickness 2.00 mm     ·     Nominal compression 0.20 mm",
        13,
        GREY,
    )
    ax = fig.add_axes([0.022, 0.136, 0.57, 0.594])
    end = fig.add_axes([0.634, 0.280, 0.31, 0.412])
    for a in (ax, end):
        a.set_aspect("equal")
        a.axis("off")
    hub = imported("rolling/O01-FL-RR.step", MOTOR_Y)
    sleeve = imported("preload/D061_Sleeve.step", axle.g.FACE)
    pad = spring.cushion().val().translate((0, 0, -spring.RECESS))
    free = imported("preload/D062_Cushion.step", axle.STOP)
    plane = cq.Face.makePlane(14, 14, (0, 0, 0), (0, 1, 0))
    for shape, color in ((hub, CYAN), (sleeve, BLUE), (pad, GOLD)):
        section(ax, shape, plane, color, lambda p: (-p.z, p.x))
    ax.add_patch(
        Rectangle((-7, -axle.BAR / 2), 14, axle.BAR, fc="#d9e0e8", ec=NAVY, lw=1)
    )
    ax.set_xlim(-11, 11)
    ax.set_ylim(-9.4, 9.4)
    ax.text(-6.95, 7.71, "01     AXIAL SECTION", fontsize=11, color=BLUE, weight="bold")
    ax.text(-5.05, 4.47, "Hub", fontsize=11, color=NAVY, weight="bold", ha="center")
    ax.text(
        4.33, 2.42, "Sleeve", fontsize=11, color="white", weight="bold", ha="center"
    )
    ax.text(-3.85, 2.32, "Drive hex", fontsize=11, color="white", ha="center")
    ax.text(0, -0.22, "Drawbar", ha="center", fontsize=10, color=NAVY, weight="bold")
    ax.annotate(
        "D062",
        (0.9, 4.5),
        (2.8, 6.25),
        fontsize=12,
        weight="bold",
        color=NAVY,
        arrowprops=dict(
            arrowstyle="-",
            color=NAVY,
            lw=1.25,
            connectionstyle="angle,angleA=0,angleB=65",
        ),
    )
    for side in (-1, 1):
        ax.annotate(
            "",
            (side * 7.23, -4.67),
            (side * 9.4, -4.67),
            arrowprops=dict(arrowstyle="-|>", color="#bf6e05", lw=2, mutation_scale=17),
        )
    for x in (0, spring.RECESS):
        ax.plot([x, x], [-5.35, -8.1], color=GREY, lw=0.85)
    ax.annotate(
        "",
        (0, -7.55),
        (spring.RECESS, -7.55),
        arrowprops=dict(arrowstyle="<->", color=GREY, shrinkA=0, shrinkB=0, lw=1.1),
    )
    ax.text(
        0.9,
        -8.87,
        "1.80 mm seated",
        ha="center",
        fontsize=11,
        weight="bold",
        color=NAVY,
    )
    end.set_xlim(-6.4, 6.4)
    end.set_ylim(-6.4, 6.4)
    section(
        end,
        free,
        cq.Face.makePlane(14, 14, (0, 0, 1), (0, 0, 1)),
        GOLD,
        lambda p: (p.x, p.y),
    )
    section(
        end,
        sleeve,
        cq.Face.makePlane(14, 14, (0, 0, 2), (0, 0, 1)),
        BLUE,
        lambda p: (p.x, p.y),
    )
    label(0.63, 0.690, "02     FREE RING OVER THE HEX", 11, BLUE, "bold")
    label(0.63, 0.241, "The hex carries drive torque.", 13, NAVY, "bold")
    label(0.63, 0.196, "The ring slides over the flats. The spring", 11.4, GREY)
    label(0.63, 0.161, "presses it between the hub and sleeve.", 11.4, GREY)
    label(
        0.045,
        0.055,
        "Opposing arrows show preload. The two gold strips in section are one ring. Compression is modeled and needs a physical check.",
        10.5,
        GREY,
    )
    fig.savefig(ROOT / "renders/D062-section.png", dpi=145)
    plt.close(fig)


if __name__ == "__main__":
    render()
