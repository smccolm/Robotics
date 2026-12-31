"""Hand-held bench console. No socket is created on import or in the web lab."""

import json
import time
from contextlib import nullcontext

from capture import Recorder, validate
from protocol import decode_status, TRIPS, frame, timed_frame, BEACON, CHECK, HELD, WAIT, READY, INSPECTED, OPEN_JAWS, JAW_LABELS

# R serializes up to 679 bytes. Retain the complete UDP datagram.
REPORT_BYTES = 1024


class Pilot:
    def __init__(self):
        self.telemetry = {}
        self.echo = None
        self.beacon_time = -1.
        self.wire = None
        self.sent_at = -1.
        self.sent_echo = None
        self.last = -1
        self.seq = 0
        self.session = None
        self.requested = None
        self.axes = [0.0] * 5
        self.driving = False
        self.stop_left = 0
        self.special = None

    def beacon(self, now, data):
        if len(data)!=BEACON.size or self.wire!=3:
            return False
        tag,session,stamp=BEACON.unpack(data)
        if tag!=b"AL03" or session!=self.session:
            return False
        if self.echo is not None and not 0<((stamp-self.echo)&0xFFFFFFFF)<0x80000000:
            return False
        self.echo=stamp
        self.beacon_time=now
        return True

    def receive(self, now, data, recorder=None):
        if data.startswith(b"AL03"):
            return self.beacon(now,data)
        compact=data.startswith(b"AP03")
        report=decode_status(data) if compact else json.loads(data)
        accepted=validate(report) and self.report(now,report)
        if accepted and compact:
            # A reordered status can follow a newer standalone clock.
            # Apply both freshness checks and never roll the echo back.
            self.beacon(now,BEACON.pack(b"AL03",report["session"],report["ms"]))
        if recorder:
            recorder.add(now,report,accepted)
        return accepted

    def feedback_ok(self, now):
        return self.wire!=3 or (self.echo is not None and now-self.beacon_time<.080)

    def command(self, mode, axes=(0,0,0,0,0)):
        if self.wire==3:
            return timed_frame(self.session,self.seq,mode,self.echo,axes)
        return frame(self.session,self.seq,mode,axes)

    def report(self, now, t):
        if not isinstance(t, dict) or not all(
            type(t.get(k)) is int for k in ["trip", "session", "seq", "ms"]
        ):
            return False
        if not (
            0 <= t["trip"] < len(TRIPS)
            and 0 < t["session"] <= 0xFFFFFFFF
            and 0 <= t["seq"] <= 0xFFFFFFFF
            and 0 <= t["ms"] <= 0xFFFFFFFF
        ):
            return False
        wire=t.get("wire",2)
        if type(wire) is not int or wire not in (2,3) or self.wire not in (None,wire):
            return False
        self.wire=wire
        if t["session"] == self.session:
            delta = (t["ms"] - self.telemetry["ms"]) & 0xFFFFFFFF
            if not 0 < delta < 0x80000000:
                return False
        # A queued report after a UI pause must never revive motion.
        if self.expired(now):
            self.stop()
        if t["session"] != self.session:
            if self.driving or self.requested is not None:
                self.stop()
            self.special = None
            self.echo=None
            self.session = t["session"]
            self.seq = t["seq"]
        self.last = now
        self.telemetry = t
        if self.requested is not None and t["trip"] == 1 and t["seq"] == self.seq:
            self.driving = True
            self.requested = None
        elif self.driving and t["trip"] != 1:
            self.stop()
        return True

    def arm(self, now):
        if (
            self.session
            and self.feedback_ok(now)
            and now - self.last < 0.14
            and not self.stop_left
            and self.telemetry["trip"] != 1
            and self.telemetry.get("jaw_phase",0) in (0,2,HELD)
            and self.special is None
            and not self.telemetry.get("guard", [0])[0]
            and self.requested is None
            and not any(self.axes)
        ):
            self.requested = now
            self.seq = (self.seq + 1) & 0xFFFFFFFF

    def jaw_action(self, now):
        # One deliberate request per click. A stale status, lost packet,
        # change of session or stop requires another operator action.
        if (not self.session or not self.feedback_ok(now) or now - self.last >= 0.14 or self.stop_left
                or self.requested is not None or self.special is not None
                or any(self.axes) or self.telemetry.get("guard",[0])[0]):
            return
        phase = self.telemetry.get("jaw_phase")
        if phase == CHECK and not self.driving:
            self.special = INSPECTED
        elif phase == READY and self.driving:
            self.special = OPEN_JAWS

    def stop(self):
        self.special = None
        self.driving = False
        self.requested = None
        self.stop_left = 3
        self.axes = [0.0] * 5

    def expired(self, now):
        return (self.driving and now - self.last >= 0.15) or (
            self.requested is not None and now - self.requested >= 0.15
        )

    def transmit(self, now):
        # Poll the return socket faster than we send. A new time sample can
        # advance the next transmission by up to 8 ms. Don't burst on backlog.
        dt=now-self.sent_at
        if (self.wire==3 and self.stop_left!=3 and not self.expired(now)
                and dt<.020 and (self.sent_echo==self.echo or dt<.012)):
            return None
        self.sent_at,self.sent_echo=now,self.echo
        return self.output(now)

    def output(self, now):
        if self.expired(now):
            self.stop()
        if self.stop_left:
            self.stop_left -= 1
            return frame(0, 0, 0)
        if not self.feedback_ok(now):
            self.special=None
            if self.requested is not None or self.driving:
                self.stop()
                self.stop_left-=1
                return frame(0,0,0)
            return frame(0,0,3)
        if self.special is not None:
            mode, self.special = self.special, None
            phase = self.telemetry.get("jaw_phase")
            if (now-self.last < 0.14 and not any(self.axes) and
                    (mode==INSPECTED and phase==CHECK and not self.driving or
                     mode==OPEN_JAWS and phase==READY and self.driving)):
                self.seq = (self.seq+1) & 0xFFFFFFFF
                return self.command(mode)
        if self.requested is not None:
            return self.command(1)
        if self.driving:
            self.seq = (self.seq + 1) & 0xFFFFFFFF
            axes = [0.0]*5 if self.telemetry.get("jaw_phase",0) >= WAIT else self.axes
            return self.command(2, axes)
        return frame(0, 0, 3)


