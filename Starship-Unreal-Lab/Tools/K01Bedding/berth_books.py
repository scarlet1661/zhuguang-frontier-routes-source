"""Four casebound manuals and the bunk log's recessed bezel, mount and ceiling optic."""
from math import cos, sin, pi, radians
from pathlib import Path
import json
import sys

import bpy
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
import sliding_fronts as mesh

OUT=mesh.STUDY/"shelf-and-ceiling-a"
PAPER="mat_0128"
HINGE="mat_0000"
TOP=186.69
BOOKS=[
    ("part_01310",264.6,5.7,23.5,1.6,"mat_0035","mat_0019"),
    ("part_01309",274.0,5.4,23.0,-.6,"mat_0006","mat_0019"),
    ("part_01308",282.9,4.8,22.7,.5,"mat_0023","mat_0019"),
    ("part_01307",292.0,5.5,23.9,-1.3,"mat_0012","mat_0008"),
]


def book(spec,index):
    ident,cx,width,height,tilt,cloth,thread=spec
    part=mesh.Part(ident)
    half=width*.5
    board=.22
    near,far=-274.3,-295.0+index*.13
    arch=1.4
    def u_shape(inset):
        x=half-inset
        y=arch-inset
        return [(x,far)]+[(x*cos(a),near+y*sin(a)) for a in np.linspace(0,pi,13)]+[(-x,far)]
    outline=u_shape(0)+u_shape(board)[::-1]
    def layer(p,z):
        return [(x,y,z) for x,y in p]
    part.loft([layer(outline,0),layer(outline,height)],cloth,False,True)
    # Folded signatures fit between the boards. Their rounded fore edges are
    # set back from the cover, with a shallow channel between each gathering.
    signatures=6 if width>5 else 5
    inside=half-board-.08
    for j in range(signatures):
        a=-inside+j*2*inside/signatures
        b=-inside+(j+1)*2*inside/signatures-.023
        mid=(a+b)/2.
        def fore(x): return far+.46+.22*(1-(x/half)**2)
        perimeter=[(a,near+.16),(a,fore(a)+.055),(mid,fore(mid)),(b,fore(b)+.055),(b,near+.16)]
        part.loft([layer(perimeter,.37),layer(perimeter,height-.35-.045*(j%3))],PAPER,False,True)
    # Headbands are visible at the head and tail, in the original stock swatch.
    for z in (.32,height-.67):
        line=[(x,near+arch*.78*sin(a)) for a in np.linspace(0,pi,12) for x in [inside*cos(a)]]
        strip=line+[(x,y-.20) for x,y in reversed(line)]
        part.loft([layer(strip,z),layer(strip,z+.28)],thread,False,True)
    # A small sewn binder's band follows the curved spine on two volumes only.
    if index in (0,3):
        for z in (height*.78,height*.82) if index==0 else (height*.22,):
            angles=np.linspace(.23,pi-.23,15)
            strip=[((half+.042)*cos(a),near+(arch+.042)*sin(a)) for a in angles]
            strip.extend([((half-.02)*cos(a),near+(arch-.02)*sin(a)) for a in reversed(angles)])
            part.loft([layer(strip,z),layer(strip,z+.16)],thread,False,True)
    theta=radians(tilt)
    points=np.asarray(part.v)
    xx,zz=points[:,0].copy(),points[:,2].copy()
    points[:,0]=cx+cos(theta)*xx+sin(theta)*zz
    points[:,2]=zz*cos(theta)-xx*sin(theta)
    points[:,2]+=TOP+.016-points[:,2].min()
    part.v=points.tolist()
    return part.object()


def profile_y(part,profiles,material,cap=True):
    part.loft([mesh.plane(mesh.ring(*bounds,radius),y) for bounds,radius,y in profiles],material,False,cap)


def optical_ring(part,origin,axis,profiles,materials):
    axis=np.asarray(axis); axis/=np.linalg.norm(axis)
    across=np.cross(axis,(1.,0.,0.));across/=np.linalg.norm(across)
    other=np.cross(axis,across)
    loops=[[tuple(origin+t*axis+r*(across*cos(a)+other*sin(a))) for a in np.linspace(0,2*pi,25)[:-1]] for t,r in profiles]
    part.loft(loops,materials[0],False,True,materials=materials)


