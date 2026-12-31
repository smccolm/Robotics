"""BB verification of slow-clock backup against the compact control loop."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess

from timing_study import compile_board,ROOT,OUT,table,plan,FIELDS as SCAN

FIELDS=("case rc_hz phase_us pad_delay_us ready hold scan_us budget_us last_feed_us "
        "reset_us release_us enabled inhibit feeds rises failed tripped lag_us").split()


def compile_trials(prototype=False):
    (ROOT/".cache").mkdir(exist_ok=True)
    with TemporaryDirectory(dir=ROOT/".cache") as d:
        exe=compile_board(Path(d),False,rtc=True,prototype=prototype)
        s=subprocess.check_output([exe,"rtc"],cwd=d,text=True)
        rows=[ln.split(",") for ln in s.splitlines()]
        assert all(len(r)==len(FIELDS) for r in rows)
        scans=[]
        train=subprocess.check_output([exe,"train"],cwd=d,text=True)
        if not prototype:
            names,cases=plan()
            # The separate reset fixture handles loss of interrupt service.
            live=[(n,q) for n,q in zip(names,cases) if not q[6]]
            data="".join(" ".join(map(str,q[:-1]))+" 0\n" for n,q in live)
            out=subprocess.check_output([exe],input=data,cwd=d,text=True)
            scans=[[n,*r.split(",")] for (n,q),r in zip(live,out.splitlines(),strict=True)]
            assert all(len(s)==1+len(SCAN) for s in scans)
        return rows,train,scans


def run():
    earlier,_,_=compile_trials(True)
    table(OUT/"bb-initial.csv",FIELDS,earlier)
    rows,train,scans=compile_trials()
    table(OUT/"bb-scans.csv",["group",*SCAN],scans)
    table(OUT/"bb-watchdog.csv",FIELDS,rows)
    header=(OUT/"ax-run-compact.csv").read_text().splitlines()[0].split(",")
    table(OUT/"bb-healthy.csv",header,[r.split(",") for r in train.splitlines()])


if __name__=="__main__":run()
