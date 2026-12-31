"""AL control path. No sockets. The same wire gate runs on ESP32 and the test host."""
from ctypes import create_string_buffer
from heapq import heappush, heappop

from control import API
from protocol import BEACON, frame, timed_frame


class Receiver:
    def __init__(self,controller,limit=0):
        self.c=controller
        self.handle=API.make_feedback(limit)

    def __del__(self):
        if getattr(self,"handle",None):
            API.free_feedback(self.handle)

    def issue(self,now):
        data=create_string_buffer(BEACON.size)
        API.issue_feedback(self.handle,self.c.obj,now,data)
        return data.raw

    def receive(self,now,payload,peer=True,enabled=True):
        ok=API.accept_timed(self.handle,self.c.obj,payload,len(payload),now,peer,enabled)
        self.c.state=API.current_trip(self.c.obj)
        return bool(ok)

    @property
    def last(self):
        return API.last_command(self.c.obj)

    @property
    def rejected(self):
        return API.echo_rejects(self.handle)

    @property
    def sequence(self):
        return API.accepted_sequence(self.c.obj)


class Air:
    """10 ms plant grid. Direct operator setup, scheduled bidirectional drive."""
    def __init__(self,controller,fresh=True):
        self.rx=Receiver(controller)
        self.fresh=fresh
        self.lossless=False
        self.queue=[]
        self.epoch=None
        self.freeze=None
        self.delay=0
        self.echo=None
        self.accepted=0
        self.age=0
        self.delivered=0
        self.late_motion=0
        self.return_ok=True

    def operator(self,now,mode):
        c=self.rx.c
        if mode in (0,1):
            self.queue.clear()
            self.echo=None
        if mode==1:
            self.epoch=now
            self.age=self.delivered=self.accepted=self.late_motion=0
            self.freeze=None
            self.delay=0
            self.return_ok=True
        if not self.fresh:
            return c.send(now,mode)
        if mode==0:
            return self.rx.receive(now,frame(0,0,0))
        self.rx.issue(now)
        c.seq=(c.seq+1)&0xFFFFFFFF
        return self.rx.receive(now,timed_frame(c.session,c.seq,mode,now))

    def sample(self,r,uplink=True,downlink=True):
        now=r.now
        c=self.rx.c
        if not r.armed:
            return
        phase=(now-self.epoch)%20
        # A beacon transmitted at t reaches the pilot at t+10. The default
        # drive packet sampled then reaches the robot one tick later.
        if phase==0 and self.fresh:
            packet=self.rx.issue(now)
            if r.signal and self.return_ok and downlink:
                self.echo=BEACON.unpack(packet)[2]
        if phase==10 and r.signal and uplink and (self.freeze is None or now<self.freeze):
            c.seq=(c.seq+1)&0xFFFFFFFF
            data=None
            if not self.fresh:
                data=frame(c.session,c.seq,2,r.axes)
            elif self.echo is not None and ((now-self.echo)&0xFFFFFFFF)<80:
                data=timed_frame(c.session,c.seq,2,self.echo,r.axes)
            if data is not None:
                heappush(self.queue,(now+10+self.delay,now,data))
        while self.queue and self.queue[0][0]<=now:
            _,sent,data=heappop(self.queue)
            self.delivered+=1
            ok=self.rx.receive(now,data) if self.fresh else c.rx(now,data)
            if ok:
                self.accepted+=1
                if self.freeze is not None and now>=self.freeze:
                    self.late_motion+=1
        self.age=(now-self.rx.last)&0xFFFFFFFF
        r.gap=self.age
