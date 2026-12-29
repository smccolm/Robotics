"""Reproduce selected observations without connecting to a robot or live Claver services."""
import argparse
import ast
import asyncio
import base64
from contextlib import nullcontext
import hashlib
import json
import math
import re
import shutil
import subprocess
import tarfile
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock
from urllib.request import urlopen
import xml.etree.ElementTree as ET
from zipfile import ZipFile

from parts import FILES, ROOT, SOURCES, find, meshes, pinned_file, table

CLUB_CODE = "https://docs.google.com/document/d/1e7465ODZHl65Phivnr5vN-Hs5qQ_0EuKrnhLZN94lb8/export?format=txt"


def path(project, filename):
    return pinned_file(find(project, filename))


def index():
    assert len(SOURCES) == 18 and len(FILES) == 231
    assert len(set((r["repository"], r["path"]) for r in FILES)) == len(FILES)
    for f in FILES:
        assert f["repository"] in SOURCES and re.fullmatch("[0-9a-f]{40}", f["git_blob"])
    v = table("videos.csv")
    assert len({item["id"] for item in v}) == len(v) == 59
    assert len({item["url"].split("&")[0] for item in v}) == len(v)
    for item in v:
        assert 0 <= int(item["reference_second"]) < int(item["seconds"])
        assert item["url"].endswith("&t=" + item["reference_second"] + "s")
        if item["id"][0] in "ST":
            assert 0 <= int(item["playback_second"]) < int(item["seconds"])
    assert {r["path"] for r in table("meshes.csv")} == {
        f["path"] for f in FILES if f["path"].lower().endswith(".stl")}
    print("Catalog consistent: 18 repositories, 231 selected files, 59 videos, 81 meshes")


def cad():
    results = meshes()
    assert results == table("meshes.csv")
    flags = sum(r["edges_once"] != "0" or r["edges_over_twice"] != "0" for r in results)
    assert flags == 14
    with ZipFile(path("TitanBot", "Master Assembly - V2.4 Prototype.FCStd")) as z:
        tree = ET.fromstring(z.read("Document.xml"))
    assert len(tree.findall("./Objects/Object[@type='PartDesign::Body']")) == 26
    assert not any(x.get("file") for x in tree.iter("XLink"))
    step = path("TitanBot", "Ep 8 - TitanBot - Integration Hardware - v2.5-Gearbox Bracket Shim.step")
    text = step.read_text(encoding="utf8")
    # These entity numbers refer to the pinned STEP only.
    for num, x in [(169, 17), (202, 9)]:
        assert f"#{num} = CYLINDRICAL_SURFACE('',#{num+1},1.5);" in text
        assert f"#{num+1} = AXIS2_PLACEMENT_3D('',#{num+2}," in text
        assert f"#{num+2} = CARTESIAN_POINT('',({x}.,-20.,0.));" in text
    bezel = path("TitanBot", "Ep 9 - TitanBot - Sensor Mounts - v2.5-Ultrasonic Sensor Bezel.step")
    text = bezel.read_text(encoding="utf8")
    centers = []
    for num in (527, 544):
        assert f"#{num} = CYLINDRICAL_SURFACE('',#{num+1},8.2);" in text
        assert f"#{num+1} = AXIS2_PLACEMENT_3D('',#{num+2}," in text
        coords = text.split(f"#{num+2} = CARTESIAN_POINT('',(", 1)[1].split(")", 1)[0]
        centers.append(tuple(map(float, coords.split(","))))
    assert math.isclose(math.dist(*centers), 26)
    print(f"81 meshes match, {flags} with unusual edge counts. TitanBot master, shim and bezel match.")


def shield():
    name = "L293D BlueTooth UNO Shield"
    netlist = path("Bluetooth-Sumobot", name + ".net").read_text(encoding="utf8")
    pcb = path("Bluetooth-Sumobot", name + ".kicad_pcb").read_text(encoding="utf8")
    nets = {}
    for section in netlist.split("(net (code ")[1:]:
        label = section.split("(name ", 1)[1].splitlines()[0][:-1].strip('"')
        nets[label] = set(re.findall(r"\(node \(ref (\w+)\) \(pin (\d+)\)", section))
    assert nets["/5(**)"] == {("U1", "15"), ("P4", "3")}
    assert nets["Net-(J3-Pad4)"] == {("U1", "14"), ("J3", "4")}
    assert nets["/4"] == {("P4", "4"), ("R1", "1"), ("R2", "2")}
    assert nets["Net-(J1-Pad4)"] == {("R1", "2"), ("J1", "4")}
    assert ("R2", "1") in nets["GND"]
    # The PCB uses the resistance values as the actual footprint references.
    for ref, pairs in [("U1", [(15, '"/5(**)"'), (14, '"Net-(J3-Pad4)"')]),
                       ("1K", [(1, "/4"), (2, '"Net-(J1-Pad4)"')]),
                       ("2K", [(2, "/4"), (1, "GND")])]:
        module = pcb.split(f"(fp_text reference {ref} ", 1)[1].split("(module ", 1)[0]
        for pin, net in pairs:
            pad = module.split(f"(pad {pin} ", 1)[1].split("(pad ", 1)[0]
            assert re.search(r"\(net \d+ " + re.escape(net) + r"\)", pad)
    print("Shield design files agree on D5 at U1.15 and the D4 resistor junction")


