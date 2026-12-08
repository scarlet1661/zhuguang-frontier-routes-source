"""The K-01 cockpit walking plate, in ship-local cm. Only the floor mesh is exported."""
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
import bmesh

sys.path.insert(0, str(Path(__file__).parent))
import cockpit_floor as floor


PART = 'part_00739'
RETURN_LIP = '--guide-track-r1' in sys.argv
OUT = floor.evidence / ('CockpitTrack736r1' if RETURN_LIP else 'CockpitTrack736')
BASE = floor.evidence / 'CockpitSill734r1'
CENTER = (floor.track_start + floor.track_end) / 2
MOUTH = 4.2
BED_HALF = 2.95 if RETURN_LIP else 2.35
BED_Z = .18
END = 110.
TOP = floor.top_z
WIDTH = floor.lane_half_width
FLOOR, PAINT, METAL, LINER = range(4)


def outer_lip(y):
    # The guide is slender across the walkway. Only its ends need space for a fixing.
    return 4.95 + 5.55 * max(0., min(1., (abs(y)-73.)/6., (104.-abs(y))/12.))


def section(y, open_channel):
    lip = outer_lip(y)
    upper = 3.82 if RETURN_LIP else 3.55
    lower = 3.13 if RETURN_LIP else 2.55
    xs = [floor.lane_start, *(CENTER+d for d in
          (-lip,-MOUTH,-upper,-lower,-BED_HALF,BED_HALF,lower,upper,MOUTH,lip)),
          floor.guide_end, floor.lane_end]
    if open_channel:
        heights = [TOP,TOP,TOP,1.38,.34,BED_Z,BED_Z,.34,1.38,TOP,TOP,TOP,TOP]
    else:
        # Take the bevel out of this plate alone. The adjacent tiles keep their edges.
        edge = max(0., min(1., (abs(y)-(WIDTH-1.6))/1.6))
        heights = [TOP-edge*1.25]*len(xs)
    return [(x,y,z) for x,z in zip(xs,heights,strict=True)]


def screw_seat(surface, corners):
    # Machine a countersink and a recessed hex socket in the plate itself.
    # The outer boundary stays a four-sided tile, shared with the surrounding steel.
    cx = (corners[0][0]+corners[2][0])/2
    cy = (corners[0][1]+corners[2][1])/2
    n = 24
    a0 = math.radians(225)
    def ring(radius, z, hexagonal=False):
        count = 6 if hexagonal else n
        corners_xy = [(cx+radius*math.cos(a0+math.tau*i/count),
                       cy+radius*math.sin(a0+math.tau*i/count)) for i in range(count)]
        segments = n//count
        result = []
        for i, (x,y) in enumerate(corners_xy):
            nx,ny = corners_xy[(i+1)%count]
            result.extend((x+(nx-x)*j/segments,y+(ny-y)*j/segments,z) for j in range(segments))
        return result

    rings = [ring(1.3,TOP),ring(1.05,1.23),ring(.96,1.23),ring(.88,1.47),
             ring(.41,1.47,True),ring(.37,.72,True)]
    for side in range(4):
        inside = [rings[0][i%n] for i in range(side*6,side*6+7)]
        surface.face([corners[side],corners[(side+1)%4],*reversed(inside)],(0,0,1),METAL)
    for outer,inner,mat in zip(rings[:-1],rings[1:],[METAL,LINER,METAL,METAL,LINER],strict=True):
        for i in range(n):
            j = (i+1)%n
            surface.face([outer[i],outer[j],inner[j],inner[i]],(0,0,1),mat)
    for i in range(n):
        surface.face([(cx,cy,.72),rings[-1][i],rings[-1][(i+1)%n]],(0,0,1),LINER)
    return (cx,cy)


