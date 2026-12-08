"""Filter A cover and ferrule, on their original K-01 pivots in ship centimetres."""
import importlib.util
import json
import math
from pathlib import Path

import bpy

LAB = Path(__file__).resolve().parents[2]
OUT = LAB / 'Automation/Evidence/PumpFilter739r1'
SPEC = importlib.util.spec_from_file_location('wheel_builder', LAB/'Tools/PumpHandwheel739/model.py')
wheel_builder = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(wheel_builder)
wheel_builder.OUT = OUT
Geometry = wheel_builder.Geometry

COVER = 'batch_008_part_01570'
FERRULE = 'batch_008_part_01571'
CAST, STEEL, RUBBER = 'mat_0026', 'mat_0003', 'mat_0000'
RIM_SEGMENTS = 36
PIVOT_Z = 149.


def xy(radius, angle):
    return (radius*math.cos(angle), radius*math.sin(angle))


def zloft(mesh, profile, sides, material, *, center=(0., 0.), phase=0., loop=True, smooth=True):
    rings = []
    for radius, z in profile:
        rings.append([(center[0]+radius*math.cos(phase+i*math.tau/sides),
                       center[1]+radius*math.sin(phase+i*math.tau/sides), z)
                      for i in range(sides)])
    mesh.loft(rings, material, loop=loop, smooth=smooth)


def ear(angle):
    # Each head has a flat seat. The outside edge retreats between the six seats.
    offset = abs((math.degrees(angle)-90.+30.) % 60.-30.)
    t = max(0., min(1., (offset-10.)/13.))
    return 1.-t*t*(3.-2.*t)


def cast_cover(mesh, axes):
    # A single continuous casting, with six actual through-bores in the flange.
    # Both walls and the annular sector faces refer to the same edge vertices.
    vertices = {}
    mesh.slots.append(CAST)

    def vertex(point):
        key = tuple(round(v, 7) for v in point)
        if key not in vertices:
            vertices[key] = len(mesh.vertices)
            mesh.vertices.append(point)
        return vertices[key]

    def face(points, smooth=True):
        mesh.faces.append(tuple(vertex(p) for p in points))
        mesh.styles.append((0, smooth))

    def bridge(a, b, smooth=True):
        for i in range(len(a)):
            j = (i+1) % len(a)
            face((a[i], a[j], b[j], b[i]), smooth)

    def point(angle, radius, z):
        return (*xy(radius, angle), z-PIVOT_Z)

    def outer(angle):
        return 6.69+1.10*ear(angle)

    flange_top = 146.07

    def row(radius, z):
        angles = [i*math.tau/RIM_SEGMENTS for i in range(RIM_SEGMENTS)]
        return [point(a, radius(a), z(a)) for a in angles]

    rim = [
        row(lambda a: outer(a)-.14, lambda a: 145.06),
        row(outer, lambda a: 145.22),
        row(outer, lambda a: flange_top-.15),
        row(lambda a: outer(a)-.15, lambda a: flange_top),
    ]
    for lower, upper in zip(rim, rim[1:]):
        bridge(lower, upper)

    # The underside, central passage, neck and top run continuously back to the
    # inner edge of the six bolt lands. The neck fits the existing 6.6 cm pipe.
    section = [
        (4.64,145.06), (3.35,145.06), (3.35,151.90), (3.73,151.90),
        (3.84,151.78), (3.84,151.26), (3.89,151.15), (4.75,149.92),
        (4.81,149.80), (4.81,146.38), (4.77,146.22),
    ]
    rows = []
    for radius,z in section:
        rows.append(row(lambda a,r=radius:r,lambda a,h=z:h))
    rows.append(row(lambda a:4.64, lambda a:flange_top))
    for first, second in zip(rows, rows[1:]):
        bridge(first, second)

    for cx,cy in axes:
        middle = math.atan2(cy, cx)
        # Derive the nominal angular sector from the shipped bolt centre. Tiny
        # transform roundoff is retained in the bore, not in shared sector seams.
        middle = math.radians(round(math.degrees(middle)/30.)*30.)
        angles = [middle+math.radians(-30.+10.*k) for k in range(7)]
        perimeter = [(a,outer(a)-.15) for a in angles] + [(a,4.64) for a in reversed(angles)]
        bottom_perimeter = [(a,outer(a)-.14) for a in angles]+[(a,4.64) for a in reversed(angles)]
        top = [point(a,r,flange_top) for a,r in perimeter]
        bottom = [point(a,r,145.06) for a,r in bottom_perimeter]
        hole_angles = [math.atan2(p[1]-cy,p[0]-cx) for p in top]
        def hole(z):
            return [(cx+.64*math.cos(a),cy+.64*math.sin(a),z-PIVOT_Z) for a in hole_angles]
        high, low = hole(146.70), hole(145.06)
        # Each horizontal bolt seat has a short, bounded cheek of its own.
        # These edges end in the flange instead of rippling up the cover neck.
        def pad(z,inset):
            points=[]
            for a in hole_angles:
                ca,sa=math.cos(a-middle),math.sin(a-middle)
                r=min(1.52,1.28/max(abs(ca),abs(sa)))-inset
                points.append((cx+r*math.cos(a),cy+r*math.sin(a),z-PIVOT_Z))
            return points
        foot,edge,seat=pad(flange_top,0.),pad(146.56,.025),pad(146.70,.11)
        bridge(top,foot,False)
        bridge(foot,edge,False)
        bridge(edge,seat,False)
        bridge(seat,high,False)
        bridge(high,low)
        bridge(low,bottom,False)


