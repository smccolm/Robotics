"""Compare TB-N01 foils in the installed Compact 3S circuit. Units in output keys."""
import csv
import numpy as np
from scipy.sparse import diags
from scipy.sparse.linalg import splu

from ag_power import HEAD, corners
from compact_display import stamp
from design import ROOT, OUT, save, table
from harness_check import N_PATH, pulse_test
from monitor_board import COPPER_UM
from monitor_copper import ALPHA, screen, sheet_ohm
from protocol import TRIPS

# INA260 package includes its integrated shunt. The 0.5 mOhm per
# termination is a sensitivity, using the AF port allowance as a proxy.
PACKAGE = 4.5
JOINT_PAIR = 2 * .5
BUDGET = N_PATH * 1000
HOT = 70
LIMIT_A = 4.5
FOILS = (35, 70)
WINDOW_S = .20  # comparison interval only. The 3S build has no pulse boost.
K_CU, DENSITY, SPECIFIC_HEAT = 391., 8890., 385.


def transient(net, step, lap, weights, feet, shares):
    """Backward Euler heat diffusion on the electrical grid, insulated edges.

    Fix the DC current split, allow linear copper resistance feedback, and
    bracket package coupling by depositing 0 or 50% of package I²R per
    side. No ambient sink. This cannot establish a continuous rating.
    """
    incoming = np.zeros(len(weights))
    for idx, fraction in zip(feet, shares, strict=True):
        incoming[idx] = fraction / len(idx)
    assert abs(incoming.sum()-1)<1e-7
    for nominal in FOILS:
        for ratio in (1., .8):
            um = nominal * ratio
            t = um * 1e-6
            capacity = DENSITY * SPECIFIC_HEAT * t * (step * .001)**2
            joule = weights * sheet_ohm(um, HOT) * LIMIT_A**2
            slope = joule * ALPHA / (1 + ALPHA*(HOT-20))
            package = LIMIT_A**2 * PACKAGE * .001 / 2
            power = np.column_stack((joule, joule + package*incoming))
            # Refine time on the middle grid as a separate check.
            for ticks in ([20,40] if step==.025 else [20]):
                dt = WINDOW_S / ticks
                lu = splu((lap * (K_CU*t) + diags(capacity/dt-slope)).tocsc())
                rise = np.zeros_like(power)
                energy = np.zeros(2)
                for _ in range(ticks):
                    rise = lu.solve(power + (capacity/dt) * rise)
                    energy += dt * (power + slope[:,None]*rise).sum(axis=0)
                err = np.max(abs(energy - rise.sum(axis=0)*capacity) / energy)
                assert err < 1e-6 and np.all(np.isfinite(rise)) and rise.min()>=0
                yield [net, nominal, ratio, step, round(dt*1000, 6), LIMIT_A, HOT,
                       *np.round(rise.max(axis=0), 5), float(err)]
                del lu


def circuit(foil_um, squares, ledger):
    """Keep all installed branches, changing the series resistance only."""
    def path(ratio):
        pair = squares * sheet_ohm(foil_um*ratio, HOT)
        return pair + (PACKAGE + JOINT_PAIR) * .001

    rows = corners(path) if foil_um else corners()
    for row in rows:
        ratio = .8 if row[0]=="adverse" else 1.
        ledger.append([foil_um or "acceptance", BUDGET if not foil_um else 1000*path(ratio), *row])
    ok = [r for r in rows if not r[-1]]
    region = [r for r in rows if r[1]>=11.2]
    return dict(foil_um=foil_um, cases=len(rows), accepted=len(ok),
                highest_accepted_A=max(r[7] for r in ok),
                highest_demand_A=max(r[7] for r in rows),
                highest_demand_trip=max(rows,key=lambda r:r[7])[10],
                min_bus_from_11V2=min(r[6] for r in region),
                failures_from_11V2=sum(bool(r[-1]) for r in region))


