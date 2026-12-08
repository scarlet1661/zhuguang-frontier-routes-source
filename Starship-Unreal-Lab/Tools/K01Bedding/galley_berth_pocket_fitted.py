"""Fit the selected C pocket into a lower plinth and cope the worktop's left return."""
import math
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import galley_berth_pocket_model as original
from sliding_fronts import Part, plane, ring


KICK, WARM = "mat_0233", "mat_0130"
REAR = -308.28
FRONT = -293.00


def pocket():
    p = Part("C-Pocket")
    # The first outer ring seats against the wall. From there the lid slopes
    # down into the mouth. The bottom return rises from an inset plinth.
    rings = [
        (23.38, 89.16, 6.02, 65.68, 1.30, REAR),
        (23.37, 89.17, 6.02, 65.57, 1.28, REAR+.24),
        (23.56, 89.00, 8.07, 54.26, 1.56, FRONT-.39),
        (23.67, 88.89, 8.20, 54.05, 1.45, FRONT-.17),
        (23.87, 88.69, 8.38, 53.86, 1.29, FRONT),
        (26.13, 86.43, 32.45, 52.20, 1.95, FRONT),
        (26.30, 86.26, 32.58, 52.04, 1.80, FRONT-.12),
        (26.54, 86.02, 32.50, 51.78, 1.65, FRONT-.43),
        (26.70, 85.86, 31.86, 51.62, 1.62, FRONT-1.02),
        (26.87, 85.69, 31.55, 51.45, 1.57, FRONT-1.55),
        (28.17, 84.40, 31.55, 50.47, 1.66, REAR+3.09),
        (28.84, 83.71, 31.69, 50.21, 1.63, REAR+1.69),
        (29.35, 83.20, 32.30, 49.64, 1.42, REAR+1.08),
    ]
    loops = [p.loop(plane(ring(*row[:5], n=8), row[-1])) for row in rings]
    p.face(loops[0][::-1], KICK)
    for a,b,mat in zip(loops, loops[1:], [KICK]*5+[WARM]*7):
        for i in range(len(a)):
            j = (i+1)%len(a)
            p.face((a[i], a[j], b[j], b[i]), mat)
    p.face(loops[-1], WARM)
    # Black recessed base touches the existing deck. Its turned ends and the
    # 0.8/0.9 cm side reveals keep it visually distinct from the furniture.
    base = [(-307.93,1.58),(-298.72,1.58),(-298.45,1.87),
            (-298.45,7.47),(-298.76,7.67),(-307.93,6.39)]
    p.loft([[(x,y,z) for y,z in base] for x in (24.12,88.38)], KICK,False,True)
    for x in (28.60,76.20):
        p.box(x,x+3.,-308.56,-307.93,22.,24.4,KICK)
    return p


def journal():
    p=original.journal()
    # A pocket-format log lies behind the rolled lip. The original textile
    # spine and retention band retain their full relief and page height.
    p.v=[(x,-295.27+(y+278.35)*.48,z-16.75) for x,y,z in p.v]
    return p


class WorktopReturn(Part):
    def object(self):
        obj=super().object()
        # The installed top uses one texture repeat per 8 cm on both UV sets.
        for face in obj.data.polygons:
            if obj.data.materials[face.material_index].name != original.METAL:
                continue
            for layer in obj.data.uv_layers:
                for corner in face.loop_indices:
                    layer.data[corner].uv *= 12.5
        return obj


def splash():
    p=WorktopReturn("C-Splash")
    # Follow the actual unified-worktop rim at each height, including the
    # quarter-round front corner, with a 1.4 mm separation at the joint.
    def lip(inset,z):
        cx, cy = -149.7, -185.25
        radius=2.8-inset
        r=radius+.14
        right=cx-r
        left=-190.75
        rear=-308.33
        pts=[(left,rear,z),(right,rear,z),(right,cy,z)]
        max_angle=math.asin(radius/r)
        for n in range(1,13):
            angle=max_angle*n/12
            pts.append((cx-r*math.cos(angle),cy+r*math.sin(angle),z))
        front=cy+radius
        pts.extend([(left+.77,front,z),(left+.26,front-.12,z),
                    (left+.04,front-.42,z),(left,front-.76,z)])
        return pts
    profile=((1.17,108.19),(.99,108.17),(.84,108.10),(.78,108.00),
             (.80,107.88),(.88,107.77),(1.10,107.71))
    p.loft([lip(i,z) for i,z in profile],original.METAL,False,True)
    # Backing folded from the same finish as the real carrier, part_00164.
    carrier=[(-308.33,107.71),(-184.53,107.71),(-184.29,107.43),
             (-184.29,105.31),(-184.49,104.99),(-185.02,104.64),
             (-185.60,104.62),(-185.60,100.65),(-185.94,100.21),
             (-187.,100.02),(-188.,100.02),(-188.,106.12),(-308.33,106.12)]
    p.loft([[(x,y,z) for y,z in carrier] for x in (-190.66,-152.53)],original.SHELL,False,True)
    def upstand(y,top):
        return [(-190.73,y,108.16),(-190.73,y,top-.28),(-190.64,y,top),
                (-190.35,y,top+.10),(-190.12,y,top-.03),(-190.03,y,top-.36),
                (-190.03,y,108.91),(-189.84,y,108.63),(-189.53,y,108.54),
                (-187.87,y,108.54),(-187.87,y,108.17)]
    p.loft([upstand(y,h) for y,h in ((-308.26,130.70),(-304,130.70),
            (-300,130.33),(-192.02,110.72),(-187.77,109.95),(-186.70,109.62))],
            original.METAL,False,True)
    for y in (-298.,-227.):
        sec=[(-190.75,106.07),(-152.55,106.07),(-152.55,104.94),
             (-186.85,99.86),(-190.75,99.86)]
        p.loft([[(x,t,z) for x,z in sec] for t in (y,y+.61)],original.SHELL,False,True)
    return p


def main():
    original.OUT=original.geo.STUDY/"galley-berth-pocket-c/fitted/model"
    top=original.geo.STUDY.parent/"K01GalleySinkStudy/lower-cabinets/unified-worktop/geometry.json"
    import json
    actual=json.loads(top.read_bytes())
    assert actual["worktopFit"]["dryTopShipZCm"]==108.19
    edge=actual["assets"]["part_00167"]
    assert abs(edge["bounds"][0][0]+edge["pivot"][0]-(-151.72))<.001
    assert abs(edge["bounds"][1][1]+edge["pivot"][1]-(-183.23))<.001
    fit=dict(stockWorktopReportSHA=original.geo.digest(top),stockWorktopTopCm=108.19,
             fittedReturnTopCm=108.19,stockAndReturnFrontRimYcm=-183.23,
             stockCounterToReturnRadialSeamCm=.14,wallKickFrontYcm=-308.5,
             wallSkinAtSillYcm=REAR,stockUpperSkinBottomZcm=65.80,pocketRearTopZcm=65.68,
             upperReturn="continuous dark slope from stock wall face to aperture",mouthYcm=FRONT,
             firstMouthYcm=-276.20,mouthSetBackFromFirstCm=16.8,
             darkPlinthBaseZcm=6.02,deckFaceMaxZcm=1.7,recessedPlinthFootDepthCm=5.45,
             recessedPlinthFootZcm=1.58,bedFrameXcm=90.,worktopEndXcm=21.72,
             lowerKickMaterial=KICK,pocketLinerMaterial=WARM,footGuardSameAsFirst=True)
    original.build((pocket,journal,splash,original.foot),fit)


if __name__=="__main__":
    main()
