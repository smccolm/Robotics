"""Bootstrap the live console without altering the simulator's dependencies."""

import os
from pathlib import Path
import subprocess
import sys
import venv

BASE = Path(__file__).resolve().parent
ENV = BASE / ".venv"
PYTHON = ENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def main():
    if not PYTHON.is_file():
        venv.create(ENV, with_pip=True)
    deps = BASE / "requirements.txt"
    version = deps.read_text(encoding="utf-8").strip().split("==")[1]
    if subprocess.call(
        [PYTHON, "-c", "import aiohttp,sys;sys.exit(aiohttp.__version__!=sys.argv[1])", version],
        stderr=subprocess.DEVNULL,
    ):
        subprocess.run([PYTHON, "-m", "pip", "install", "-r", deps], check=True)
    if sys.argv[1:] == ["--setup-only"]:
        return
    try:
        sys.exit(subprocess.call([PYTHON, BASE / "server.py", *sys.argv[1:]]))
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
