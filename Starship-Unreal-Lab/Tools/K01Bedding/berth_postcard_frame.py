"""Form a narrow rolled frame and printed card on the berth wall's existing shoe."""
import json
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sliding_fronts as geo

OUT = geo.STUDY / "berth-postcard-c"
SCENE = OUT / "K01-Berth-Postcard-C.blend"
CX, CZ = 115., 173.
SHOE = -306.63
RIM, INK = "mat_0002", "mat_0021"
OUTER_W, OUTER_H = 38., 30.656
OPEN_W, OPEN_H = 36.72, 29.376
PAPER_W, PAPER_H = 36.90, 29.52


def outline(w, h, r, depth):
    return geo.plane(geo.ring(CX-w/2, CX+w/2, CZ-h/2, CZ+h/2, r, n=4), SHOE+depth)


def create():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    OUT.mkdir(exist_ok=True, parents=True)
    outer = geo.Part("part_00156")
    # The section doubles back at the aperture and at the outer margin.
    # The metallic glint runs only along the break in the formed stock.
    section = [
        (37.68, 30.336, .84, .28), (37.93,30.586,.95,.34),
        (OUTER_W,OUTER_H,1.00,.44), (OUTER_W,OUTER_H,1.00,1.31),
        (37.95,30.606,.98,1.43), (37.81,30.466,.90,1.51),
        (37.69,30.346,.84,1.53), (37.08,29.736,.54,1.53),
        (36.88,29.536,.46,1.49), (36.76,29.416,.40,1.43),
        (OPEN_W,OPEN_H,.38,1.35), (OPEN_W,OPEN_H,.38,1.24),
        (36.79,29.446,.42,1.20), (37.12,29.776,.53,1.20),
        (37.12,29.776,.53,.92), (37.59,30.246,.77,.92),
        (37.59,30.246,.77,.31)]
    outer.loft([outline(*s) for s in section], RIM)
    # Backing carries the thin paper sheet and sits inside the rear return.
    outer.slab((CX-18.69,CX+18.69,CZ-14.95,CZ+14.95),SHOE+1.00,SHOE+.75,.67,.075,RIM)
    # Two short folded wall cleats seat on the existing 35.4 x 29.7 cm shoe.
    # Their bent upper flanges overlap the backing. They never reach the face.
    for x in (CX-10.3,CX+10.3):
        yz=[(-.055,-3.5),(.10,-3.5),(.10,1.4),(.20,1.52),
            (.74,1.65),(.82,1.76),(.82,3.50),(.66,3.50),
            (.66,1.84),(.57,1.78),(.07,1.67),(-.055,1.50)]
        outer.loft([[(x+dx,SHOE+y,CZ+z) for y,z in yz] for dx in (-2.4,2.4)],RIM,False,True)
    frame=outer.object()

    paper=geo.Part("part_00157")
    paper.loft([outline(PAPER_W,PAPER_H,.44,1.015),
                outline(PAPER_W,PAPER_H,.44,1.135)],INK,False,True)
    print_object=paper.object()
    lay=print_object.data.uv_layers[0]
    for loop in print_object.data.loops:
        pos=print_object.data.vertices[loop.vertex_index].co
        lay.data[loop.index].uv=((pos.x-CX)/PAPER_W+.5,(pos.z-CZ)/PAPER_H+.5)
    # Facing the bunk, image right is ship +X and image top is +Z. UE converts
    # Blender bottom-origin V on import in accordance with the normal FBX path.
    front=max(print_object.data.polygons,key=lambda f:-f.normal.y)
    assert front.normal.y < -.999 and abs(front.center.y + SHOE + 1.135)<.001
    assert abs(OPEN_W/OPEN_H-1.25)<.0001
    # Paper extends past the lip with a real gap below its underside.
    assert PAPER_W>OPEN_W and PAPER_H>OPEN_H and 1.135 < 1.20
    bpy.ops.wm.save_as_mainfile(filepath=str(SCENE))
    geo.OUT=OUT
    rows=geo.export([frame,print_object])
    for part,record in rows.items():
        record["sha256"]=geo.digest(OUT/"fbx"/(Path(record["asset"]).name+".fbx"))
        if part=="part_00157":
            record["bindings"]={INK:"/Game/Wayfarer/K01BerthPostcard/M_K01_KeepsakePaper"}
    report={"design":"C / shallow folded postcard frame on stock berth-wall shoe",
            "assets":rows,"blendSha256":geo.digest(SCENE),"addCollision":False,
            "outerWidthHeightCm":[OUTER_W,OUTER_H],"clearApertureWidthHeightCm":[OPEN_W,OPEN_H],
            "visibleRimCm":round((OUTER_W-OPEN_W)/2,3),
            "frontFromShoeCm":1.53,"cardSurfaceBehindFrontCm":.395,
            "cardClearanceBelowReturnCm":.065,"paperLightResponse":"non-emissive",
            "shoeYcm":SHOE,"inkOrientation":"left to right = increasing ship X, up = increasing ship Z",
            "replaces":["part_00156","part_00157"],"supersededLegend":"text_part_01313",
            "desktopInstalled":False}
    (OUT/"geometry.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    print("asset ready",[(k,r["triangles"]) for k,r in rows.items()],flush=True)


if __name__ == "__main__":
    create()
