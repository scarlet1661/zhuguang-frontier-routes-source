"""Folded steel service rail and matched splashback for the K-01 living quarters, in ship cm."""
import json
from pathlib import Path
import sys

import bpy


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sliding_fronts as mesh

OUT = mesh.STUDY / "living-service-wall-b/r2-stock-face"
PAINT = "mat_0234"
ENAMEL = "mat_0133"
EDGE = "mat_0020"
STAINLESS = "mat_0002"
HEIGHT = 40.
MODULES = [
    ("part_02379", "part_02380", -228.8, -80.13),
    ("part_02376", "part_02377", -79.87, 79.87),
    ("part_02373", "part_02374", 80.13, 239.87),
    ("part_02370", "part_02371", 240.13, 388.2),
]
# A double bend drops the kitchen rail below the existing overhead cabinet.
# It rises at its sink-side end; the small joints coincide with the hull frames.
BEND = (19., 23., 27., 30., 55., 58., 62., 66.)
LIFTS = (0., .55, 2.4, 5., 38.6, 41.2, 43.05, 43.6)


def sill(x):
    if x <= BEND[0]:
        return 112.0
    for a, b, v, w in zip(BEND, BEND[1:], LIFTS, LIFTS[1:]):
        if x <= b:
            return 112.0 + v + (w-v)*(x-a)/(b-a)
    return 155.6


def sweep(p, xs, section, mat):
    p.loft([[(x, y, z) for y, z in section(x)] for x in xs],
           mat, False, True)


def skin(part, xs, upper, line=sill):
    def profile(x):
        bottom, top = (line(x)+HEIGHT+.22, 225.7) if upper else (65.8, line(x)-.22)
        # The face folds back to the stock mounting plane at both ends.
        folded = [(-312.6,bottom),(-308.86,bottom),(-308.48,bottom+.16),
                (-308.28,bottom+.56),(-308.28,top-.56),(-308.48,top-.16),
                (-308.86,top),(-312.6,top),(-312.6,top-.65),(-309.02,top-.65),
                (-309.02,bottom+.65),(-312.6,bottom+.65)]
        if upper:
            # The stock cream part_02374 is at Y=-308.60, and the darker backplate
            # starts at -312.25. Match the former with a 2 mm rear clearance.
            return [(y - .52, z) for y, z in folded]
        return folded
    sweep(part, xs, profile, PAINT)


def channel(part, xs, line=sill, lip_scale=None):
    # A single continuous front face set back between two rolled lips. The rear
    # return follows the same bend as the visible face, keeping sheet thickness.
    yz = [(-310.45,0.),(-307.32,0.),(-306.72,.17),(-306.41,.54),(-306.41,1.02),
          (-306.75,1.35),(-307.91,1.56),(-308.46,2.06),(-308.72,2.67),
          (-308.72,HEIGHT-2.67),(-308.46,HEIGHT-2.06),(-307.91,HEIGHT-1.56),
          (-306.75,HEIGHT-1.35),(-306.41,HEIGHT-1.02),(-306.41,HEIGHT-.54),
          (-306.72,HEIGHT-.17),(-307.32,HEIGHT),(-310.45,HEIGHT),
          (-310.45,HEIGHT-.63),(-308.16,HEIGHT-.63),(-309.02,HEIGHT-1.72),
          (-309.34,HEIGHT-2.49),(-309.34,2.49),(-309.02,1.72),(-308.16,.63),
          (-310.45,.63)]
    def section(x):
        if lip_scale is None:
            return [(y, line(x) + z) for y, z in yz]
        scale = lip_scale(x)
        return [(min(y, -308.72) + max(0., y + 308.72) * scale, line(x) + z)
                for y, z in yz]
    sweep(part, xs, section, ENAMEL)


def mount_plate(part, x0, x1, z0, z1, front):
    # All plates are behind the original fixtures. Each meets the stock rear
    # mount at its own depth, rather than pulling equipment towards the aisle.
    small_plate(part,x0,x1,z0,z1,front,-308.78,.84,EDGE)


