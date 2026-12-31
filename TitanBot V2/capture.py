"""Passive bench capture. Reading a trace cannot connect to a robot or qualify a build."""

import hashlib
import json
import math
import re
from datetime import datetime, timezone
from pathlib import Path

from protocol import TRIPS

DIRECTORY = Path(__file__).resolve().parent / "bench/captures"
FIELDS = "ms age session seq trip brake run_ok fault_n bus_ok V A C cm ticks fan gyro_ok gz_raw mag_ok mag_xy".split()
COOLING = ("cool_req", "rpm", "cool_ok", "temp_ok", "rise_C")
MASK = 0xFFFFFFFF


def validate(d):
    if not isinstance(d, dict) or not all(k in d for k in FIELDS):
        return False

    def integer(x, maxval=MASK, minval=0):
        return type(x) is int and minval <= x <= maxval

    def vector(k, n, minimum, maximum):
        a = d[k]
        return isinstance(a, list) and len(a) == n and all(integer(x, maximum, minimum) for x in a)

    return (
        all(integer(d[k]) for k in ["ms", "session", "age", "seq", "fan"])
        and d["session"] > 0
        and (not ({"wire","late"} & d.keys()) or (integer(d.get("wire"),3,3) and integer(d.get("late"))))
        and ("return_lock" not in d or integer(d["return_lock"],1))
        and ("sensor_ms" not in d or (integer(d["sensor_ms"]) and
             ((d["ms"]-d["sensor_ms"])&MASK)<0x80000000))
        and integer(d["trip"], len(TRIPS) - 1)
        and (not any(k in d for k in COOLING) or (
            integer(d.get("rpm"), 65535)
            and type(d.get("rise_C")) in (int,float) and abs(d["rise_C"])<1e6
            and all(integer(d.get(k), 1) for k in ("cool_req","cool_ok","temp_ok"))
        ))
        and ("jaw_phase" not in d or (
            "guard" in d and integer(d["jaw_phase"],6,1)
            and (d["jaw_phase"] not in (4,5,6) or d["trip"]==1 and d["brake"]==0)
            and (d["jaw_phase"] not in (1,3) or d["trip"]!=1)
        ))
        and ("guard" not in d or (
            type(d.get("local_C")) is list and len(d["local_C"])==10
            and type(d["guard"]) is list and len(d["guard"])==8
            and integer(d["guard"][0],8) and integer(d["guard"][6],2)
            and all(type(v) in (int,float) and abs(v)<=1300 for v in d["guard"][1:])
            and 0<=d["guard"][1]<=662 and 0<=d["guard"][2]<=1200
            and 0<=d["guard"][4]<=80 and 0<=d["guard"][7]<=55.04
            and (d["trip"]!=1 or d["guard"][0]==0)
        ))
        and ("local_C" not in d or (
            d.get("cool_req")==1 and type(d["local_C"]) is list and len(d["local_C"]) in (5,10)
            and all(type(t) in (int,float) and -10<=t<=70 for t in d["local_C"])
            and abs(max(d["local_C"])-d["rise_C"])<0.02
            and (not d["temp_ok"] or len(d["local_C"])==5 or all(
                abs(d["local_C"][i]-d["local_C"][i+5])<=8.01 for i in range(5)
            ))
        ))
        and all(
            integer(d[k], 1) for k in ["brake", "run_ok", "fault_n", "bus_ok", "gyro_ok", "mag_ok"]
        )
        and all(type(d[k]) in (int, float) and abs(d[k]) < 1e6 for k in ["V", "A", "C", "cm"])
        and integer(d["gz_raw"], 32767, -32768)
        and vector("ticks", 4, 0, MASK)
        and vector("mag_xy", 2, -32768, 32767)
    )


class Recorder:
    """Pre-reserve an exclusive output. Defer disk writes until control has ended."""

    def __init__(self, run, directory=DIRECTORY, limit=12000):
        if not re.fullmatch("[a-zA-Z0-9][a-zA-Z0-9_-]{0,47}", run):
            raise ValueError("Choose a short alphanumeric run ID")
        directory.mkdir(parents=True, exist_ok=True)
        self.path = directory / ("run-" + run + ".jsonl")
        self.rows = []
        self.limit = limit
        self.invalid = self.dropped = 0

    def __enter__(self):
        self.start = datetime.now(timezone.utc).isoformat()
        self.file = self.path.open("x", encoding="utf-8")
        return self

    def add(self, now, report, accepted):
        if not validate(report):
            self.invalid += 1
        elif len(self.rows) >= self.limit:
            self.dropped += 1
        else:
            self.rows.append(
                dict(host_s=now, accepted=accepted, telemetry={k: report[k] for k in [*FIELDS,*COOLING,'local_C','guard','jaw_phase','wire','late','return_lock','sensor_ms'] if k in report})
            )

    def __exit__(self, kind, *_):
        with self.file as stream:
            for obj in [
                dict(format="T2C-1", start_utc=self.start),
                *self.rows,
                dict(
                    rows=len(self.rows),
                    invalid=self.invalid,
                    dropped=self.dropped,
                    closed=kind is None,
                ),
            ]:
                stream.write(json.dumps(obj, allow_nan=False, separators=(",", ":")) + "\n")
        if self.path.parent == DIRECTORY:
            print("Saved", self.path.name, "invalid", self.invalid, "dropped", self.dropped)


