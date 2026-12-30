"""X01. Replay with W's four-layer thermal solver and the new copper."""

import numpy as np
from scipy.sparse import diags
from scipy.sparse.linalg import factorized, spsolve
from window_study import delay_limits
from design import ROOT, OUT, table, save
from bleed_heat import model
from window_copper import artwork

PCB = ROOT / "electronics/drain/Drain.kicad_pcb"
NAMES = ["U7", "U1", "Y1", "U8", "R6", "R7", "R8",
         "U9", "U10", "U11", "U12", "U13", "U14", "U15", "R9", "R10", "R11", "R3", "R4", "R5"]


def loads(faults=0, loop=False):
    # Bound every contribution independently, including driver and LED
    # maxima which cannot all occur simultaneously. No film/junction model.
    led = (5.08 - .90) / 489
    return ([.09, .07, .062, .002 + .55 * 3 * led] +
            [led**2 * 509] * 3 + [1.5 * led + .0001] * 3 + [.001] * 4 + [5.08**2 / 9800]*3 +
            ([.003, .001, .0002] if loop else []) + ([.002] if loop=='edge' else []) +
            [5.08**2 / 46 if i < faults else 0 for i in range(3)])


def pulse(art, pitch, dt, names, loop):
    # Full dissipation even through startup until DELAY, one additional
    # millisecond for the logic and power switch. Include capacitor decay.
    t_cut = (delay_limits()["start_max_ms"] + 1) / 1000
    mat, cap, rhs, view = model(art, pitch, 6, .4, True, names, transient=True)
    base = rhs @ loads(loop=loop)
    starting = spsolve(mat, base)
    solve = factorized((mat + diags(cap / dt)).tocsc())
    points = np.concatenate(view)
    rows = []
    for closed in (1,3):
        watts = np.zeros(len(names))
        watts[-3:-3+closed if closed < 3 else None] = 5.08**2 / 46
        watts[7:7+closed] = (5.08/46)**2 * 3.5
        temp = starting.copy()
        fault = rhs @ watts
        for k in range(round(.15 / dt)):
            t = k*dt
            # Slowest one-branch envelope and 7 mA injected current.
            tail = max(t - t_cut, 0)
            fraction = (.364/5.08 + (1-.364/5.08)*np.exp(-tail/.029328))**2
            source = base + fault*fraction
            after = solve(source + cap/dt*temp)
            assert abs(cap @ (after-temp) / dt + (mat @ after).sum() - source.sum()) < 1e-7
            temp = after
            rows.append([pitch, dt*1000, closed, (t+dt)*1000, t_cut*1000, fraction,
                         31+max(temp[points]), 31+max(temp[view[-3]])])
    print("hot fault", pitch, dt, max(r[6] for r in rows), flush=True)
    return rows


def run(loop=False):
    tag = "aa" if loop=="edge" else "z" if loop else "x"
    names = NAMES[:-3] + ["U16","U17","R12"] + NAMES[-3:] if loop else NAMES
    if loop=="edge":
        names.insert(-3,"U18")
    art = artwork(ROOT/"electronics/edge/Edge.kicad_pcb" if loop=="edge" else
                  ROOT/"electronics/loop/Loop.kicad_pcb" if loop else PCB)
    rows = []
    for pitch, h, k, via in [
        (.5, 12, .4, True), (.35, 12, .4, True), (.25, 12, .4, True),
        (.35, 6, .4, True), (.25, 6, .4, True), (.35, 25, .4, True),
        (.35, 6, .3, False), (.35, 12, .3, False),
    ]:
        z, view, (ny, nx) = model(art, pitch, h, k, via, names)
        # Stuck closed is a separate abnormal steady state. Keep the hottest
        # of the three possible single faults and the full drive loss budget.
        for case in ("running", "closed", "all_closed"):
            powers = [loads(0 if case == "running" else 3, loop)]
            if case == "closed":
                powers = [loads(loop=loop)[:-3] + [float(i == j) * loads(3)[-1] for i in range(3)]
                          for j in range(3)]
            power = max(powers, key=lambda p: max(z @ p))
            rise = z @ power
            pads = [float(max(rise[g])) for g in view]
            rows.append([case, pitch, h, k, int(via), nx*ny*4, sum(power),
                         max(rise), 31 + max(pads), int(31 + max(pads) < 70), *pads])
            if pitch == .25 and h == 6 and case == "running":
                save(tag+"-field.json", dict(
                    nx=nx, ny=ny, h=h, W=sum(power), layer="F.Cu",
                    pad_K=round(max(pads),3),
                    rise_K=rise[:ny*nx].reshape(ny,nx).round(3).tolist(),
                ))
        print(pitch, h, k, via, [round(r[8], 2) for r in rows[-3:]], flush=True)
    transient = [row for grid, dt in [(.35, .002), (.35, .001), (.25, .001)]
                 for row in pulse(art, grid, dt, names, loop)]
    table(OUT/(tag+"-pulse.csv"), "pitch_mm dt_ms closed ms cut_ms fraction max_pad_C R3_C".split(), transient)
    table(OUT / (tag+"-heat.csv"),
          "case step_mm h_W_m2K FR4_W_mK via_credit nodes power_W board_max_K max_pad_C pass".split()
          + [n+"_pad_K" for n in names], rows)


if __name__ == "__main__":
    import sys
    run("edge" if "--edge" in sys.argv else "--loop" in sys.argv)
