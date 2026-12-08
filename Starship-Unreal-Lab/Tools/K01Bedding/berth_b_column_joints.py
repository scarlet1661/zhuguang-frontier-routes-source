"""Tie the B reading-column's upper shoulder and lower return into the installed bunk."""
from math import cos, pi, sin
from pathlib import Path
import json
import sys

import bpy
import bmesh
import numpy as np
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
import sliding_fronts as geo

BASE=geo.STUDY/"berth-reading-zone-b/left/r2"
EVEN_CROWN="--even-crown" in sys.argv
OUT=geo.STUDY/"berth-reading-zone-b-joints/left"/("final" if EVEN_CROWN else "")
PART="part_00156"
MAT="mat_0132"
BACK=-307.42
FACE=-298.
TOP_Y=-305.88

def ease(t):
    t=max(0.,min(1.,t))
    return t*t*(3.-2.*t)

def front(x,z):
    if z>=176.8:
        # Both ends of the transition are vertical tangencies. At the top the
        # sheet enters the undercut of the header on the same plane as the liner.
        t=(z-176.8)/(195.67-176.8)
        q=ease(t)
        y=FACE+(TOP_Y-FACE)*q
        if EVEN_CROWN:
            return y
        side=min(x-88.8,143.-x)
        # Fade the old hard side return precisely where the header meets it.
        y-=min(y-TOP_Y, 2.9)*sin(pi*min(max(t,0.),1.))**2*(1-ease(side/4.8))
        return y
    if z<86.0:
        # The lower fold returns around the head corner, easing across the
        # mattress' rounded rear corner. A single real sheet edge closes it.
        t=max(0.,min(1.,(z-63.24)/(86.0-63.24)))
        ease_side=1.-ease((x-89.4)/13.0)
        scale=(1.-(max(0.,2*t-t*t))**.5)
        return FACE+(2.22+5.9*ease_side)*scale
    return FACE

def new_sheet():
    sheet=geo.Part(PART)
    zs=[63.24+(86-63.24)*(1-cos(t)) for t in np.linspace(0,pi/2,22)]
    zs+=[95.,118.,150.]
    zs+=np.linspace(176.8,195.67,25).tolist()
    rings=[]
    for z in zs:
        def path(left,right,thickness):
            r=.82-thickness
            p=[(left,BACK+.05)]
            for a in np.linspace(0,pi/2,7):
                x=left+r*(1-cos(a))
                p.append((x,front(x,z)-thickness-r+r*sin(a)))
            # Extra vertices near the corners resolve the taper of the head and foot.
            for x in (90.,91.,92.,93.,94.5,96.,98.,99.4,100.4,101.4,102.4,103.4,104.4,
                      106.,132.,135.,137.,138.5,139.5,140.5,141.6):
                p.append((x,front(x,z)-thickness))
            for a in np.linspace(pi/2,0,7):
                x=right-r*(1-cos(a))
                p.append((x,front(x,z)-thickness-r+r*sin(a)))
            p.append((right,BACK+.05))
            return p
        sections=path(88.8,143.,0.)+path(88.98,142.82,.18)[::-1]
        rings.append([(x,y,z) for x,y in sections])
    # Compact 0.23 cm hem behind the foot, tucked under without a downturned flange.
    rings.insert(0,[(x,y-.13,z-.13) for x,y,z in rings[0]])
    rings.insert(0,[(x,y-.19,z-.10) for x,y,z in rings[0]])
    # Attach the crown to the frame undercut instead of closing it with a visible cap.
    rings.append([(x,-307.38+.10*(y+307.38),195.72) for x,y,_ in rings[-1]])
    sheet.loft(rings,MAT,False,True)
    obj=sheet.object()
    for p in obj.data.polygons:
        p.use_smooth=len(p.vertices)==4
    return obj

def surface(obj):
    obj.data.calc_loop_triangles()
    return BVHTree.FromPolygons([v.co.copy() for v in obj.data.vertices],
        [t.vertices[:] for t in obj.data.loop_triangles],all_triangles=True)

def screen(point):
    camera=np.array([0.,15.,160.])
    look=np.array([210.,-234.,98.])-camera
    look/=np.linalg.norm(look)
    right=np.cross([0.,0.,1.],look);right/=np.linalg.norm(right)
    up=np.cross(look,right)
    vec=np.array(point)-camera
    scale=640./np.tan(76.*pi/360.)/np.dot(vec,look)
    return np.array([640.+scale*np.dot(vec,right),360.-scale*np.dot(vec,up)])