def vex(compare_online):
    with tarfile.open(path("Vex_2019_Shooter", "ShootRobot.vex")) as archive:
        item, = archive.getmembers()
        assert item.isfile()
        data = json.load(archive.extractfile(item))["files"]
    header = base64.b64decode(data["robot-config.h"]).decode()
    main = base64.b64decode(data["main.cpp"]).decode()
    other = path("Vex_2019_Shooter", "Shooter Code.vcs").read_text(encoding="utf8")
    ports = dict(re.findall(r"vex::motor (\w+) \(vex::PORT(\d+)", header))
    assert set(ports.values()) == set("1 2 5 6 9 10 11 12 16 19 20".split())
    assert set(re.findall(r"\b\w+Motor\d*\b", other)) - ports.keys() == {
        "SlideMotor", "LiftMotor", "LiftMotor2", "OpenMotor", "TiltMotor"}
    normalize = lambda s: re.sub(r"\s+", "", s)
    digest = hashlib.sha256(normalize(main).encode()).hexdigest()
    print("VEX packaged ports", ports)
    print("main.cpp without whitespace, SHA-256", digest)
    if compare_online:
        with urlopen(CLUB_CODE, timeout=30) as response:
            source = response.read().decode("utf-8-sig")
        assert normalize(source) == normalize(main) != normalize(other)
        print("Club listing matches packaged main.cpp ignoring whitespace")


def hardware():
    checks = ROOT / "checks"
    sketch = path("Bluetooth-Sumobot", "Bluetooth_Sumobot.ino")
    driver = path("AIP1640_LED_Matrix", "AIP1640_LED_Matrix.cpp")
    path("AIP1640_LED_Matrix", "AIP1640_LED_Matrix.h")
    inc = [checks, sketch.parent, driver.parent]
    with tempfile.TemporaryDirectory() as out:
        if shutil.which("cl"):
            cmd = ["cl", "/nologo", "/std:c++17", "/EHsc", *["/I" + str(p) for p in inc],
                   str(checks / "bench.cpp"), str(driver), "/Fe:bench.exe"]
        else:
            cxx = shutil.which("g++") or shutil.which("clang++")
            if not cxx:
                raise SystemExit("Use a Visual Studio developer prompt, g++ or clang++.")
            cmd = [cxx, "-std=c++17", *["-I" + str(p) for p in inc],
                   str(checks / "bench.cpp"), str(driver), "-o", "bench.exe"]
        subprocess.run(cmd, cwd=out, check=True)
        subprocess.run([str(Path(out) / "bench.exe")], cwd=out, check=True)


def methods(project, filename, name, *selected):
    """Load only reviewed method bodies, avoiding service imports and startup code."""
    source = path(project, filename)
    klass, = [n for n in ast.parse(source.read_bytes()).body
              if isinstance(n, ast.ClassDef) and n.name == name]
    klass.bases = []
    klass.body = [m for m in klass.body if getattr(m, "name", "") in selected]
    assert len(klass.body) == len(selected)
    unit = ast.Module(body=[klass], type_ignores=[])
    env = dict(json=json, IncomingMessage=object, GLib=SimpleNamespace(idle_add=lambda f, x: f(x)))
    exec(compile(unit, str(source), "exec"), env)
    return env[name]()


async def claver():
    dispatch, board = "Claver-Dispatch", "ClaverMessageBoard"
    router = methods(dispatch, "Router.py", "Router", "ingest_events")
    router.messageBus = AsyncMock()
    node = methods(dispatch, "Node.py", "Node", "on_message", "send_message_to_client")
    node.running, node.websocket = True, AsyncMock()
    connector = methods(board, "NodeConnector.py", "NodeConnector", "process_message", "send_data_to_gui")
    screen = methods(board, "ClaverMessageBoard.py", "ClaverMessageBoard", "messages_received")
    gui = methods(board, "GuiManager.py", "GuiManager", "process_message")
    local = methods(board, "Router.py", "Router", "process_message")
    connector.claver_message_board = screen
    screen._ClaverMessageBoard__gui_manager = gui
    gui._GuiManager__router = local
    handler = local._Router__system_messages = Mock()
    inner = {"type": "system", "value": "sample"}
    request = dict(channel_type="deliver", recipient="board-01", endpoint="client", message=inner)
    await router.ingest_events(None, json.dumps(request))
    call = router.messageBus.direct_message.await_args.kwargs
    assert call["recipient"] == "board-01"
    await node.on_message(SimpleNamespace(body=call["message"].encode(), process=nullcontext))
    forwarded, = node.websocket.send.await_args.args
    assert json.loads(forwarded) == dict(endpoint="client", message=inner)
    connector.process_message(forwarded)
    handler.process_message.assert_not_called()
    connector.process_message(json.dumps(inner))
    handler.process_message.assert_called_once_with(inner)
    connector.process_message(json.dumps({"type": "messages", "value": "sample"}))
    handler.process_message.assert_called_once()
    print("Claver system handler calls: wrapped 0, inner 1, messages 0")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O so checks are active.")
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--sources", action="store_true", help="Verify pinned files, meshes, VEX and Claver")
    p.add_argument("--club", action="store_true", help="Compare with the live public VEX document")
    p.add_argument("--cpp", action="store_true", help="Compile and run the Arduino host checks")
    args = p.parse_args()
    index()
    if args.sources:
        for f in FILES:
            pinned_file(f)
        cad()
        shield()
        asyncio.run(claver())
    if args.sources or args.club:
        vex(args.club)
    if args.cpp:
        hardware()
