"""Failures remain visible even when nominal component demands improve."""
import csv
import json
import math
from .landing_cad import OUT, CAD, HERE
from .landing import PIN, STATIC
from . import viewer_release

def envelope(rows):
    def maxat(key,values):
        r=max(values,key=lambda x:float(x[key]))
        return [float(r[k]) for k in (key,"tilt_deg","phase_deg")]
    return {key:maxat(key,rows) for key in rows[0] if key not in ("trial","mode","tilt_deg","phase_deg")}

def read(stem):
    with (OUT/(stem+".csv")).open() as f:
        return list(csv.DictReader(f))

def check():
    fit=json.loads((OUT/"backed"/"fit.json").read_text())
    rings=json.loads((OUT/"rib-fit.json").read_text())
    travel=json.loads((OUT/"travel.json").read_text())
    static=read("rolling")
    from .post import LIP,TOP
    controls=json.loads((OUT/"control.json").read_text())
    coupled={}
    for family in ("rib","wide"):
        cases=[r for r in read(family+"-coupled") if r["mode"]=="corner"]
        tests={}
        for h in (".285",".22",".17"):
            for law in ("True","False"):
                group=[r for r in cases if float(r["mesh_mm"])==float(h) and r["nonlinear"]==law]
                worst_case=max(group,key=lambda r:float(r["inside_MPa"]))
                tests[h+("-nonlinear" if law=="True" else "-linear")]=dict(
                    tilt=float(worst_case["tilt_deg"]),inboard_MPa=float(worst_case["inside_MPa"]),
                    required_seat_reaction_N=max(float(r["preload_lower_N"]) for r in group),
                    compression=max(float(r["compression"]) for r in group))
        coupled[family]=tests
    damped={}
    for name in ("damped-linear","damped-nonlinear"):
        runs=[r for r in read(name) if r["mode"]=="corner"]
        side=max(float(r["stroke_mm"]) for r in runs if float(r["tilt_deg"])==90)
        damped[name]=dict(corner=envelope(runs),axial_travel_mm=side,
                          collision=any(v["inward_mm"]<=side for v in travel.values()))
    trials={}
    for stem in ("ribbed","nonlinear","open-linear","open-nonlinear"):
        rows=read(stem)
        trials[stem]={mode:envelope([r for r in rows if r["mode"]==mode])
                      for mode in ("free","level","corner")}
        trials[stem]["flat"]=envelope([r for r in rows if r["mode"]=="level" and float(r["tilt_deg"])==0.])
    refine=[r for r in read("rib-refine") if r["mode"]=="corner"]
    more={s:envelope([r for r in refine if r["trial"]==s]) for s in sorted(set(r["trial"] for r in refine))}
    full=[r for stem in trials for r in read(stem) if r["mode"]=="corner"]
    def worst(metric):
        return max(r[metric][0] for r in (*more.values(),*(x["corner"] for x in trials.values())))
    # Nominal joint screens on the EXISTING H4195. The 6.20 mm neck is
    # a solid circle. This is already optimistic about the key root.
    load_radial=max(float(s["mount_N"]) for s in full if float(s["tilt_deg"])==0)
    load_axial=max(float(s["mount_N"]) for s in full if float(s["tilt_deg"])==90)
    moment=load_radial*10.8
    neck=32*moment/(math.pi*6.20**3)
    # Separate full pull-out bound on the M1.6 runout. In compression
    # the force should bypass this fastener. The actual share is unknown.
    tie=load_axial/(math.pi/4*(1.6-1.22686*.35-.05)**2)
    joint=dict(previous_H1150_pass=neck*1.05<725.,proposed_H900_MPa=1276.,radial_N=load_radial,axial_N=load_axial,neck_MPa=neck,
               pullout_if_unrestrained_MPa=tie,nominal_station_travel_mm=load_axial/300.)
    def drift(name,keys):
        return max(abs(more[name][key][0]/more["nominal"][key][0]-1) for key in keys)
    finer=max(v["inboard_MPa"] for v in coupled["rib"].values())
    change=max(abs(coupled["rib"][".22-"+k]["inboard_MPa"]/
                   coupled["rib"][".17-"+k]["inboard_MPa"]-1) for k in ("linear","nonlinear"))
    limits={r["name"]:(float(r["z_min"]),float(r["z_max"])) for r in read("extents")}
    gates={
        "detached_spindle_within_impact_envelope":limits["L35_H900"][0]>=limits["L33"][0] and
                                                  limits["L35_H900"][1]<=limits["L34"][1],
        "axle_yield_screen":worst("axle_MPa")*1.05<PIN,
        "sleeve_yield_screen":worst("sleeve_MPa")*1.05<PIN,
        "bushing_static_screen":worst("pressure_MPa")*1.05<STATIC,
        "bushing_impact_rating":"unverified",
        "core_section_screen":worst("core_MPa")*1.05<980.,
        "no_pad_bottoming":worst("compression")<1.,
        "flange_yield_screen":max(finer,worst("inside_MPa"),worst("outside_MPa"))*1.05<PIN,
        "flange_mesh_change_under_5_percent":max(change,drift("middle flange mesh",("inside_MPa","outside_MPa")))<.05,
        "roller_mesh_time_contact_change_under_5_percent":max(drift(n,("axle_MPa","pressure_MPa"))
             for n in ("middle flange mesh","half time and stroke","denser surface"))<.05,
        "L35_neck_screen":neck*1.05<1276.,
        "M1_6_pullout_bound":tie*1.05<1276.,
        "original_gearbox_and_retention":"unverified",
        "thrust_and_locking":"unverified",
        "axial_travel_if_station_moves_relative_to_AH01":all(
            v["inward_mm"]>joint["nominal_station_travel_mm"] for v in travel.values()) if len(travel)==4 else "unverified",
        "dynamic_wire_clearance":"unverified",
        "preload_and_bond_strength":"unverified",
        "level_rolling_floor_clearance":min(float(r["band_clearance_mm"]) for r in static if r["trial"]=="rib")>0,
        "inertia_course":controls["9"]["passed"],
        "recessed_roller_screws":LIP-TOP>=.21999,
        "paths_and_register":all(all(int(r["pass"])==1 for r in read("backed/"+file)) for file in ("paths","register")),
        "guard_assembly":all(v["cross_thread_mm3"]>1 and max(v[str(t)] for t in (5.,4.25,2.5,.125,0.))<1e-5
                             for v in rings["mating"].values()),
        "static_tread_clearance":fit["clearance"][1]>=1 and all(r["band_tread_mm"]>=1.08
                                                                 for r in rings["mating"].values()),
        "loaded_tread_clearance":"unverified",
        "hardware_drop":"unverified"}
    result=dict(decision="PASS" if all(v is True for v in gates.values()) else "HOLD",
           gates=gates,assumed_joint=joint,refinement=more,results=trials,travel=travel,
           flange_refinements=coupled,ideal_damper_only=damped,
           inputs=viewer_release.keyset([*sorted(CAD.glob("*.step")),OUT/"FL-trial.step",
            *sorted(HERE.glob("landing*.py")),HERE/"drop.py",HERE/"post.py",
            HERE.parent/"rolling_paths.py",OUT/"rib.csv",OUT/"ribbed.csv",OUT/"nonlinear.csv",
            OUT/"isolation.csv",OUT/"parts.csv",OUT/"rib-refine.csv",OUT/"backed"/"fit.json",OUT/"rib-fit.json",
            OUT/"extents.csv",OUT/"axial.csv",*sorted(OUT.glob("open-*.csv")),OUT/"inboard.csv",OUT/"control.json",OUT/"journal.csv",OUT/"travel.json",OUT/"rolling.csv",
            OUT/"damped-linear.csv",OUT/"damped-nonlinear.csv",*sorted(OUT.glob("wide-*.csv")),
            OUT/"wide-fit.json",OUT/"rib-coupled.csv",*sorted((OUT/"backed").glob("*.csv")),
            HERE/"cad"/"DriveStud.step",HERE/"cad"/"wheel"/"O03.step",
            HERE.parent/"fabrication"/"compact"/"O05.step"]))
    return result

if __name__=="__main__":
    data=check()
    (OUT/"decision.json").write_text(json.dumps(data,indent=2)+"\n")
    print(data["decision"],data["gates"],data["assumed_joint"])