def bolt(mesh,cx,cy,coarse=False):
    phase = math.atan2(cy,cx)+math.pi/6
    if coarse:
        zloft(mesh,[(1.09,-2.33),(1.09,-1.23),(.97,-1.09)],6,STEEL,
              center=(cx,cy),phase=phase,loop=False,smooth=False)
        return
    # One flanged hex bolt. The 12-point rings share vertices between the round
    # washer face and the six flats, avoiding a separate, buried washer shell.
    rings = []
    for r,z,hexagon in [(.56,-2.69,False),(.56,-2.31,False),
                         (1.13,-2.31,False),(1.17,-2.13,False),(1.10,-2.05,False),
                         (1.09,-2.05,True),(1.09,-1.22,True),(.97,-1.09,True)]:
        points=[]
        for i in range(12):
            radius = r*math.cos(math.pi/6) if hexagon and i%2 else r
            a = phase+i*math.tau/12
            points.append((cx+radius*math.cos(a),cy+radius*math.sin(a),z))
        rings.append(points)
    mesh.loft(rings,STEEL,loop=False,smooth=False)


def low_cover(axes):
    cover = Geometry(COVER+'_LOD1')
    # Keep the six ears and bolt silhouettes. The distant solid flange omits
    # covered holes, machined edge breaks and the concealed underside shanks.
    angles=[i*math.tau/24 for i in range(24)]
    for surf, levels in (
        (CAST,[(3.35,0.,145.06),(6.65,1.06,145.06),(6.65,1.06,146.69),
               (4.74,0.,146.69),(4.74,0.,149.7),(3.85,0.,151.9),(3.35,0.,151.9)]),
        (RUBBER,[(3.40,0.,144.72),(6.45,1.08,144.72),(6.45,1.08,145.08),(3.40,0.,145.08)])):
        rings=[[(*xy(r+d*ear(a),a),z-PIVOT_Z) for a in angles] for r,d,z in levels]
        cover.loft(rings,surf,loop=True)
    for x,y in axes:
        bolt(cover,x,y,coarse=True)
    return cover


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    manifest = json.loads((LAB/'SourceData/import-manifest.json').read_bytes())
    parts = {r['id']:r for r in manifest['parts']}
    center = parts['part_01570']['origin']
    axes = [(parts[f'part_{n:05d}']['origin'][0]-center[0],
             parts[f'part_{n:05d}']['origin'][1]-center[1]) for n in range(1572,1578)]
    assert len(axes)==6 and all(abs(math.hypot(x,y)-6.006)<.02 for x,y in axes)
    assert abs(center[2]-PIVOT_Z)<.001
    assert abs(parts['part_01568']['boundsMax'][2]-144.75)<.001

    cap = Geometry(COVER)
    cast_cover(cap, axes)
    # Dark gasket meets the existing black tank lid at ship Z 144.75. Its edge
    # follows the underside of each lug; the original six posts stay inside.
    angles = [i*math.tau/RIM_SEGMENTS for i in range(RIM_SEGMENTS)]
    rings = []
    for rad, wave, z in [(3.40,0.,144.72),(6.45,1.09,144.72),(6.53,1.09,144.80),
                         (6.53,1.09,145.08),(3.40,0.,145.08)]:
        rings.append([(*xy(rad+wave*ear(a),a), z-PIVOT_Z) for a in angles])
    cap.loft(rings,RUBBER,loop=True)
    for cx,cy in axes:
        bolt(cap,cx,cy)

    ferrule = Geometry(FERRULE)
    # Local to its own original Z=153 pivot, tightening the old spacer around
    # the unchanged tube. The lower lip enters the casting by 0.1 cm.
    zloft(ferrule,[(3.26,-1.26),(3.60,-1.26),(3.83,-1.05),
                   (3.83,-.63),(3.64,-.45),(3.64,1.54),(3.53,1.75),(3.26,1.75)],
          24,RUBBER)
    result={part.name:part.export() for part in (cap,ferrule)}
    low_ferrule=Geometry(FERRULE+'_LOD1')
    zloft(low_ferrule,[(3.26,-1.26),(3.83,-1.26),(3.83,-.64),(3.63,-.42),(3.63,1.75),
                       (3.26,1.75)],12,RUBBER)
    for part in (low_cover(axes),low_ferrule):
        result[part.name.removesuffix('_LOD1')]['low']=part.export()
        obj=bpy.data.objects[part.name]
        obj.hide_set(True)
        obj.hide_render=True
    # Store the editable assembly in place; the exported FBXs retain their own pivots.
    bpy.data.objects[FERRULE].location.z=(parts['part_01571']['origin'][2]-center[2])/100
    bpy.data.objects[low_ferrule.name].location.z=bpy.data.objects[FERRULE].location.z
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'C02-filter-A-bolted-cover.blend'),compress=True)
    (OUT/'geometry.json').write_text(json.dumps(result,indent=2)+'\n','utf8')
    fit=dict(filter='A',reference='Pump739Selection/concepts/C02-filter-A-covers-AB.png, left',
             coverPivotCm=center,ferrulePivotCm=parts['part_01571']['origin'],boltCentersLocalXY=axes,
             castingDiameterMaxCm=15.58,stockDiameterCm=15.60,stockPipeDiameterCm=6.60,
             boltHeadAcrossFlatsCm=round(2*1.09*math.cos(math.pi/6),2),
             capBoreDiameterCm=6.70,gasketBottomCm=144.72,tankSeatCm=144.75,
             boltLandTopCm=146.70,washerUnderfaceCm=146.69,stockPostTopCm=146.45,
             pipeId='part_01569',unchangedPosts=[f'part_{n:05d}' for n in range(1572,1578)])
    (OUT/'fit.json').write_text(json.dumps(fit,indent=2)+'\n','utf8')
    print(result)


if __name__=='__main__':
    main()
