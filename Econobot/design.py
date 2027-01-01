"""Econobot E2. Millimetres, grams, +X forward, +Y port, +Z up."""
from pathlib import Path
import json, hashlib

ROOT = Path(__file__).resolve().parent
OUT = ROOT/'build'
CACHE = ROOT/'.cache'
CAD = ROOT/'cad'
for folder in (OUT, CACHE, CAD):
    folder.mkdir(exist_ok=True)
CONFIG = dict(axle=53., track=73.75, radius=24., ratio=100.37, edges=12,
              vref=6., rpm=220., idleA=.070, stallA=.67, stallNm=.094*9.80665/10,
              cells=1, capacityAh=5., ratedWh=18., usable=.79, rail=5., portLimit=3., leadR=.115, bridgeR=.40,
              logicW=.64, cameraW=1.45, cameraPeakW=3.2, cutoff=4.35, friction=.50, rolling=.045, lashDeg=3.5,
              encoderA=.005, encoderLimit=.100, maxBridge=1.5,
              width=108, length=134, boardZ=64., density=1.22, liquidDensity=1.11,
              waste=.35, resinLitreCAD=50.40, buildBox=[200,125,235])
STATIONS=[('FL',1,1),('FR',1,-1),('RL',-1,1),('RR',-1,-1)]
MOUNTS=[(-28.25,-3.25),(28.25,-3.25),(28.25,21.75)]
PINS=[(0,1),(2,3),(10,11),(12,13)]
# The 5329 breakout uses *physical pin numbers*.
PADS=[(1,2),(4,5),(14,15),(16,17)]
def guide(a,b):
    # side of chassis, near/far branch. Direction points towards the controller.
    return ((a*28.25,-34.60 if b>0 else -29.24,53.15 if b>0 else 47.5),(-a,-.38,.41))

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,d):
    p.write_text(json.dumps(d,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf8',newline='\n')
