"""All registered wheels under the same low damping challenge as the selected replays."""

from concurrent.futures import ProcessPoolExecutor
from collections import Counter
from itertools import product
import numpy as np
from design import OUT, table
from seat_response import response, st
from buffered import FIT, N


def challenge(seed):
    broad, narrow = [
        np.load(st.CACHE / f"keyed-{beam}-{seed}.npy", allow_pickle=False)
        for beam in ("broad", "narrow")
    ]
    inputs = (
        [("both", broad)]
        if np.array_equal(broad, narrow)
        else [("broad", broad), ("narrow", narrow)]
    )
    samples = []
    for name, f in inputs:
        for zeta, pad in product((0.05, 0.10, 0.15), (44.0, 45.0, 46.0, 50.0, 55.0)):
            cases = [
                response(f[:, j], q, p, k, pad, zeta, keyed=True)
                for j, (q, p) in enumerate(
                    zip(st.springs(seed), st.h.stack(seed), strict=True)
                )
                for k in st.CORNERS
            ]
            samples.append(
                [
                    seed,
                    name,
                    zeta,
                    pad,
                    len(cases),
                    max(r[1] for r in cases),
                    max(r[6] for r in cases),
                    max(r[7] for r in cases),
                    min(r[8] for r in cases),
                    int(all(r[-1] for r in cases)),
                ]
            )
    return samples


if __name__ == "__main__":
    start = FIT["keyed"][0]
    with ProcessPoolExecutor(12) as pool:
        rows = [
            r for batch in pool.map(challenge, range(start, start + N)) for r in batch
        ]
    table(
        OUT / "keyed-damping.csv",
        "seed beam zeta pad_N_mm checks shoulder_N lift_mm compression_mm stop_gap_mm pass".split(),
        rows,
    )
    print(Counter((r[2], r[3], r[-1]) for r in rows))