def run():
    heat = []
    def sample(*args):
        heat.extend(transient(*args))

    final = screen(sample)[-2:]
    squares = sum(r[2] for r in final)
    maximum_share = max(max(r[4:]) for r in final)
    table(OUT/"monitor-pulse.csv",
          "net nominal_um copper_ratio grid_mm timestep_ms current_A start_C "
          "self_rise_K total_coupling_rise_K energy_error_fraction".split(), heat)
    ledger = []
    peak = circuit(None, squares, ledger)
    comparisons = [circuit(n, squares, ledger) for n in FOILS]
    table(OUT/"monitor-corners.csv", ["monitor_um", "monitor_mOhm", "path", *HEAD], ledger)
    # Include injected faults as well as normal operation in the drive peak.
    mission_files = ("results/ag-new.csv", "results/ag-plan.csv")
    drives = []
    for file in mission_files:
        with (ROOT/file).open(encoding="utf8") as f:
            drives.extend((float(r["peak_pack_A"]),r["group"],int(r["seed"]))
                          for r in csv.DictReader(f))
    drive_A, group, seed = max(drives)
    mission = dict(cases=len(drives), peak_A=drive_A, group=group, seed=seed)
    current = peak["highest_accepted_A"]
    if max(drive_A, current) > LIMIT_A:
        raise ValueError("The operating peak exceeds the N01 design case. Review the controller and load.")
    controls = []
    for reading in (4.45, 4.45125, 4.5, 5.65):
        ms, state = pulse_test(dict(shunt_V=11.2, pack_A=reading), three_series=True)
        controls.append(dict(reading_A=reading, state=TRIPS[state], trip_ms=ms))
    rows = []
    limits = {}
    for nominal in FOILS:
        for ratio in (1.,.8):
            for temp in (60, HOT, 85):
                pair = squares * sheet_ohm(nominal*ratio, temp) * 1000
                spare = BUDGET - PACKAGE - pair
                total = PACKAGE + pair + JOINT_PAIR
                for name,amps in (("accepted",current),("ceiling",LIMIT_A),("overload",5.65)):
                    rows.append([nominal, ratio, temp, name, amps, pair, pair*amps, pair*amps**2,
                                 spare, total, BUDGET-total, total*amps, total*amps**2])
                if temp==HOT and ratio==.8:
                    fine = [r for r in heat if r[1:4]==[nominal,ratio,.0125]]
                    limits[str(nominal)] = dict(copper_mOhm=pair, allowance_mOhm=spare,
                        path_mOhm=total, margin_mOhm=BUDGET-total, copper_drop_mV=pair*LIMIT_A,
                        copper_loss_mW=pair*LIMIT_A**2, self_rise_K=max(r[7] for r in fine),
                        full_coupling_rise_K=max(r[8] for r in fine))
    table(OUT/"monitor-load.csv",
          "nominal_um copper_ratio temp_C case current_A copper_mOhm copper_mV copper_mW "
          "available_mOhm estimated_path_mOhm margin_mOhm path_mV path_mW".split(),rows)
    required = squares*sheet_ohm(1,HOT)*1000/(BUDGET-PACKAGE-JOINT_PAIR)/.8
    selected = min(n for n in FOILS if n>=required)
    if selected!=COPPER_UM:
        raise ValueError("Monitor selection changed. Review the board stack and build list.")
    data=dict(selected_um=selected, required_nominal_um=required, hot_C=HOT, copper_ratio=.8,
              budget_mOhm=BUDGET, package_typ_mOhm=PACKAGE, joint_pair_assumed_mOhm=JOINT_PAIR,
              ceiling_A=LIMIT_A, peak_pin_A=maximum_share*LIMIT_A, duration_ms=WINDOW_S*1000,
              adverse=limits, controller=controls, acceptance_model=peak, missions=mission,
              comparison=comparisons, physical_checks=0)
    # A separate report digest lets electrical edits invalidate the load
    # study without forcing a photorealistic rebuild for unchanged geometry.
    inputs = (*mission_files,"electronics/monitor/Monitor.kicad_pcb","exports/cam/monitor/Monitor-job.gbrjob",
              "monitor_load.py","monitor_board.py","monitor_copper.py","compact_bus.py",
              "compact_power.py","ag_power.py","ag_profile.py","harness_check.py",
              "src/control.h","src/monitor.h","results/af-plane.json",
              "results/monitor-corners.csv","results/monitor-pulse.csv","results/monitor-load.csv")
    data["sources"] = {p:stamp(ROOT/p) for p in inputs}
    save("monitor-load.json",data)
    print("N01 selection (um)", selected, "adverse cases", limits)


if __name__=="__main__":
    run()
