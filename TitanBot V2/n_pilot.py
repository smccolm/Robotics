"""Compare strafe changes on the same M mission extremes and three time steps."""

from concurrent.futures import ProcessPoolExecutor
from collections import Counter
from lot_study import compare
from validation import read
from buffered import M
from design import OUT, table


def run():
    jobs = []
    for tag in M:
        rows = read(tag + "-broad")
        ids = {
            min(range(len(rows)), key=lambda i: float(rows[i][f]))
            for f in ("forward_m", "strafe_m", "yaw_rad")
        }
        if tag == "screened":
            ids.add(111)
        for i in sorted(ids):
            jobs.extend((tag, i, m, t) for m in (5, 7, 8, 9) for t in (1.0, 0.5, 0.25))
    with ProcessPoolExecutor(9) as pool:
        results = [a for a, _ in pool.map(compare, jobs)]
    table(OUT / "strafe-pilot.csv", list(read("lot-turns")[0]), results)
    print(Counter((r[2], r[-1]) for r in results))
    for m in (5, 7, 8, 9):
        p = [r for r in results if r[2] == m]
        print(
            m, min(r[5] for r in p), min(r[6] for r in p), max(max(r[7:11]) for r in p)
        )


if __name__ == "__main__":
    run()
