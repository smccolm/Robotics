"""Prepare the shared transport, geometry and local fonts, then open the exhibit."""

import os
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
LINK = HERE.parent / "Network and Telemetry"
SIM = HERE.parent / "Simulation"
PYTHON = LINK / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def main():
    subprocess.run([sys.executable, LINK / "start.py", "--setup-only"], check=True)
    if (
        not (SIM / "assembly.bin").exists()
        or not (SIM / "node_modules/three/build/three.module.min.js").exists()
    ):
        subprocess.run([sys.executable, SIM / "start.py", "--setup-only"], check=True)
    if not all(
        (
            HERE / f"node_modules/@fontsource-variable/{font}/files/{font}-latin-wght-normal.woff2"
        ).is_file()
        for font in ("inter", "space-grotesk")
    ):
        npm = shutil.which("npm.cmd" if os.name == "nt" else "npm")
        if not npm:
            raise SystemExit("Install Node.js with npm to prepare the exhibit fonts.")
        subprocess.run([npm, "ci", "--ignore-scripts", "--no-audit", "--no-fund"], cwd=HERE, check=True)
    if sys.argv[1:] != ["--setup-only"]:
        try:
            sys.exit(subprocess.call([PYTHON, HERE / "host.py", *sys.argv[1:]]))
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
