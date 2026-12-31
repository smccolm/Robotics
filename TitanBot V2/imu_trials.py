"""Feed independent ST register fixtures to the actual C++ AV poller and AP03 serializer."""
from ctypes import CFUNCTYPE,POINTER,c_int,c_ubyte,create_string_buffer
from math import sin,cos,radians
from struct import pack
from control import API,Controller
from deck import OUT,table,save
from protocol import decode_status,STATUS

BUS=CFUNCTYPE(c_int,c_int,c_int,c_int,POINTER(c_ubyte),c_int)
G,M=0x6b,0x1e
CASES={"turn":"Level turn", "wrong":"Wrong compass ID", "reset":"Gyro reset",
       "partial":"Short compass read","overrun":"Compass overrun",
       "stale":"Data not ready","field":"Field disturbance","clip":"Compass saturated"}


class Fixture:
    def __init__(self,gid=0x6c,mid=0x3d,fail=None):
        self.data={G:bytearray(256),M:bytearray(256)}
        self.data[G][15]=gid
        self.data[M][15]=mid
        self.data[M][0x22]=3
        self.fail=fail
        self.short=None
        self.log=[]
        self.t=0
        self.host=Controller()
        self.host.use_three_series()
        self.host.transitions(10)
        self.host.use_recovery()
        self.bus=BUS(self.transfer)
        self.handle=API.make_motion(self.bus)

    def transfer(self,w,a,r,p,n):
        if a not in self.data:return -1
        bank=self.data[a]
        if w:
            ok=(a,r,int(p[0]))!=self.fail
            self.log.append((self.t,a,"W",r,n,int(ok),bytes([p[0]]).hex()))
            if ok:bank[r]=p[0]
            return int(ok)
        # LIS3MDL uses subaddress bit 7. LSM6DSO uses CTRL3_C.IF_INC.
        inc=bool(r&128) if a==M else bool(bank[0x12]&4)
        size=self.short[2] if self.short and self.short[:2]==(a,r) else n
        payload=bytes(bank[(r&127)+(i if inc else 0)] for i in range(size))
        for i,v in enumerate(payload):p[i]=v
        self.log.append((self.t,a,"R",r,n,size,payload.hex()))
        if a==M and r==0xa7 and size==7:bank[0x27]=0
        if a==G and r==0x22 and size>=2:bank[0x1e]=0
        return size

    def inject(self,gz=-810,x=2100,y=-1600,z=1570,gyro=2,mag=15):
        d=self.data[G]
        d[0x1e]=gyro
        d[0x22:0x28]=pack("<hhh",231,-144,gz)
        d=self.data[M]
        d[0x27]=mag
        d[0x28:0x2e]=pack("<hhh",x,y,z)

    def tick(self,ms):
        self.t=ms
        API.motion_tick(self.handle,ms,self.bus)

    def packet(self,ms):
        buf=create_string_buffer(STATUS.size)
        API.motion_report(self.handle,self.host.obj,ms,buf)
        return decode_status(buf.raw)

    def __enter__(self):return self
    def __exit__(self,*_):API.free_motion(self.handle)


def run(case):
    # The input starts with a 30 uT in-plane field. Motion is illustrative.
    # Sensor register values stay in the uncorrected carrier frame.
    out=[]
    with Fixture(mid=0 if case=="wrong" else 0x3d) as f:
        for ms in range(10,1050,10):
            # The real controller transmits before servicing the sensor tick.
            if ms%20==10:
                r=f.packet(ms)
                out.append([ms,r["sensor_ms"],r["gz_raw"] if r["gyro_ok"] else None,
                            *(r["mag_xy"] if r["mag_ok"] else [None,None])])
            if case=="reset" and ms==430:f.data[G][0x11]=0
            if ms%50==0:
                angle=radians(90*ms/1000)
                fault=450<=ms<=600
                x=round(30*cos(angle)*68.42)
                if case=="field" and fault:x+=round(60*68.42)
                if case=="clip" and fault:x=31000
                f.inject(round(90/.00875),x,round(-30*sin(angle)*68.42),
                         gyro=0 if case=="stale" and fault else 2,
                         mag=0x8f if case=="overrun" and fault else 0 if case=="stale" and fault else 15)
                f.short=(M,0xa7,3) if case=="partial" and ms==450 else None
            f.tick(ms)
        return out,f.log


def generate():
    bus=[]
    profiles=[]
    for case,label in CASES.items():
        values,events=run(case)
        budget={}
        for ms,a,op,r,n,got,data in events:
            bus.append([case,ms,hex(a),op,hex(r),n,got,data])
            # Ideal wire clock time, address and ACK included. Controller
            # overhead, clock stretch and fault timeouts are additional.
            if ms:budget[ms]=budget.get(ms,0)+9*(n+(3 if op=="R" else 2))
        profiles.append(dict(id=case,label=label,points=values,maxClocks=max(budget.values())))
    table(OUT/"av-i2c.csv","case ms address op subaddress requested transferred hex".split(),bus)
    save("av-sensors.json",dict(fields=["status_ms","sample_ms","gyro_z","mag_x","mag_y"],cases=profiles))
    print(len(bus),max(c["maxClocks"] for c in profiles))


if __name__=="__main__":generate()
