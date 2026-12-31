"""Native controller ABI and wire packing. No network access."""

import hashlib
import os
import shutil
import subprocess
from tempfile import TemporaryDirectory
from ctypes import CDLL, c_int64, POINTER, c_char_p, c_float, c_int, c_uint32, c_void_p
from pathlib import Path

from design import ROOT
from protocol import TRIPS as TRIPS
from protocol import frame as frame

SOURCES = (ROOT / "native.cpp", ROOT / "src/control.h", ROOT / "src/pins.h", ROOT / "src/axial.h", ROOT / "src/monitor.h", ROOT / "src/cooling.h", ROOT / "src/local.h", ROOT / "src/response.h", ROOT / "src/window.h", ROOT / "src/verified.h", ROOT / "src/edge.h", ROOT / "src/feedback.h", ROOT / "src/telemetry.h", ROOT / "src/sonar.h", ROOT / "src/motion.h", ROOT / "src/bridge.h", ROOT / "src/bridge_cut.h", ROOT / "src/b14/frame.h")
revision = hashlib.sha256(b"".join(p.read_bytes() for p in SOURCES)).hexdigest()[:16]
DLL = ROOT / "exports" / ("controller-" + revision + (".dll" if os.name == "nt" else ".so"))


def compile_lib():
    if DLL.is_file():
        return
    DLL.parent.mkdir(exist_ok=True)
    # A spawned process may import control on a clean checkout concurrently
    # with its siblings. Build privately and publish a complete binary.
    with TemporaryDirectory(dir=DLL.parent) as staging:
        binary = Path(staging) / DLL.name
        _build(binary)
        try:
            binary.replace(DLL)
        except PermissionError:
            # Another Windows worker already loaded this same source revision.
            if not DLL.is_file():
                raise


def _build(binary):
    if os.name == "nt":
        vs = Path(os.environ["ProgramFiles(x86)"]) / "Microsoft Visual Studio/Installer/vswhere.exe"
        base = subprocess.check_output(
            [
                vs,
                "-latest",
                "-products",
                "*",
                "-requires",
                "Microsoft.VisualStudio.Component.VC.Tools.x86.x64",
                "-property",
                "installationPath",
            ],
            text=True,
        ).strip()
        setup = Path(base) / "VC/Auxiliary/Build/vcvars64.bat"
        if not setup.is_file():
            raise RuntimeError("Install Visual Studio C++ build tools")
        subprocess.run(
            f'call "{setup}" >nul && cl /nologo /std:c++17 /LD /O2 /EHsc ../../native.cpp /Fe:{binary.name}',
            shell=True,
            check=True,
            cwd=binary.parent,
        )
    else:
        subprocess.run(
            [
                shutil.which("c++") or "g++",
                "-std=c++17",
                "-O2",
                "-shared",
                "-fPIC",
                "native.cpp",
                "-o",
                binary,
            ],
            cwd=ROOT,
            check=True,
        )


