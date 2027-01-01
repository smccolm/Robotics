from loom import *
from budget import budget
from module import power

def assemble():
    buildframe()
    print('Chassis',len(parts),flush=True)
    motor();wheels()
    print('Wheel modules',len(parts),flush=True)
    pcb();power();legends()
    print('Electrics',len(parts),flush=True)
    checks=wiring()
    print('Loom',len(parts),checks,flush=True)
    (OUT/'geometry.bin').write_bytes(blob.getvalue())
    save(OUT/'scene.json',dict(components=components,parts=parts,meshes=meshes,palette=palette,config=CONFIG,
        wires=checks,stations=STATIONS,budget=budget(),geometry=digest(OUT/'geometry.bin'),
        declarations={p.name:digest(p) for p in [*sorted(CAD.glob('*')),ROOT/'design.py',ROOT/'mechanical.py',
            ROOT/'sourcing.json',ROOT/'budget.py',ROOT/'geometry.py',ROOT/'board.py',ROOT/'module.py',ROOT/'loom.py',ROOT/'model.py']}))
    print('Bytes',blob.tell(),len(meshes))
if __name__=='__main__':assemble()