def build_plate():
    ys = [WIDTH,WIDTH-1.6,END,104.,92.,79.,73.,69.25,66.75]
    ys = sorted(ys+[-y for y in ys])
    s = floor.Surface()
    screws = []
    def underside(p):
        return (p[0],p[1],floor.bottom_z)
    for ya,yb in zip(ys,ys[1:]):
        active = max(abs(ya),abs(yb)) <= END
        a,b = section(ya,active),section(yb,active)
        guide = (ya,yb) in ((-69.25,-66.75),(66.75,69.25))
        shoe = (ya,yb) in ((-92.,-79.),(79.,92.))
        finish = [PAINT if guide else FLOOR,METAL,METAL,METAL,LINER,LINER,LINER,
                  METAL,METAL,METAL,PAINT if guide else FLOOR,FLOOR]
        for j in range(len(a)-1):
            q = [a[j],a[j+1],b[j+1],b[j]]
            under = list(map(underside,q))
            if shoe and j in (1,9):
                screws.append(screw_seat(s,q))
            else:
                s.face(q,(0,0,1),finish[j] if active else FLOOR)
            s.face(under,(0,0,-1))
            for edge,on_boundary,n in ((0,ya==-WIDTH,(0,-1,0)),(2,yb==WIDTH,(0,1,0)),
                                       (3,j==0,(-1,0,0)),(1,j==len(a)-2,(1,0,0))):
                if on_boundary:
                    k = (edge+1)%4
                    s.face([q[edge],q[k],under[k],under[edge]],n)
    # The closed ends lie under the door pockets. No open shell or coplanar bottom.
    for y in (-END,END):
        top,cut = section(y,False),section(y,True)
        for j in range(len(cut)-1):
            if cut[j][2]<TOP or cut[j+1][2]<TOP:
                s.face([top[j],top[j+1],cut[j+1],cut[j]],(0,-math.copysign(1,y),0),LINER)
    # Keep the two original Unreal slot indices first, including in FBX importers
    # that encounter materials in polygon order.
    grouped = sorted(zip(s.materials,s.faces),key=lambda pair:pair[0])
    s.materials,s.faces = (list(column) for column in zip(*grouped))
    return s,screws


def main():
    OUT.mkdir(exist_ok=True)
    before = json.loads((BASE/'design.json').read_bytes())
    assert before['trackOpenCm']==[floor.track_start,floor.track_end,-END,END]
    assert before['trackBedZCm']==BED_Z and before['deckTopCm']==TOP
    bpy.ops.wm.read_factory_settings(use_empty=True)
    obj = floor.original_object(PART)
    surface,screws = build_plate()
    surface.assign(obj,PART,'mat_0236','mat_0003','mat_0230' if RETURN_LIP else 'mat_0034')
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    assert all(edge.is_manifold and edge.is_contiguous for edge in bm.edges), 'open or reversed edge'
    assert bm.calc_volume(signed=True)>0 and len(screws)==4
    bm.free()
    assert max(z for _,_,z in surface.points)==TOP
    # The entire formerly open slot still lies on the same bed; the new cheeks
    # only remove material from what used to be solid at deck height.
    assert CENTER-BED_HALF < floor.track_start < floor.track_end < CENTER+BED_HALF
    checks = [section(-66.75,True)[j] for j in (1,2,3,4,5,6,7,8,9,10)]
    checks += [section(-92.,True)[1],section(92.,True)[10],section(WIDTH,False)[0]]
    checks += [(x,y,.72) for x,y in screws]
    profile = floor.export(obj,PART,checks,directory=OUT)
    (OUT/'profiles.json').write_bytes(json.dumps([profile],indent=2).encode('utf8'))
    ox,oy,oz = profile['originCm']
    obj.location = (ox/100,-oy/100,oz/100)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'K01_CockpitGuideTrack.blend'))
    design = dict(base='CockpitShoulder735r1',oldFloor=BASE.name,
                  oldFbxSha256=hashlib.sha256((BASE/(profile['name']+'.fbx')).read_bytes()).hexdigest(),
                  owner=profile['name'],deckTopCm=TOP,trackCenterXCm=CENTER,
                  mouthWidthCm=[floor.track_end-floor.track_start,2*MOUTH],
                  bottomWidthCm=2*BED_HALF,bedZCm=BED_Z,linerDepthCm=round(TOP-BED_Z,2),
                  perimeterBevelCm=1.6,shoeOuterHalfWidthCm=outer_lip(85.5),
                  countersunkCentersCm=screws,headBelowWalkingSurfaceCm=round(TOP-1.47,2),
                  holeOuterDiameterCm=2.6,guideHeightCm=0,trackEndsYCm=[-END,END],
                  manifold=True,geometryAboveOldEnvelope=False)
    (OUT/'design.json').write_bytes(json.dumps(design,indent=2).encode('utf8'))
    print(profile['name'],profile['triangles'],profile['slots'])


if __name__=='__main__':
    main()
