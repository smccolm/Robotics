"""No hardware writes. Exercise actual parser and PWM framing used by the Pico."""
from firmware.receiver import Receiver, registers, MOVES
from firmware.pinmap import STATIONS
import unittest
def frame(seq,letter):
    c=ord(letter)
    return bytes((165,seq,c,c^255,seq^c^90,10))

class LinkTests(unittest.TestCase):
    def test_arm(self):
        r=Receiver()
        self.assertIsNone(r.tick(frame(1,'W'),20))
        self.assertIsNone(r.tick(frame(2,'X'),20))
        self.assertEqual(r.tick(frame(3,'W'),20),(.16,0.,0.))
        for _ in range(12):self.assertIsNotNone(r.tick(frame(3,'W'),20))
        self.assertIsNone(r.tick(None,10))
        self.assertIsNone(r.tick(frame(4,'W'),20))
    def test_fragmentation(self):
        r=Receiver()
        r.tick(frame(100,'X'),20)
        b=frame(101,'Q')
        for c in b[:-1]:self.assertIsNone(r.tick(bytes((c,)),20))
        self.assertEqual(r.tick(b[-1:],20),MOVES[81])
        self.assertIsNone(r.tick(None,66))
    def test_corruption(self):
        for i in range(48):
            r=Receiver()
            r.tick(frame(0,'X'),20)
            b=bytearray(frame(1,'W'))
            b[i//8]^=1<<(i%8)
            self.assertIsNone(r.tick(b,20))
    def test_stop(self):
        r=Receiver()
        r.tick(frame(0,'X'),20)
        for i,c in enumerate('WASDQE',1):
            self.assertEqual(r.tick(frame(i,c),20),MOVES[ord(c)])
        self.assertIsNone(r.tick(frame(7,'X'),20))
    def test_pwm(self):
        for i,ch in enumerate([4,3,1,2]):
            for sign in [-1,1]:
                duty=[0]*4
                duty[i]=sign
                b=registers(duty,STATIONS,[1]*4)
                expected=bytearray(32)
                j=(ch-1)*8+2+4*(sign<0)
                expected[j:j+2]=int(.68*4095).to_bytes(2,'little')
                self.assertEqual(b,expected)
if __name__=='__main__':unittest.main()
