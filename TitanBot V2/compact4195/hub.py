"""Side-shaft 9042 + TMAG5273A1. Lengths in mm, fields in mT.
Uniform magnetization in free space, no steel, nonlinearities or PCB currents.
"""
import math
import numpy as np

# DBV-6 pin 1 upper left, TI Fig. 6-2. Die location from case edges
# and PCB surface. Axial zero is the magnet midplane.
RADIAL = 8.455 + 2.92/2 - 1.85
TANGENT = 1.60/2 - .68
RADIUS = math.hypot(RADIAL,TANGENT)
PHI = math.atan2(TANGENT,RADIAL)
AXIAL = 47.45 + .73 - 48.10
COUNTS = 64
LSB = 32768/40

def amplitudes(radius=RADIUS, z=AXIAL, br=1200., n=384):
    # Equivalent charge on the curved surface only for diametric M.
    # Unit tangential and radial magnetizations give the two basis fields.
    a = np.arange(n)*math.tau/n
    x, y = np.cos(a), np.sin(a)
    dz = 2.5/(n//8)
    h = np.arange(n//8)[:,None]*dz + dz/2 - 1.25
    dx, dy = -3*x, radius-3*y
    k = br*3*dz/(2*n)*np.sum((dx*dx + dy*dy + (z-h)**2)**-1.5, axis=0)
    return float(-np.sum(k*dx*x)), float(np.sum(k*dy*y))

# Eight first-octant boundary slopes in Q15. Same integer comparisons as hub.h.
SLOPES = tuple(round(32768*math.tan((i+.5)*math.pi/32)) for i in range(8))
AX, AY = amplitudes()

def sector(x, y):
    a, b = abs(x), abs(y)
    small, large = sorted((a,b))
    k = sum(small*32768 >= large*t for t in SLOPES)
    if a < b: k = 16-k
    if x < 0: k = 32-k
    return (-k if y < 0 else k) & 63

class Reader:
    def __init__(self, side):
        self.side = side
        self.last = None
        self.count = 0

    def sample(self, raw_x, raw_y):
        x = int((raw_x-int(raw_y/67))*533/256)
        y = self.side*(raw_y+int(raw_x/67))
        if not 10000**2 <= x*x+y*y <= 29000**2:
            raise ValueError("Hub field outside window")
        here = sector(x,y)
        if self.last is not None:
            delta = (here-self.last+32)%64-32
            if abs(delta)>5: raise ValueError("Hub step outside window")
            # Require another ~0.5 degree through a single boundary before
            # accepting that edge. Protect the legacy unsigned distance.
            if abs(delta)==1 and sector(x+delta*int(y/115),y-delta*int(x/115))==self.last:
                return self.count
            self.count += delta
        self.last = here
        return self.count

    def measure(self, radians):
        # Free magnet clocking. Begin on a sector centre.
        u = AX*LSB*math.cos(radians)
        v = self.side*AY*LSB*math.sin(radians)
        return self.sample(round(u*math.cos(PHI)+v*math.sin(PHI)),
                           round(v*math.cos(PHI)-u*math.sin(PHI)))

def study():
    # Rotate around the actual axis. Eccentricity causes both a radial
    # shift and a rotating sensor basis. A fixed magnet phase cancels at zero.
    theta = np.linspace(0,math.tau,1441)
    for radius in (RADIUS-.35,RADIUS,RADIUS+.35,13.):
        for dz in (0.,.5):
            for corner in (-1,0,1):
                ecc = .08*corner
                dx = -ecc*np.cos(theta)
                dy = -radius-ecc*np.sin(theta)
                dist = np.hypot(dx,dy)
                phi = np.arctan2(dx,-dy)
                grid = np.linspace(radius-.1,radius+.1,21)
                vals = np.array([amplitudes(r,AXIAL+dz,1200+corner*40) for r in grid])
                a,b = (np.interp(dist,grid,v) for v in vals.T)
                bx, by = a*np.cos(theta-phi), b*np.sin(theta-phi)
                phi += PHI
                # Opposite gain errors, fixed offsets plus repeatable ripple.
                x = (np.cos(phi)*bx+np.sin(phi)*by)*(1+.01*corner)+corner*(.12+.04*np.cos(17*theta))
                y = (-np.sin(phi)*bx+np.cos(phi)*by)*(1-.01*corner)-corner*(.12+.04*np.sin(19*theta))
                cx,cy = (x-y/67)*533/256, y+x/67
                angle = np.unwrap(np.arctan2(cy,cx))
                amplitude = np.hypot(cx,cy)
                error = np.abs(np.rad2deg(angle-theta)).max()
                measured = []
                for side in (1,-1):
                    reader = Reader(side)
                    try:
                        path = [reader.sample(round(u*LSB),round(v*LSB)) for u,v in zip(x,y)]
                        measured.append(path[-1])
                        assert min(np.diff(path)*side)>=0
                    except ValueError:
                        measured.append(None)
                valid = measured == [64,-64]
                assert valid == (radius<13) and (not valid or error < 2.8125)
                yield dict(radius_mm=round(radius,5),axial_error_mm=dz,corner=corner,
                           x_peak_mT=round(max(abs(x)),4),y_peak_mT=round(max(abs(y)),4),
                           norm_low_mT=round(min(amplitude),4),norm_high_mT=round(max(amplitude),4),
                           max_error_deg=round(error,4),left=measured[0],right=measured[1],accepted=int(valid))