def tachometer(samples):
    """B20, two falling edges per revolution. Unsigned clock/counter deltas.
    Check non-overlapping windows, discarding any interval with missing reports.
    """
    start = samples[0]
    last = start
    windows = []
    gaps = 0
    for current in samples[1:]:
        if ((current["ms"] - last["ms"]) & MASK) >= 150:
            gaps += 1
            start = current
        last = current
        dt = (current["ms"] - start["ms"]) & MASK
        if dt < 500:
            continue
        edges = (current["fan"] - start["fan"]) & MASK
        rpm = edges * 30000 / dt
        windows.append(dict(end_ms=current["ms"], duration_ms=dt, edges=edges, rpm=round(rpm, 1)))
        start = current
    return dict(
        windows=windows,
        gaps=gaps,
        no_edges=sum(r["edges"] == 0 for r in windows),
        interpretation="Rotation signal only. Verify airflow independently.",
    )


def inspect(path):
    data = path.read_bytes()
    lines = [json.loads(r) for r in data.splitlines()]
    if (
        len(lines) < 3
        or lines[0].get("format") != "T2C-1"
        or lines[-1].get("rows") != len(lines) - 2
    ):
        raise ValueError("Missing, empty or truncated capture")
    meta = lines[-1]
    gaps = []
    intervals = []
    states = []
    seen = []
    bad = []
    last = None
    for row in lines[1:-1]:
        d = row["telemetry"]
        t = row["host_s"]
        if not validate(d) or not math.isfinite(t) or type(row["accepted"]) is not bool:
            raise ValueError("Malformed telemetry record")
        if not row["accepted"]:
            continue
        if last is not None:
            gap = (t - last) * 1000
            if gap < 0:
                raise ValueError("Host time reversed")
            gaps.append(gap)
            elapsed = (d["ms"] - seen[-1]["ms"]) & MASK
            if not 0 < elapsed < 0x80000000:
                raise ValueError(
                    "Controller time reversed or restarted. Inspect each boot independently"
                )
            intervals.append(elapsed)
        if not seen or d["trip"] != seen[-1]["trip"] or d["brake"] != seen[-1]["brake"]:
            states.append(
                dict(
                    ms=d["ms"],
                    state=TRIPS[d["trip"]],
                    braking=bool(d["brake"]),
                    command_age_ms=d["age"],
                )
            )
        # Compact wire v3 identifies the guarded 3S build. The legacy capture
        # schema does not identify the board, so retain its original 2S screen.
        minimum,maximum=(10.10,12.775) if d.get("wire")==3 else (6.4,8.55)
        if d["trip"] == 1 and (
            not all(d[k] for k in ["run_ok", "fault_n", "bus_ok"])
            or d["age"] >= 160
            or not minimum <= d["V"] <= maximum
            or abs(d["A"]) > 4.5
            or d["C"] > 72
            or (d.get("cool_req") and (not d["cool_ok"] or not d["temp_ok"] or d["C"] >= 65 or d["rise_C"] >= (62 if "local_C" in d else 61)))
        ):
            bad.append(d["ms"])
        last = t
        seen.append(d)
    if len(seen) < 2:
        raise ValueError("Too few accepted samples")
    flags = []
    if len({r.get("wire",2) for r in seen})!=1:
        raise ValueError("Mixed command protocols in capture")
    if not meta["closed"] or meta["invalid"] or meta["dropped"]:
        flags.append("incomplete acquisition")
    if max(gaps) >= 150 or max(intervals) >= 150:
        flags.append("return gap")
    if bad:
        flags.append("armed outside expected limits")
    if not any(d["trip"] == 1 for d in seen):
        flags.append("no observed armed state")
    if seen[-1]["trip"] == 1 or seen[-1]["brake"]:
        flags.append("no final inhibited sample")
    if len(seen) < meta["rows"]:
        flags.append("rejected reports")
    return dict(
        scope="Telemetry only. No physical qualification verdict.",
        sha256=hashlib.sha256(data).hexdigest(),
        accepted=len(seen),
        acquisition=meta,
        wire=seen[0].get("wire",2),
        late_delta=((seen[-1]["late"]-seen[0]["late"]) & MASK) if "late" in seen[0] else None,
        max_armed_age_ms=max((r["age"] for r in seen if r["trip"]==1),default=None),
        flags=flags,
        armed_excursions_ms=bad,
        host_gap_ms=round(max(gaps), 3),
        controller_gap_ms=max(intervals),
        minimum_V=min(r["V"] for r in seen),
        peak_abs_A=max(abs(r["A"]) for r in seen),
        peak_C=max(r["C"] for r in seen),
        encoder_edges=[(b - a) & MASK for a, b in zip(seen[0]["ticks"], seen[-1]["ticks"])],
        fan_edges=(seen[-1]["fan"] - seen[0]["fan"]) & MASK,
        tachometer=tachometer(seen),
        transitions=states,
    )


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    print(json.dumps(inspect(parser.parse_args().path), indent=2))