def run(recorder=None):
    import socket
    import tkinter as tk

    p = Pilot()
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.connect(("192.168.4.1", 4242))
    s.setblocking(False)
    root = tk.Tk()
    root.title("TitanBot V2  /  Hardware bench")
    status = tk.StringVar(value="Waiting for telemetry")
    tk.Label(
        root, text="Hardware bench  ·  Keep the independent cutoff within reach", padx=16, pady=10
    ).pack()
    tk.Label(root, textvariable=status, font=("Consolas", 12), height=4).pack()
    buttons = tk.Frame(root)
    buttons.pack()
    tk.Button(buttons, text="ARM at neutral", command=lambda: p.arm(time.monotonic())).pack(side="left")
    tk.Button(buttons, text="STOP  ·  Esc", command=p.stop, bg="#ed7774").pack(side="left")
    jaw_button = tk.Button(buttons, text="Jaws checked", state="disabled",
                           command=lambda: p.jaw_action(time.monotonic()))
    jaw_button.pack(side="left")
    pad = tk.Frame(root)
    pad.pack(pady=10)

    def move(axis, value):
        if p.driving and p.telemetry.get("jaw_phase",0)<WAIT:
            p.axes[axis] = value

    for i, (name, axis, value) in enumerate(
        [
            ("Turn left", 2, 0.68),
            ("Forward", 0, 0.75),
            ("Turn right", 2, -0.68),
            ("Crab left", 1, 0.75),
            ("Back", 0, -0.75),
            ("Crab right", 1, -0.75),
        ]
    ):
        b = tk.Button(pad, text=name, width=12, height=2)
        b.grid(row=i // 3, column=i % 3)
        b.bind("<ButtonPress-1>", lambda e, a=axis, v=value: move(a, v))
        b.bind("<Leave>", lambda e: p.axes.__setitem__(slice(0, 3), [0.0] * 3))
    sliders = []
    for name, low in [("Pan", -100), ("Gripper", 0)]:
        bar = tk.Scale(root, label=name, from_=low, to=100, orient="horizontal", length=360)
        bar.set(0)
        bar.pack()
        sliders.append(bar)
    root.bind("<ButtonRelease-1>", lambda e: p.axes.__setitem__(slice(0, 3), [0.0] * 3))
    root.bind("<Escape>", lambda e: p.stop())
    root.bind("<FocusOut>", lambda e: p.stop() if e.widget is root else None)

    def close():
        p.stop()
        try:
            for _ in range(3):
                s.send(p.output(time.monotonic()))
        except OSError:
            pass
        s.close()
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", close)

    def loop():
        now = time.monotonic()
        try:
            for _ in range(8):
                try:
                    data=s.recv(REPORT_BYTES)
                    p.receive(now,data,recorder)
                except BlockingIOError:
                    break
                except (ValueError, UnicodeError):
                    if recorder:
                        recorder.invalid += 1
                    continue
            if p.driving:
                if root.focus_displayof() is None:
                    p.stop()
                elif p.telemetry.get("jaw_phase",0)>=WAIT:
                    p.axes = [0.0]*5
                    for b in sliders:
                        b.set(0)
                else:
                    p.axes[3:] = [b.get() / 100 for b in sliders]
            else:
                for b in sliders:
                    b.set(0)
            packet=p.transmit(now)
            if packet is not None:s.send(packet)
        except OSError:
            p.stop()
        t = p.telemetry
        phase = t.get("jaw_phase",0)
        jaw_button.configure(text="Release over tray" if phase==READY else "Jaws checked",
                             state="normal" if phase in (CHECK,READY) and now-p.last<0.14 and p.feedback_ok(now) else "disabled")
        if now - p.last > 0.15 or not p.feedback_ok(now):
            status.set("No fresh return link · Disarmed")
        else:
            status.set(
                ("RECOVERY" if phase>=WAIT else "DRIVE" if p.driving else "INHIBITED")
                + (" · "+JAW_LABELS[phase] if phase else "")
                + " / "
                + TRIPS[t["trip"]]
                + (f" · Link {t['age']} ms · {t['late']} rejected" if p.wire==3 else "")
                + "\n"
                + "    ".join(str(t.get(k, "?")) + k for k in ["V", "A", "C"])
                + ("    Front guard " + (f"{t['cm']:.1f} cm" if t.get("cm",0)>0 else "blocked")
                   if p.wire==3 else "    "+str(t.get("cm","?"))+"cm")
                + "\nEncoder edges  "
                + str(t.get("ticks"))
                + (f"\nHeat guard {t['guard'][0]}   {t['guard'][1]:.1f} J   {t['guard'][7]:.1f} s above 7 W"
                   if "guard" in t else "")
            )
        root.after(5 if p.wire==3 else 20, loop)

    loop()
    root.mainloop()


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--bench", action="store_true", required=True, help="Contact the physical bench AP only"
    )
    parser.add_argument(
        "--record", metavar="RUN_ID", help="Store timestamped telemetry locally for offline inspection"
    )
    args = parser.parse_args()
    with Recorder(args.record) if args.record is not None else nullcontext() as recorder:
        run(recorder)
