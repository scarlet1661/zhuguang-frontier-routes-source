"""K-01 cargo lift deck. New forming is cut into the existing two-centimetre plate."""
import hashlib
import json
import sys
from pathlib import Path

import bpy
import numpy as np

LAB=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(LAB/"Tools"))
from K01Mast955 import model as mast

io=mast.io
ev=LAB/"Automation/Evidence"
out=ev/"K01LiftDeck956/model"
key="batch_002_part_00494"
previous=ev/"K01Mast955/guards"
old=json.loads((previous/"manifest.json").read_bytes())["parts"][key]
origin=np.array(old["sourcePivotCm"])
top=origin[2]+1.0
steel,grip,rim=range(3)
mesh=io.Surface()
up=np.array([0.,0.,1.])


def outline(x,y,w,h,c):
    return np.array([x,y])+mast.stair.section(w,h,c)


def project(p,z):
    return [p[0],origin[1]+p[1],top+z]


def face(path,holes,z,normal,slot):
    io.stern.cap(mesh,path,holes,project,z,normal,slot)


def ring(a,b,za,zb,slot,inside=False):
    for p,q,r,s in zip(a,np.roll(a,-1,axis=0),b,np.roll(b,-1,axis=0)):
        dx,dy=q-p
        normal=np.array([dy,-dx,0.])*(-1 if inside else 1)
        io.stern.facet(mesh,[project(p,za),project(q,za),project(s,zb),project(r,zb)],normal,slot)


def oval(x,y,half_length,r,angle):
    # Stadium-shaped tread land, tapering into the rolled rubber bed.
    a=np.linspace(-np.pi/2,np.pi/2,5)
    arc=np.column_stack((np.cos(a),np.sin(a)))*r+[half_length-r,0]
    shape=np.vstack((arc,-arc))
    co,si=np.cos(angle),np.sin(angle)
    return shape @ np.array([[co,si],[-si,co]])+[x,y]


def screw(pos):
    a=np.arange(12)*2*np.pi/12+np.pi/12
    return pos+np.column_stack((np.cos(a),np.sin(a)))*1.34


def panel(y0,y1):
    y=(y1+y0)/2
    h=(y1-y0)/2
    lip=outline(0,y,77.2,h,4.2)
    gutter=outline(0,y,76.8,h-.4,4.0)
    inset=outline(0,y,76.12,h-1.08,3.7)
    plate=outline(0,y,75.8,h-1.40,3.5)
    ring(lip,gutter,0,-.52,grip,True)
    # Horizontal seam bottom must keep its explicit upward normal.
    face(gutter,[inset],-.52,up,grip)
    ring(inset,plate,-.52,-.04,steel)
    shoes=[]
    for x in (-41.,41.):
        bed=outline(x,y,20.5,h-6.4,3.)
        sink=outline(x,y,20.18,h-6.72,2.8)
        ring(bed,sink,-.04,-.40,steel,True)
        lands=[]
        for cy in np.arange(y-(h-13),y+h-12,7.8):
            for sign in (-1,1):
                cx=x+sign*9.3
                axis=sign*.26
                foot=oval(cx,cy,7.65,1.24,axis)
                crown=oval(cx,cy,7.38,.94,axis)
                lands.append(foot)
                ring(foot,crown,-.40,0,steel)
                face(crown,[],0,up,steel)
        face(sink,lands,-.40,up,grip)
        shoes.append(bed)
    centres=[np.array([x,y+dy]) for x in (-69.2,69.2) for dy in (-h+5.6,h-5.6)]
    holes=[screw(pos) for pos in centres]
    face(plate,shoes+holes,-.04,up,steel)
    for pos,hole in zip(centres,holes):
        lip2=pos+(hole-pos)*.80
        ring(hole,lip2,-.04,-.22,rim,True)
        hexhole=pos+(hole[::2]-pos)*.31
        face(lip2,[hexhole],-.22,up,rim)
        throat=pos+(hexhole-pos)*.93
        ring(hexhole,throat,-.22,-.44,grip,True)
        face(throat,[],-.44,up,grip)
    return lip


def make():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    out.mkdir(parents=True,exist_ok=True)
    io.HERE,io.ASSET=out,"/Game/Wayfarer"
    src=previous/old["fbx"]
    assert hashlib.sha256(src.read_bytes()).hexdigest()==old["sha256"]
    raw=io.source.batch_models(src,{key})[key]
    stock=io.read_surface(raw,100,origin)
    assert len(stock.faces)==1620 and stock.slots.count(steel)==12
    for f,slot in zip(stock.faces,stock.slots):
        if slot!=steel:
            mesh.faces.append(f);mesh.slots.append(slot)
    plateau=outline(0,0,94.52,81.52,2.15)
    broad=outline(0,0,95.,82.,2.45)
    belly=outline(0,0,94.57,81.57,2.18)
    ring(belly,broad,-2,-1.64,steel)
    ring(broad,broad,-1.64,-.48,steel)
    ring(broad,plateau,-.48,0,rim)
    # The unbroken strip between the trays is centred on the two lift attachment shoes.
    front=panel(-74.5,7.9)
    rear=panel(14.1,74.5)
    face(plateau,[front,rear],0,up,rim)
    # Shallow relieved underside leaves continuous perimeter and transverse bearing lands.
    relief=[]
    for lower,upper in [(-72.5,7.8),(14.2,72.5)]:
        y=(lower+upper)*.5; half=(upper-lower)*.5
        for x in (-38.,38.):
            outer=outline(x,y,35.8,half,4.)
            inner=outline(x,y,34.7,half-1.1,3.55)
            relief.append(outer);ring(outer,inner,-2.,-1.43,steel,True)
            face(inner,[],-1.43,-up,steel)
    face(belly,relief,-2.,-up,steel)
    assert np.isfinite(mesh.faces).all()
    start=1620-12
    new=np.asarray(mesh.faces)[start:,:,:3].reshape(-1,3)
    assert np.all(new.min(0)>=origin+[-95.001,-82.001,-1.001])
    assert np.all(new.max(0)<=origin+[95.001,82.001,1.001])
    io.ORIGINS[key]=origin
    row=io.register(key,mesh,old["slotAssets"],list(raw["UV"]),old["sha256"],
                    dict(sourcePivotCm=origin.tolist(),unchangedSeatTriangles=start))
    assert row["slots"]==old["slots"]
    (out/"manifest.json").write_text(json.dumps({"parts":{key:row}},indent=2),encoding="utf-8")
    print("Deck exported:",row["triangles"],"triangles;",start,"bearing-seat triangles retained")


if __name__=="__main__":
    make()
