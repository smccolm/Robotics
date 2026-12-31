"""Build the open MR52ZZ inspection view from the same eleven STEP solids."""
from hashlib import sha256
import json
import cadquery as cq
from compact_roller import load
from deck import OUT,FAB


def main():
    parts=sorted(load("MR52ZZ").Solids(),key=lambda s:s.Volume())
    assert len(parts)==11
    rear=min(parts[6:8],key=lambda s:s.Center().z)
    cage,inner,outer=parts[-3:]
    # Section only the cage and hide the front shield. Leave the rings and
    # all six balls at full size. Use the same ball mesh for each instance.
    cage=cage.intersect(cq.Solid.makeBox(6,6,2,(-3,-3,-2)))
    ball=parts[0].translate(-parts[0].Center())
    def mesh(shape):
        v,t=shape.tessellate(.001,.090)
        return [[[round(x,6) for x in p.toTuple()] for p in v],t]
    data=dict(source=sha256((FAB/"MR52ZZ.step").read_bytes()).hexdigest(),
              centers=[[round(v,7) for v in b.Center().toTuple()] for b in parts[:6]],
              pitch=round(2*parts[0].Center().Length,6),
              diameter=round(ball.BoundingBox().xlen,6),
              shapes={k:mesh(s) for k,s in (("ball",ball),("cage",cage),("rear",rear),("inner",inner),("outer",outer))})
    assert data["pitch"]==3.5 and data["diameter"]==.8
    path=OUT/"compact-bearing.json"
    path.write_text(json.dumps(data,separators=(",",":"))+"\n",encoding="utf-8")
    print(path,len(path.read_bytes()),data["centers"])


if __name__=="__main__":main()