def load():
    compile_lib()
    api = CDLL(str(DLL))
    for fn, result, params in [
        ("make_driver",c_void_p,[]),
        ("free_driver",None,[c_void_p]),
        ("driver_event",c_int,[c_void_p,c_void_p,c_uint32,c_int,c_int]),
        ("driver_ports",c_int,[c_int]),
        ("make_motion",c_void_p,[c_void_p]),
        ("free_motion",None,[c_void_p]),
        ("motion_tick",None,[c_void_p,c_uint32,c_void_p]),
        ("motion_report",None,[c_void_p,c_void_p,c_uint32,c_void_p]),
        ("make_sonar",c_void_p,[]),
        ("sonar_span",None,[c_void_p,c_uint32]),
        ("free_sonar",None,[c_void_p]),
        ("sonar_start",c_int,[c_void_p,c_uint32,c_int]),
        ("sonar_edge",None,[c_void_p,c_uint32,c_int]),
        ("sonar_read",c_float,[c_void_p,c_uint32,POINTER(c_uint32),c_void_p,POINTER(c_uint32)]),
        ("video_quality",c_int,[POINTER(c_int),c_int]),
        ("video_frame",c_int,[c_char_p,c_int,c_int,c_int,c_int64,c_int64,c_int64]),
        ("make_feedback",c_void_p,[c_uint32]),
        ("free_feedback",None,[c_void_p]),
        ("issue_feedback",None,[c_void_p,c_void_p,c_uint32,c_void_p]),
        ("status_sensors",None,[c_void_p,c_uint32,c_uint32]),
        ("status_fixture",c_int,[c_void_p,c_void_p,c_uint32,c_void_p,c_int]),
        ("accept_timed",c_int,[c_void_p,c_void_p,c_char_p,c_int,c_uint32,c_int,c_int]),
        ("echo_rejects",c_uint32,[c_void_p]),
        ("last_command",c_uint32,[c_void_p]),
        ("accepted_sequence",c_uint32,[c_void_p]),
        ("current_trip",c_int,[c_void_p]),
        ("frame_edge", c_int, [c_void_p, c_int, c_int, c_int, c_int, c_int]),
        ("frame_verified", c_int, [c_void_p, c_int, c_int, c_int, c_int, c_int]),
        ("verify_bank", c_int, [c_char_p, c_char_p, c_uint32]),
        ("deadline_probe",c_int,[c_uint32,c_uint32,c_uint32,c_uint32,c_int]),
        ("verify_dwell", c_int, [c_uint32, c_uint32, c_int]),
        ("servo_fault", None, [c_void_p,c_int,c_uint32]),
        ("use_rl809", None, [c_void_p]),
        ("confirm_power",None,[c_void_p,c_uint32]),
        ("use_loop", None,[c_void_p]),
        ("loop_lock", c_int,[c_void_p]),
        ("lose_return", None,[c_void_p,c_uint32]),
        ("use_mobile_panel", None, [c_void_p,c_int,c_float,c_int]),
        ("use_three_series", None, [c_void_p,c_int]),
        ("cooling_poll", c_int, [c_void_p,c_uint32,c_uint32,c_int,c_int]),
        ("use_local",None,[c_void_p]),
        ("use_paired",None,[c_void_p]),
        ("use_response",None,[c_void_p]),
        ("watch_values",None,[c_void_p,POINTER(c_float)]),
        ("replay_response",c_int,[POINTER(c_float),c_int,POINTER(c_float),POINTER(c_float),POINTER(c_float),c_int]),
        ("paired_poll",c_int,[c_void_p,c_uint32,c_uint32,c_int,c_int]),
        ("replay_paired",c_int,[POINTER(c_float),c_int,POINTER(c_float)]),
        ("replay_local",c_int,[POINTER(c_float),c_int,POINTER(c_float)]),
        ("local_command",c_int,[c_void_p]),
        ("local_temp",c_float,[c_void_p,c_int]),
        ("local_reading",c_float,[c_void_p,c_int]),
        ("local_poll",c_int,[c_void_p,c_uint32,c_uint32,c_int]),
        ("cooling_waiting", c_int, [c_void_p]),
        ("cooling_rpm", c_int, [c_void_p]),
        ("cooling_estimate", c_float, [c_void_p]),
        ("cooling_temp", c_float, [c_void_p]),
        ("cooling_valid", c_int, [c_void_p,c_uint32]),
        ("use_metered", None, [c_void_p]),
        ("monitor_ok", c_int, [c_int]*5),
        ("monitor_amps", c_float, [c_int]*2),
        ("use_buffered", None, [c_void_p]),
        ("fitted_strafe", None, [c_void_p, c_float]),
        ("coast_comparison", None, [c_void_p]),
        ("jaw_width", c_int, [c_void_p, c_int]),
        ("set_transitions", None, [c_void_p,c_int]),
        ("use_recovery", None, [c_void_p]),
        ("jaw_phase", c_int, [c_void_p]),
        ("quiet_request", c_int, [c_void_p,c_uint32]),
        ("motor_short", c_int, [c_void_p]),
        ("braking", c_int, [c_void_p]),
        ("make_controller", c_void_p, []),
        ("release_controller", None, [c_void_p]),
        ("current_session", c_uint32, [c_void_p]),
        ("accept_frame", c_int, [c_void_p, c_uint32, c_char_p]),
        (
            "advance",
            c_int,
            [c_void_p, c_uint32, POINTER(c_float), c_int, POINTER(c_uint32), POINTER(c_float)],
        ),
    ]:
        f = getattr(api, fn)
        f.restype = result
        f.argtypes = params
    return api


