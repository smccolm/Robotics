"""Measure rotations from the encoded N or O film. Read the head at station 1 and
the unobstructed tool witness on the remaining eight insertions."""

import subprocess
import numpy as np
from design import ROOT
from wheel_video_check import record
from wheel_motion import FPS, loader, spindle
import sys


def observed(i):
    if not i:
        t0, t1, aim, view, radius, z = (
            42.0,
            45.1,
            (-14, 24.8, 14),
            (-0.15, 0.81, 1.0),
            10.5,
            17.56,
        )
        x, y = 710, 310
    else:
        start = loader(i) + 0.65
        t0, t1, aim, view, radius, z = (
            start + 0.95,
            start + 2.62,
            (-4, 7, 5),
            (-0.38, 0.48, 1),
            47,
            42.08,
        )
        x, y = 554, 330
    # No use of screw or handle phase. Only the translational motion of
    # the centre is used to compensate for the axial feed.
    v = view / np.linalg.norm(view)
    right = np.cross([0, 1, 0], v)
    right /= np.linalg.norm(right)
    screen = np.stack([right, np.cross(right, v)]) * 450 / radius
    c = np.sqrt(0.5)
    basis = screen @ np.array([[c, 0, -c], [0, 1, 0], [c, 0, c]])
    origin = np.array([800 - x, 450 - y]) + screen @ (np.array([0, 24.8, 0]) - aim)
    first = int(np.floor(t0 * FPS))
    last = int(np.ceil(t1 * FPS))
    total = last - first + 1
    movie = subprocess.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-ss",
            str(first / FPS),
            "-i",
            str(ROOT / "renders" / (STEM + "-assembly.mp4")),
            "-vf",
            f"crop=200:200:{x}:{y}",
            "-frames:v",
            str(total),
            "-pix_fmt",
            "rgb24",
            "-f",
            "rawvideo",
            "-",
        ]
    )
    frames = np.frombuffer(movie, dtype=np.uint8).reshape(total, 200, 200, 3)
    yy, xx = np.mgrid[0:200, 0:200]
    pixels = np.vstack([xx.ravel() + 0.5, yy.ravel() + 0.5])
    angles = []
    for k, image in enumerate(frames):
        pose = spindle((k + first) / FPS, i)
        centre = origin + basis[:, 2] * (z + pose.z + (pose.clearance if i else 0))
        X, Y = np.linalg.inv(basis[:, :2]) @ (pixels - centre[:, None])
        R = np.hypot(X, Y)
        rgb = image.reshape(-1, 3).astype(float)
        dark = (rgb[:, 0] < 65) & (rgb[:, 2] > rgb[:, 0] + 4)
        mask = dark & (R > (0.6 if i else 1.04)) & (R < (2.58 if i else 1.42))
        if mask.sum() < (12 if i else 80):
            angles.append(np.nan)
        else:
            angles.append(np.arctan2(Y[mask].mean(), X[mask].mean()))
    return np.array(angles)


def measure(angles):
    (indices,) = np.nonzero(np.isfinite(angles))
    if len(indices) < 2 or indices[0] != 0 or indices[-1] != len(angles) - 1:
        raise ValueError("Missing start or end witness")
    gap = np.diff(indices)
    phase = np.unwrap(angles[indices])
    delta = np.degrees(np.diff(phase))
    turns = (phase[-1] - phase[0]) / (2 * np.pi)
    # Count no more than 3 hidden frames. At even 40 degrees/frame, a
    # four-interval gap remains below the half-turn ambiguity threshold.
    if (
        gap.max() > 4
        or np.any(delta >= 0)
        or (-delta / gap).max() >= 40
        or abs(turns + 5) > 0.01
    ):
        raise ValueError(
            (
                "Unverified axle motion",
                turns,
                gap.max(),
                delta.max(),
                (-delta / gap).max(),
            )
        )
    return [
        len(angles),
        len(indices),
        int(gap.max() - 1),
        round(float(turns), 5),
        round(float((-delta / gap).max()), 3),
    ]


STEM = "rolling" if "--rolling" in sys.argv else "wheel"


def verify():
    rows = []
    for i in range(9):
        row = [i + 1, "screw head" if not i else "hex handle", *measure(observed(i))]
        print(row, flush=True)
        rows.append(row)
    record(
        STEM,
        "-axle-video",
        "station witness frames visible longest_gap_frames measured_turns max_visible_deg_per_frame",
        rows,
    )


if __name__ == "__main__":
    verify()
