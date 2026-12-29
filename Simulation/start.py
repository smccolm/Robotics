"""Prepare a local environment on the first run, then launch TitanBot."""

import argparse
import os
from pathlib import Path
import shutil
import subprocess
import venv

BASE = Path(__file__).resolve().parent
ENV = BASE / ".venv"
PYTHON = ENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def run(*args):
    subprocess.run(args, cwd=BASE, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--setup-only", action="store_true")
    parser.add_argument("--rebuild", action="store_true", help="refresh dependencies and mesh")
    parser.add_argument("--manual", action="store_true")
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    if not PYTHON.is_file():
        venv.create(ENV, with_pip=True)
    if (
        args.rebuild
        or subprocess.call([PYTHON, "-c", "import mujoco, OCP, numpy"], stderr=subprocess.DEVNULL) != 0
    ):
        run(PYTHON, "-m", "pip", "install", "-r", "requirements.txt")
    if args.rebuild or not (BASE / "node_modules/three/build/three.module.min.js").is_file():
        npm = shutil.which("npm.cmd" if os.name == "nt" else "npm")
        if not npm:
            raise SystemExit("Install Node.js with npm for the local three.js renderer.")
        run(npm, "ci", "--ignore-scripts", "--no-audit", "--no-fund")
    if args.rebuild or not (BASE / "assembly.bin").is_file():
        run(PYTHON, "assembly.py", "--fetch")
    if not args.setup_only:
        options = ["--port", str(args.port)]
        if args.manual:
            options.append("--manual")
        if args.no_browser:
            options.append("--no-browser")
        try:
            run(PYTHON, "run.py", *options)
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