API = load()


class Controller:
    def __init__(self, coast=False, *, rl809=False):
        self.obj = API.make_controller()
        if rl809:
            self.use_rl809()
        if coast:
            API.coast_comparison(self.obj)
        self.seq = 0
        self.state = 0
        self.out = (c_float * 6)()

    def __del__(self):
        if getattr(self, "obj", None):
            API.release_controller(self.obj)

    @property
    def session(self):
        return API.current_session(self.obj)

    @property
    def brake(self):
        return bool(API.braking(self.obj))

    @property
    def shorted(self):
        return bool(API.motor_short(self.obj))

    def use_local(self):
        API.use_local(self.obj)

    def use_paired(self):
        API.use_paired(self.obj)
        self.paired=True

    def use_response(self):
        API.use_response(self.obj)
        self.paired=True

    def use_recovery(self):
        API.use_recovery(self.obj)
        self.paired=True

    @property
    def jaw_phase(self):
        return API.jaw_phase(self.obj)

    def quiet_request(self,now):
        return bool(API.quiet_request(self.obj,now))

    def response(self):
        out=(c_float*8)()
        API.watch_values(self.obj,out)
        return dict(cause=int(out[0]),energy_J=out[1],load_J=out[2],rise_C=out[3],fall_C=out[4],
                    logic_C=out[5],side=int(out[6]),busy_s=out[7])

    def paired_poll(self,now,edges,code,second):
        return API.paired_poll(self.obj,now,edges,code,second)

    def local_poll(self,now,edges,code):
        return API.local_poll(self.obj,now,edges,code)

    def local_command(self):
        return API.local_command(self.obj)

    def local_readings(self):
        return [API.local_reading(self.obj,i) for i in range(10 if getattr(self,'paired',False) else 5)]

    def cooling_poll(self,now,edges,config,raw):
        return API.cooling_poll(self.obj,now,edges,config,raw)

    @property
    def probe_waiting(self):
        return bool(API.cooling_waiting(self.obj))

    def cooling_status(self,now):
        flags=API.cooling_valid(self.obj,now)
        return dict(rpm=API.cooling_rpm(self.obj),tach_ok=bool(flags&1),
                    probe_ok=bool(flags&2),rise_C=API.cooling_estimate(self.obj),reading_C=API.cooling_temp(self.obj))

    def transitions(self, mode):
        if mode not in (0,1,2,3,4,5,6,7,8,9,10):
            raise ValueError("unknown transition controller")
        API.set_transitions(self.obj,mode)

    def use_metered(self):
        API.use_metered(self.obj)

    def use_buffered(self):
        API.use_buffered(self.obj)

    def use_mobile_panel(self,first=False,trim=0.,brake=0):
        API.use_mobile_panel(self.obj,int(first),trim,brake)

    def use_three_series(self, baseline=False):
        API.use_three_series(self.obj,int(baseline))

    @property
    def loop_lock(self):
        return bool(API.loop_lock(self.obj))

    def lose_return(self,now):
        API.lose_return(self.obj,now)
        self.state=5

    def use_rl809(self):
        API.use_rl809(self.obj)

    def strafe(self, reserve):
        API.fitted_strafe(self.obj, reserve)

    def jaw_width(self, wide=False):
        return API.jaw_width(self.obj, int(wide))

    def rx(self, now, packet):
        return len(packet) == 20 and bool(API.accept_frame(self.obj, now, packet))

    def send(self, now, mode, axes=(0, 0, 0, 0, 0)):
        self.seq += 1
        return self.rx(now, frame(self.session, self.seq, mode, axes))

    def tick(self, now, v=7.4, a=0.5, temp=34, cm=150, flags=7, ticks=(0, 0, 0, 0)):
        self.state = API.advance(
            self.obj, now, (c_float * 4)(v, a, temp, cm), flags, (c_uint32 * 4)(*ticks), self.out
        )
        return list(self.out)


if __name__ == "__main__":
    c = Controller()
    assert c.send(0, 1) and c.send(5, 2, (0.5, 0, 0, 0, 0))
    print("Native controller", c.tick(10), TRIPS[c.state])
