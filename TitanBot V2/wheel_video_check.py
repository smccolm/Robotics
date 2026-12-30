"""Track the black driver mark in the encoded movie, independently of tool phase.
Use predicted camera and handle centre only. Unwrap the angle measured from pixels.
"""

import subprocess as sp
import sys
from hashlib import sha256
from design import ROOT, OUT, save, table
import numpy as np
from wheel_motion import screw, FPS, ORDER


STEM = "rolling" if "--rolling" in sys.argv else "wheel"


def record(stem, suffix, headings, rows):
    """Bind each measurement to the encoded film and its chapter timings."""
    name = stem + suffix
    data = OUT / (name + ".csv")
    table(data, headings.split(), rows)
    files = [
        ROOT / "renders" / (stem + "-assembly.mp4"),
        ROOT / "web" / (stem + "-chapters.json"),
        data,
    ]
    save(
        name + ".json",
        {
            "sha256": {
                f.relative_to(ROOT).as_posix(): sha256(f.read_bytes()).hexdigest()
                for f in files
            },
            "frames_per_second": FPS,
            "stations": len(rows),
        },
    )


def verify():
    p = sp.Popen(
        [
            "ffmpeg",
            "-v",
            "error",
            "-ss",
            "8",
            "-i",
            str(ROOT / "renders" / (STEM + "-assembly.mp4")),
            "-t",
            "28",
            "-pix_fmt",
            "rgb24",
            "-f",
            "rawvideo",
            "-",
        ],
        stdout=sp.PIPE,
    )
    view = np.array([0.72, -0.48, -0.73])
    view = view / np.linalg.norm(view)
    right = np.cross([0, 1, 0], view)
    right /= np.linalg.norm(right)
    up = np.cross(view, right)
    R = np.stack([right, -up])
    rows = []
    for n, i in enumerate(ORDER):
        angles = []
        for frame in range(240 + 174 * n, 240 + 174 * (n + 1)):
            raw = p.stdout.read(1600 * 900 * 3)
            if not raw:
                break
            pose = screw(frame / FPS, i)
            u = frame / FPS - 7 - 5.8 * n
            # Include a fully stationary sample on each side of the threaded travel.
            if u < 1.05 - 1 / FPS or u > 5.30 + 1 / FPS:
                continue
            img = np.frombuffer(raw, dtype=np.uint8).reshape(900, 1600, 3)
            scale = 450 / (15.5 if i == 0 else 23.0)
            centre = np.array([800, 450]) + scale * R @ np.array(
                [0, 1, pose.z * 0.22 + 16 - 42.08 - pose.clearance]
            )
            side = round(3.4 * scale)
            x, y = np.floor(centre).astype(int)
            if y - side <= 72 or y + side > 767:
                continue
            pixels = img[y - side : y + side, x - side : x + side].astype(float)
            yy, xx = np.mgrid[y - side : y + side, x - side : x + side]
            X, Y = (
                np.linalg.inv(R[:, :2])
                @ np.vstack(
                    (xx.ravel() + 0.5 - centre[0], yy.ravel() + 0.5 - centre[1])
                )
                / scale
            )
            mask = (
                (np.hypot(X, Y) < 2.62)
                & (np.hypot(X, Y) > 0.6)
                & (
                    (pixels[..., 0] < 92) & (pixels[..., 2] > pixels[..., 0] + 5)
                ).ravel()
            )
            if mask.sum() < 15:
                continue
            angles.append(np.arctan2(Y[mask].mean(), X[mask].mean()))
        a = np.unwrap(angles)
        deg = np.diff(a) * 180 / np.pi
        turns = (a[-1] - a[0]) / (2 * np.pi)
        rows.append(
            [i + 1, len(a), round(turns, 5), round(min(deg), 3), round(max(deg), 3)]
        )
        print(rows[-1], flush=True)
        assert (
            len(a) >= 129 and abs(turns - 13) < 0.01 and min(deg) > -2 and max(deg) < 45
        )
    p.stdout.close()
    assert p.wait() == 0
    record(
        STEM,
        "-video",
        "station samples measured_turns min_delta_deg max_delta_deg",
        rows,
    )


if __name__ == "__main__":
    verify()