def main():
    OUT.mkdir(exist_ok=True,parents=True)
    source=BASE/"K01-Berth-B-Reading-Column.blend"
    base=json.loads((BASE/"geometry.json").read_bytes())
    assert geo.digest(source)==base["blendSha256"]
    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.preferences.filepaths.save_version=0
    frame=bpy.data.objects[PART]
    # Remove just the folded sheet. Preserve the complete picture frame and its location.
    bm=bmesh.new();bm.from_mesh(frame.data)
    idx=frame.data.materials.find(MAT)
    assert idx>=0
    protected=sum(1 for f in bm.faces if f.material_index!=idx)
    verts={v for f in bm.faces if f.material_index==idx for v in f.verts}
    assert not any(f.material_index!=idx for v in verts for f in v.link_faces)
    bmesh.ops.delete(bm,geom=list(verts),context="VERTS")
    assert len(bm.faces)==protected
    bm.to_mesh(frame.data);bm.free();frame.data.update()
    panel=new_sheet()
    tree=surface(panel)
    check={}
    for key,folder,name in [('bedDeck','underbunk-fronts/sliding-e','part_00146'),
            ('mattress','turned-back-b/mattress-and-deck-r1','part_00147'),
            ('header','berth-header-fabric-continuous','part_00004')]:
        src,=(geo.STUDY/folder).glob("*.blend")
        with bpy.data.libraries.load(str(src),link=False) as (_,dst):
            dst.objects=[name]
        other=surface(dst.objects[0])
        points=[v.co.copy() for v in panel.data.vertices if
                (v.co.z>195.60 if key=='header' else v.co.z<86.)]
        overlap=tree.overlap(other)
        check[key]=dict(faceIntersections=len(overlap),minVertexDistanceCm=min(other.find_nearest(p)[3] for p in points))
        assert not overlap,(key,len(overlap))
    old_tip=(89.63,-298+18.45,64.6);new_tip=(89.63,front(89.63,63.24),63.24)
    # At Z190 the original crown already began, but curved up to a flat end.
    a=(190.-184.5)/11.3
    old_high=(139.,-298.-7.95*(1.-np.sqrt(1.-a*a)),190.)
    new_high=(139.,front(139.,190.),190.)
    projected=dict(aisle720=dict(footTipDeltaPx=float(np.linalg.norm(screen(old_tip)-screen(new_tip))),
        oldFoot=screen(old_tip).tolist(),newFoot=screen(new_tip).tolist(),
        crownShoulderDeltaPx=float(np.linalg.norm(screen(old_high)-screen(new_high))),
        oldShoulder=screen(old_high).tolist(),newShoulder=screen(new_high).tolist()))
    bpy.ops.object.select_all(action="DESELECT")
    panel.select_set(True);frame.select_set(True)
    bpy.context.view_layer.objects.active=frame
    bpy.ops.object.join()
    scene=OUT/"K01-Berth-B-Column-Soft-Junctions.blend"
    crown_validated=None
    if EVEN_CROWN:
        early,=OUT.parent.glob("*.blend")
        with bpy.data.libraries.load(str(early),link=False) as (_,loaded):
            loaded.objects=[PART]
        before=loaded.objects[0].data
        now=frame.data
        assert len(before.vertices)==len(now.vertices)
        changed=[(a,b) for a,b in zip(before.vertices,now.vertices,strict=True) if a.co!=b.co]
        assert changed and all(a.co.x==b.co.x and a.co.z==b.co.z and a.co.z>176.8 for a,b in changed)
        crown_validated=dict(vertices=len(changed),lowerSectionByteIdentical=True,
             maxDepthChangeCm=max(abs(a.co.y-b.co.y) for a,b in changed),
             frontDepthSpreadCm=max(max(front(x,z) for x in (89,94,110,138,142))-
                 min(front(x,z) for x in (89,94,110,138,142)) for z in np.linspace(176.8,195.67,25)))
    bpy.ops.wm.save_as_mainfile(filepath=str(scene))
    geo.OUT=OUT
    assets=geo.export([frame])
    row=assets[PART];previous=base["assets"][PART]
    assert row["slots"]==previous["slots"] and row["pivot"]==previous["pivot"]
    row["bindings"]=previous["bindings"]
    row["sha256"]=geo.digest(OUT/"fbx"/(Path(row["asset"]).name+".fbx"))
    report=dict(assets=assets,sourceRelative=source.relative_to(geo.STUDY).as_posix(),
        sourceBlendSha256=base["blendSha256"],blendSha256=geo.digest(scene),
        unchangedPictureFramePolygons=protected,unchangedLampPartIds=['part_00158','part_00159','part_01314'],
        physicalChecks=check,projection=projected,computedOn='mesh, not Shipping',testOnly=True,desktopInstalled=False)
    if crown_validated:
        report["crownChangeFromFirstJoint"]=crown_validated
    (OUT/"geometry.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print("Junctions:",check,projected,flush=True)

if __name__=="__main__":
    main()