def small_plate(part,x0,x1,z0,z1,front,back,radius,mat):
    # Small stamped mounts, viewed edge-on: two facets per rounded corner are sufficient.
    bevel=min(.14,(front-back)*.32,radius*.5)
    outline=mesh.ring(x0,x1,z0,z1,radius,n=2)
    inner=mesh.ring(x0+bevel,x1-bevel,z0+bevel,z1-bevel,radius-bevel,n=2)
    part.loft([mesh.plane(outline,back),mesh.plane(outline,front-bevel),
               mesh.plane(inner,front)],mat,False,True)


def main_wall(positions=BEND, line=sill, lip_scale=None):
    objects = []
    for low_id, high_id, left, right in MODULES:
        lo, hi = mesh.Part(low_id), mesh.Part(high_id)
        xs = [left] + [x for x in positions if left<x<right] + [right]
        skin(lo,xs,False,line)
        skin(hi,xs,True,line)
        channel(hi,xs,line,lip_scale)
        if left<96.<right:
            mount_plate(hi,97.3,132.7,158.1,187.8,-306.63)
            mount_plate(hi,138.8,145.2,180.6,192.2,-302.98)
            mount_plate(hi,184.1,187.5,179.75,185.95,-308.29)
        if left<310.<right:
            mount_plate(hi,308.5,311.9,179.75,185.95,-308.29)
        terminal = left if left==MODULES[0][2] else right if right==MODULES[-1][3] else None
        if terminal is not None:
            a,b = (left,left+.64) if terminal==left else (right-.64,right)
            small_plate(hi,a,b,line(a)+.20,line(a)+HEIGHT-.20,-306.49,-308.88,.26,ENAMEL)
        objects.extend([lo.object(),hi.object()])
    return objects


def splashbacks():
    # Three serviceable sheet fronts share a 3 mm butt joint. The lower edge
    # has a real turned drip lip; the wall behind the cups and sink stays washable.
    pieces = [("part_00200",-151.9,-93.99), ("part_00199",-93.69,-35.91),
              ("part_00198",-35.61,22.25)]
    objects = []
    for id_,a,b in pieces:
        panel = mesh.Part(id_)
        # The warm stainless return at the bottom is in the original pale slot.
        # Use enamel for the main face and satin edges at the two real end returns.
        yz = [(-308.52,114.12),(-306.52,114.12),(-305.99,114.42),(-305.83,114.88),
              (-305.83,148.84),(-306.14,149.25),(-306.68,149.42),(-308.52,149.42),
              (-308.52,148.91),(-306.40,148.82),(-306.40,115.07),(-308.52,114.69)]
        sweep(panel,(a,b),lambda x:yz,EDGE)
        drip=[(-307.88,113.32),(-304.97,113.32),(-304.49,113.59),(-304.43,113.92),
              (-304.79,114.29),(-306.11,114.66),(-307.88,114.69)]
        sweep(panel,(a,b),lambda x:drip,"mat_0001")
        if id_ in ("part_00200","part_00198"):
            xx = a+.40 if id_=="part_00200" else b-.40
            small_plate(panel,xx-.34,xx+.34,114.54,148.97,-305.69,-307.85,.21,STAINLESS)
        objects.append(panel.object())
    return objects


if __name__=="__main__":
    OUT.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    objects = main_wall()+splashbacks()
    scene = OUT/"K01-Living-Service-Wall-B.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(scene))
    mesh.OUT=OUT
    assets=mesh.export(objects)
    (OUT/"geometry.json").write_text(json.dumps(dict(
        design="B",blendSha256=mesh.digest(scene),assets=assets,
        moduleXcm=[[a,b] for _,_,a,b in MODULES],
        railLowerZcm={"galley":sill(-100.),"berth":sill(200.)},railHeightCm=HEIGHT,
        bendXcm=list(BEND),panelTwistDegrees=0,wallJointCm=.26,
        kitchenCoverJointCm=.30,addCollision=False,
        upperSheetFrontYcm=-308.8,stockUpperFaceYcm=-308.6,backplateFrontYcm=-312.25
    ),indent=2),encoding="utf-8")
    print("living wall", {k:v["triangles"] for k,v in assets.items()}, flush=True)

