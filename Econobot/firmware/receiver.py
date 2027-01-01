"""E2 command framing. Independent of MicroPython peripherals for fault tests."""
MOVES = {87:(.16,0.,0.),83:(-.16,0.,0.),65:(0.,.16,0.),
         68:(0.,-.16,0.),81:(0.,0.,1.25),69:(0.,0.,-1.25)}
NEUTRAL=88
class Receiver:
    def __init__(self):
        self.pending=bytearray()
        self.seq=-1
        self.idle=999
        self.armed=False
        self.move=NEUTRAL

    def tick(self,data,elapsed):
        self.idle+=elapsed
        if self.idle>=250 or elapsed>65:
            self.armed=False
            self.move=NEUTRAL
        if data:
            self.pending.extend(data)
            while len(self.pending)>=6:
                b=self.pending
                n,c=b[1],b[2]
                if b[0]!=165 or c^b[3]!=255 or b[4]!=(n^c^90) or b[5]!=10 or (c!=NEUTRAL and c not in MOVES):
                    del b[0]
                    self.armed=False
                    self.move=NEUTRAL
                    continue
                del b[:6]
                if n==self.seq and c!=NEUTRAL:
                    continue
                self.seq=n
                self.idle=0
                if c==NEUTRAL:self.armed=True
                self.move=c if self.armed else NEUTRAL
        return MOVES.get(self.move)

def registers(duties,stations,polarity):
    # PCA9685 channels 8..15. Write the complete bank in one auto-increment transaction.
    block=bytearray(32)
    for i,u in enumerate(duties):
        c=stations[i][1]-1
        v=u*polarity[i]
        off=c*8+(4 if v<0 else 0)+2
        steps=int(min(.68,abs(v))*4095)
        block[off]=steps&255
        block[off+1]=steps>>8
    return block