def terminal(optics):
    rear=mesh.Part("part_02638")
    shell="mat_0247"
    profile_y(rear,[
        ((207.65,252.35,162.9,189.55),1.34,-181.02),
        ((207.34,252.66,162.6,189.82),1.55,-181.48),
        ((207.4,252.6,162.65,189.74),1.62,-183.47),
        ((208.22,251.78,163.3,189.05),1.66,-186.60),
        ((209.21,250.79,164.23,188.15),1.36,-187.08)],shell)
    # The monitor cantilevers from a formed channel bolted under the shelf.
    # Its two flanges and shallow web share one section along the bend.
    beam=[(-3.25,0),(3.25,0),(3.25,-2.3),(2.89,-2.3),(2.89,-.36),(-2.89,-.36),(-2.89,-2.3),(-3.25,-2.3)]
    profiles=[]
    for y,z in ((-278.,183.1),(-269.,183.1),(-265.,182.7),(-192.,180.45),(-186.7,179.92)):
        profiles.append([(230.+x,y,z+dz) for x,dz in beam])
    rear.loft(profiles,HINGE,False,True)
    rear.box(225.4,234.6,-278.8,-269.2,183.09,184.28,HINGE)
    rear.slab((224.8,235.2,174.75,183.22),-186.76,-187.54,.77,.19,HINGE)
    lens=np.asarray(optics["lens"])
    axis=np.asarray(optics["centre"])-lens
    axis/=np.linalg.norm(axis)
    rear.slab((223.55,232.15,188.85,193.17),-181.50,-187.55,.6,.26,shell)
    optical_ring(rear,lens,axis,[(-3.0,2.03),(-2.5,2.21),(-.23,2.05),(.12,1.78),(.12,1.35),(-.10,1.32)],
                 [HINGE,HINGE,shell,HINGE,HINGE])
    optical_ring(rear,lens,axis,[(-.155,1.29),(-.06,1.29),(0.,.98)],["mat_0256","mat_0256"])
    bezel=mesh.Part("part_02639")
    def loop(x0,x1,z0,z1,r,y):return mesh.plane(mesh.ring(x0,x1,z0,z1,r),y)
    bezel.loft([
        loop(207.66,252.34,162.96,189.45,1.4,-181.28),
        loop(207.81,252.19,163.1,189.29,1.32,-180.51),
        loop(208.04,251.96,163.34,189.10,1.20,-180.22),
        loop(211.84,248.16,167.18,186.55,.59,-180.22),
        loop(212.28,247.72,167.68,186.06,.43,-179.10),
        loop(212.72,247.28,168.03,185.68,.35,-178.99),
        loop(212.72,247.28,168.03,185.68,.35,-181.28)],"mat_0246",True)
    return rear.object(),bezel.object()


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    optics=json.loads((OUT/"optics.json").read_bytes())
    books=[book(b,i) for i,b in enumerate(BOOKS)]
    objects=books+list(terminal(optics))
    gaps=[]
    for a,b in zip(books,books[1:]):
        gap=min(v.co.x for v in b.data.vertices)-max(v.co.x for v in a.data.vertices)
        assert gap>.25,(a.name,b.name,gap)
        gaps.append(round(gap,3))
    scene=OUT/"K01-Berth-Manuals-and-Log.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(scene))
    mesh.OUT=OUT
    assets=mesh.export(objects)
    report=dict(assets=assets,blendSha256=mesh.digest(scene),bookGapsCm=gaps,bookBottomCm=TOP+.016,
                shelfTopCm=TOP,screenGlass="part_02640",originalLetters="text_part_02642",
                fixedLensCm=optics["lens"],testOnly=True)
    (OUT/"geometry.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    print("Shelf prototype",[(k,v["triangles"]) for k,v in assets.items()],flush=True)


if __name__=="__main__": main()
