"""Build the three removable skins over a continuous, recessed roof tray (ship cm)."""
from pathlib import Path
import hashlib
import json
import sys
import bpy
import numpy as np

lab = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(lab/"Tools"))
from K01Nozzle832.model import build as io
out = lab/"Automation/Evidence/K01Spine983/model"
out.mkdir(parents=True, exist_ok=True)
stock = lab/"SourceData/FBX/batch_013.fbx"
key = "part_02507"
name = "batch_013_"+key
raw = io.source.batch_models(stock, {key})[key]
pivot = io.ORIGINS[key]
world = raw["V"]*[100,-100,100]+pivot
stations = np.unique(np.round(world[:,0],3))
peaks = [world[np.abs(world[:,0]-x)<.015,2].max() for x in stations]
def datum(x):
    return np.interp(x,stations,peaks)

def skin(q,h):
    x,y = q
    return np.array([x,y,datum(x)-.04445*abs(y)+h])

def capsule(cx,cy,length,width):
    r=width/2
    pts=[]
    for offset,start in [(length/2-r,-90),(-length/2+r,90)]:
        for theta in np.linspace(start,start+180,9):
            a=np.radians(theta)
            pts.append([cx+offset+r*np.cos(a),cy+r*np.sin(a)])
    return np.array(pts)

bpy.ops.wm.read_factory_settings(use_empty=True)
mesh=io.Surface()
S=io.stern
up=np.array([0.,0.,1.])
tray,cover,metal,dark=range(4)
materials={"mat_0237":"/Game/Wayfarer/Materials/Instances/MI_mat_0237",
           "K01_Cover":"/Game/K01ShellMatch830/Materials/MI_K01_Sage",
           "K01_SkirtMetal":"/Game/K01ShellMatch830/Materials/MI_K01_SkirtMetal",
           "K01_Graphite":"/Game/K01ShellMatch830/Materials/MI_K01_Graphite"}
# Follow the stock underside exactly. The support ends under both seams.
for i,(a,b) in enumerate(zip(stations,stations[1:])):
    for y0,y1 in ((-45,0),(0,45)):
        loop=np.array([[a,y0],[b,y0],[b,y1],[a,y1]])
        for z,facing,slot in ((-5.,-up,tray),(-2.7,up,dark)):
            S.facet(mesh,[skin(q,z) for q in loop],facing,slot)
    for y,n in ((-45,-1),(45,1)):
        S.facet(mesh,[skin((a,y),-5),skin((b,y),-5),skin((b,y),-2.7),skin((a,y),-2.7)],[0,n,0],tray)
for x,n in ((-100,-1),(400,1)):
    for y0,y1 in ((-45,0),(0,45)):
        S.facet(mesh,[skin((x,y0),-5),skin((x,y1),-5),skin((x,y1),-2.7),skin((x,y0),-2.7)],[n,0,0],tray)

for i,(x0,x1) in enumerate([(-99.75,65.8),(67.3,231.2),(232.7,399.75)]):
    foot=S.clipped(x0,x1,-44.7,44.7,2.8)
    band=S.inset(foot,.27)
    crown=S.inset(foot,1.65)
    S.loft(mesh,foot,band,-2.74,-1.1,skin,up,cover)
    S.loft(mesh,band,crown,-1.1,-.18,skin,up,cover)
    cx=x0+18 if i==0 else x1-18
    cy=0.
    bezel=S.clipped(cx-9.7,cx+9.7,cy-8.4,cy+8.4,2.05)
    # Project broad lids on both halves of the slight transverse crown.
    # The centreline and longitudinals keep interpolation tied to the original rail.
    S.cap(mesh,crown,[bezel],skin,-.18,up,cover,14.)
    ring=S.inset(bezel,1.25)
    well=S.inset(bezel,2.)
    S.loft(mesh,bezel,ring,-.18,-.65,skin,up,metal,True)
    S.loft(mesh,ring,well,-.65,-2.25,skin,up,dark,True)
    disc=capsule(cx,cy,10.,7.1)
    groove=capsule(cx,cy,6.25,1.3)
    S.cap(mesh,well,[disc],skin,-2.25,up,metal)
    S.loft(mesh,disc,disc,-2.25,-.62,skin,up,metal)
    S.cap(mesh,disc,[groove],skin,-.62,up,metal)
    S.loft(mesh,groove,groove,-.62,-1.95,skin,up,dark,True)
    S.cap(mesh,groove,[],skin,-1.95,up,dark)
io.HERE,io.ASSET=out,"/Game/Wayfarer"
io.ORIGINS[name]=pivot
row=io.register(name,mesh,materials,list(raw["UV"]),hashlib.sha256(stock.read_bytes()).hexdigest(),
                dict(covers=3, jointsCm=[1.5,1.5], originalPivot=True))
(out/"rail.json").write_text(json.dumps(row,indent=2),encoding="utf8")
