"""Form the marked side sheet and the stationary boarding reveal on the current K-01."""
import hashlib
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.geometry import tessellate_polygon

HERE = Path(__file__).resolve().parent
TOOLS = HERE.parents[1]
sys.path.insert(0, str(TOOLS))
from K01Nozzle832.model import build as io
from K01Windshield831.model import build as frame
from model import pressed, clip

BODY = "part_02484"
FORWARD = frame.base.KEY


def make_panel(mesh):
    # Closed perimeter on the *existing* numbered atlas. The centre recovers
    # the original skin level so the small projecting fitting keeps its seat.
    boundary = np.array([(138,80), (153,69), (630,61), (653,77),
                         (653,248), (626,273), (170,294), (138,266)], float)
    centre = np.array([387.,168.])
    def outline(inset):
        return centre + (boundary-centre) * [1-inset/245.,1-inset/100.]
    stations = [(0,0),(1.8,-.65),(3.,-.72),(8.,.45),(12.,.48),(20.,0.)]
    rings = [(outline(inset), depth) for inset,depth in stations]
    formed,count = pressed(mesh,rings,1,lambda f: f[:,1].min()>247 and f[:,4].mean()>.66)
    # The old atlas has a broad second, green band immediately above the
    # rub rail. Continue the sheet's existing paint down its folded foot,
    # keeping both the registration and amber stripe at their original UVs.
    end = np.array([(141.,27.),(648.,27.),(648.,96.),(141.,96.)])
    result=io.Surface()
    for f,s in zip(formed.faces,formed.slots):
        if s!=4 or f[:,4].mean()<.7 or f[:,2].min()>=96 or f[:,2].max()<27:
            result.faces.append(f)
            result.slots.append(s)
            continue
        cut,rest=clip(f,end,True)
        if cut is None or len(cut)<3:
            result.faces.append(f)
            result.slots.append(s)
            continue
        for outside in rest:
            result.add(outside,s)
        cut=cut.copy()
        cut[:,7]+=.00172*(cut[:,2]-96.)
        result.add(cut,s)
    return result,count


def build_reveal():
    base = frame.base
    part = base.Forward.__new__(base.Forward)
    part.mesh = io.Surface()
    # Sections across the doorway. All three facets of the upper mitres
    # continue from each jamb. The gasket sits in a real step in the metal.
    inner = [(-113,-11),(-113,18),(-113,215),(-113,254),(-107,261),(-98,270),
             (98,270),(107,261),(113,254),(113,215),(113,18),(113,-11)]
    outer = [(-151,-11),(-158,18),(-165,216),(-163,264),(-151,281),(-126,302),
             (126,302),(151,281),(163,264),(165,216),(158,18),(151,-11)]
    levels = [(0,350), (0,386), (.055,388), (.14,389), (.19,394),
              (.235,394), (.255,391.7), (.32,391.7), (.344,394.7),
              (.49,402), (.64,402.4), (.91,390), (1,378), (1,347)]
    slots = [base.GRAPHITE,frame.PRESS,frame.PRESS,base.PAINT,base.PAINT,
             frame.SEAL,frame.SEAL,frame.PRESS,base.PAINT,base.PAINT,
             base.PAINT,base.PAINT,base.PAINT,base.GRAPHITE]
    rings = []
    for (x,z),(xo,zo) in zip(inner,outer):
        # The installed return can reach 417 cm at the rear jamb. Lap it.
        land = 15.5 if x<0 else 13.0
        rings.append(np.array([(x+t*(xo-x), y+land*min(1.,(y-347)/40.), z+t*(zo-z))
                               for t,y in levels]))
    for j,(a,b) in enumerate(zip(rings,rings[1:])):
        tangent = np.subtract(inner[j+1],inner[j])
        inward = np.array([-tangent[1],0,tangent[0]])
        # Going clockwise around the opening, its interior is to the right.
        for k,slot in enumerate(slots):
            n = -inward if k==0 else inward if k>=12 else [0,1,0]
            l = (k+1)%len(slots)
            part.facet([a[k],a[l],b[l],b[k]],slot,n)
    for ring in (rings[0],rings[-1]):
        for tri in tessellate_polygon([[Vector((p[0],p[1],0)) for p in ring]]):
            part.facet(ring[list(tri)],base.GRAPHITE,[0,0,-1])
    # Two stationary threshold ends bridge the jamb-to-platform seam at
    # deck height. The landing occupies |x| <= 100 and z <= 0.
    for side in (-1,1):
        profile=[(100.65,-1.2),(101.7,0),(113.3,0),(118,-2.6),(117,-9),(100.65,-9)]
        secs = [[(side*x,y,z) for x,z in profile] for y in (348.5,386.,407.)]
        part.sweep(secs,[base.FOOT,base.SKIRT,base.PAINT,base.GRAPHITE,base.DARK,base.DARK],
                   (0,2),base.SKIRT)
    return part.mesh


def load_mesh(folder, key, pivot):
    meta = json.loads((folder/"manifest.json").read_bytes())
    spec = meta["parts"][key]
    fbx = folder/spec["fbx"]
    assert hashlib.sha256(fbx.read_bytes()).hexdigest()==spec["sha256"]
    raw = io.source.batch_models(fbx,{key})[key]
    return io.read_surface(raw,100,pivot), spec, list(raw["UV"]), meta


def write():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    io.HERE = HERE
    body, spec, uv, _ = load_mesh(TOOLS/"K01Roof840r1/model",BODY,io.ORIGINS[BODY])
    skin, count = make_panel(body)
    io.ASSET = "/Game/K01Cowl834"
    panel = io.register(BODY,skin,spec["slotAssets"],uv,spec["sha256"],{})
    stock,spec,uv,meta = load_mesh(TOOLS/"K01Windshield831/model",FORWARD,np.zeros(3))
    group = meta["features"]["boarding_door_wrap"]
    start = group["firstTriangle"]
    stop = start+group["triangles"]
    surround = build_reveal()
    # Keep the unchanged window, side cheeks, rails and shrouds from the
    # mounted FBX, including their authored UVs and normals.
    shell = io.Surface()
    shell.faces = stock.faces[:start]+surround.faces+stock.faces[stop:]
    shell.slots = stock.slots[:start]+surround.slots+stock.slots[stop:]
    io.ORIGINS[FORWARD] = np.zeros(3)
    io.ASSET = "/Game/K01Windshield831"
    reveal = io.register(FORWARD,shell,spec["slotAssets"],uv,spec["sha256"],{})
    for row in (panel,reveal):
        row["sourcePivotCm"] = row["pivotCm"]
    sides = [f for f in surround.faces if f[:,2].max()>0 and f[:,2].min()<250]
    assert all(f[:,0].min()>=112.99 or f[:,0].max()<=-112.99 for f in sides)
    report = dict(panelSourceTrianglesFormed=count,doorFrameRemoved=stop-start,
                  doorFrameAdded=len(surround.faces),forwardTrianglesCarried=len(stock.faces)-(stop-start),
                  stationaryThresholdTopCm=0,landingSideGapCm=.65,
                  openingHalfWidthToHeight250Cm=113,doorStart=start,
                  parts={BODY:panel,FORWARD:reveal})
    (HERE/"manifest.json").write_text(json.dumps(report,indent=2),encoding="utf8")
    print("BOARDING843",count,panel["triangles"],reveal["triangles"],flush=True)


if __name__=="__main__":
    write()
