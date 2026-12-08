"""Geometric admission on the quarry blockout, using the native hull bounds and orbit rules."""
import hashlib
import json
import math

import numpy as np
from PIL import Image, ImageDraw

from greybox import LAB, OUT, load, overlaps, in_solid
from north_drift import EV, ue_basis, xyz
from views import text


def rows_dot(a, b):
    return np.einsum('ij,ij->i', a, b)


def sphere_contact(tris, origin, direction, radius):
    """First contact from a clear origin: triangle prism faces, edge tubes, vertex spheres."""
    a, b, c = tris.transpose(1, 0, 2)
    normal = np.cross(b-a, c-a)
    normal /= np.linalg.norm(normal, axis=1)[:, None]
    speed = normal @ direction
    first = math.inf
    for side in (-radius, radius):
        with np.errstate(divide='ignore', invalid='ignore'):
            times = (side-rows_dot(origin-a, normal))/speed
        use = np.isfinite(times) & (times >= 0)
        if not use.any():
            continue
        point = origin+times[use, None]*direction-side*normal[use]
        inside = np.ones(len(point), dtype=bool)
        for start, end in ((a, b), (b, c), (c, a)):
            inside &= rows_dot(np.cross(end[use]-start[use], point-start[use]), normal[use]) >= -1e-7
        first = min(first, times[use][inside].min(initial=np.inf))

    for start, end in ((a, b), (b, c), (c, a)):
        axis = end-start
        length = np.linalg.norm(axis, axis=1)
        axis = axis/length[:, None]
        offset = origin-start
        axial = rows_dot(offset, axis)
        rate = axis @ direction
        perp = offset-axial[:, None]*axis
        velocity = direction-rate[:, None]*axis
        aa, bb = rows_dot(velocity, velocity), rows_dot(velocity, perp)
        disc = bb*bb-aa*(rows_dot(perp, perp)-radius*radius)
        with np.errstate(divide='ignore', invalid='ignore'):
            t = (-bb-np.sqrt(np.maximum(0, disc)))/aa
            along = axial+t*rate
        valid = (disc >= 0) & (aa > 1e-12) & (t >= 0) & (along >= 0) & (along <= length)
        first = min(first, t[valid].min(initial=np.inf))
        projected = offset @ direction
        disc = projected**2-rows_dot(offset, offset)+radius**2
        t = -projected-np.sqrt(np.maximum(0, disc))
        first = min(first, t[(disc >= 0) & (t >= 0)].min(initial=np.inf))
    return float(first)


def swept_body(tris, bounds, span, tilt):
    # Covers arbitrary yaw, and any tilt of the up axis up to the given angle.
    r = np.abs(bounds).max(axis=0)
    xy = np.linalg.norm(r[:2])
    full = np.linalg.norm(r)
    dz = xy*math.sin(math.radians(tilt))
    lo = np.array([span[0]-full, -full, min(0, bounds[0,2])-dz])
    hi = np.array([span[1]+full, full, max(0, bounds[1,2])+dz])
    return not overlaps(tris, [lo, hi]) and not in_solid(tris, (hi+lo)/2)


def section_image(tris, rows, hulls):
    im = Image.new('RGB', (1360, 665), '#17242c')
    d = ImageDraw.Draw(im)
    text(d, (28, 19), '砾环矿站  /  从洞口到泊位', 32, bold=True)
    text(d, (29, 69), '沿航线纵剖 · 站点本地米制 · 红隼与雪鸮按历史实测包络等比例绘制', 19, '#c3cfc6')
    def pos(x,z):
        return (910-1.53*x, 405-1.53*z)
    # Slice actual query triangles at Y=0; profile spans are filled by the even–odd rule.
    lines = []
    for tri in tris:
        pts = []
        for a,b in zip(tri, np.roll(tri, -1, axis=0)):
            if (a[1] > 0) != (b[1] > 0):
                pts.append(a+(b-a)*a[1]/(a[1]-b[1]))
        if len(pts)==2:
            lines.append(np.array(pts)[:, [0,2]])
    for px in range(24,1335):
        x=(910-px)/1.53
        zcuts=sorted(a[1]+(b[1]-a[1])*(x-a[0])/(b[0]-a[0]) for a,b in lines if (a[0]>x)!=(b[0]>x))
        for bottom,top in zip(zcuts[::2],zcuts[1::2]):
            y1,y2=pos(x,top)[1],pos(x,bottom)[1]
            if y1<475 and y2>120:
                d.line((px,max(119,y1),px,min(475,y2)), fill='#72675b')
    for a,b in lines:
        y1,y2=pos(*a)[1],pos(*b)[1]
        if 120<min(y1,y2) and max(y1,y2)<475:
            d.line([pos(*a),pos(*b)],fill='#b7a991')
    d.line([pos(535,0),pos(0,0)], fill='#8adaca',width=2)
    d.line([pos(-70,-1.65),pos(70,-1.65)],fill='#d6decf',width=4)
    for (key, box),x in zip(hulls.items(),(300,0)):
        lo,hi=box
        coords=[pos(x+hi[0],hi[2]),pos(x+lo[0],lo[2])]
        d.rectangle(coords,fill='#edba70',outline='#fff0cc',width=1)
        text(d,(pos(x,0)[0]-48,418),f'{key}  {x:g} m',16,'#f8e3b3')
    text(d,(48,338),'从北辰进港 →',18,'#b5f2e2')
    text(d,(922,245),'泊位上方的天然岩顶',17,'#f2e6d4')
    text(d,(30,500),'外视镜头活动余量',22,bold=True)
    text(d,(30,545),'镜头围绕船体测算，每站抽样 36 个向上或水平的方位。',17,'#becacb')
    for i,row in enumerate(rows):
        x=30+i*325
        text(d,(x,592),f"距泊位 {row['siteXM']:g} m  /  最短 {row['minArmM']:.1f} m",17,'#9ee9d6')
    im.save(OUT/'flight-section.png')


def main():
    rock=OUT/'north-query-study-cm.json'
    geometry=load(rock)['replacement']
    tris=np.asarray(geometry['vertices'])[np.asarray(geometry['triangles'])]/100
    proofs=[EV/'Camera263-20261031/runtime-20261031-143504-c864e81e/surface-port-verification.json',
            EV/'Vessel457/native/20261111-144900-987110/native.json',
            EV/'Foundation574/runtime-pad.json',EV/'Environment571/route-and-frame.json',
            EV/'Surface577/cut-tile/native-probe/720/phase-108.json',
            LAB/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerCharacter.cpp',rock]
    k=load(proofs[0])['geometry']
    port=next(p for p in load(proofs[1])['ports'] if p['id']=='belt_mine')
    pad=load(proofs[2])['boundsCm']
    case=next(c for c in port['cases'] if c['floorCm']==pad[1][2])
    assert case['travelPassed']
    hulls={'红隼':np.array([k['hullMinCm'],k['hullMaxCm']])/100,
           '雪鸮':np.array([case['navigationMin'],case['navigationMax']])/100}
    chord=np.array(load(proofs[3])['incomingChordUeCm'])/100
    assert chord[1].tolist()==[300,0,0]
    spans=[(0.,300.),(300.,float(chord[0,0]))]
    body={}
    for key,box in hulls.items():
        rows=[]
        for span in spans:
            lo,hi=0.,90.
            assert swept_body(tris,box,span,0)
            for _ in range(15):
                mid=(lo+hi)*.5
                if swept_body(tris,box,span,mid):lo=mid
                else:hi=mid
            rows.append(dict(axisXM=list(span),conservativeClearTiltDeg=math.floor(lo*10)/10))
        body[key]=dict(referenceBoundsM=box.tolist(),spans=rows)
    # Positive controls for radius expansion: plane interior, edge and vertex.
    control=np.array([[[10.,0,0],[10.,4,0],[10.,0,4]]])
    for origin,want in (([0,1,1],9.),([0,1,-.6],9.2),([0,-.3,-.4],10-math.sqrt(.75))):
        assert abs(sphere_contact(control,np.array(origin),np.array([1.,0,0]),1)-want)<1e-7
    cams=[]
    for s in load(proofs[4])['presentationMetrics']['samples']:
        if not s['file'].endswith('before.png'):continue
        root,rot,_=s['siteRoot'].split('|')
        pivot=(np.array([0.,0.,100.])-xyz(root))@ue_basis(xyz(rot)).T/100
        eye=xyz(s['siteCameraCm'])/100
        ray=eye-pivot
        arm=np.linalg.norm(ray)
        hit=sphere_contact(tris,pivot,ray/arm,.22)
        cams.append(dict(frame=s['file'],recordedArmM=round(arm,3),
                         nearestRockContactM=round(hit,3) if math.isfinite(hit) else None,
                         originalFramingClear=bool(hit-.23>=arm)))
    orbits=[]
    for x in (400,300,197,0):
        pivot=np.array([x,0.,1.])
        assert not in_solid(tris,pivot)
        points=[]
        for el in (0,20,65):
            for yaw in range(0,360,30):
                az,up=np.deg2rad([yaw,el])
                unit=np.array([math.cos(up)*math.cos(az),math.cos(up)*math.sin(az),math.sin(up)])
                hit=sphere_contact(tris,pivot,unit,.22)
                safe=round(max(0,min(160,hit-.23)),3)
                points.append(dict(yawDeg=yaw,elevationDeg=el,safeArmM=safe))
        orbits.append(dict(siteXM=x,directions=points,minArmM=min(v['safeArmM'] for v in points),
                           default43mClear=sum(v['safeArmM']>=43 for v in points),
                           max160mClear=sum(v['safeArmM']>=160 for v in points)))
    result=dict(sourceSHA256={str(p.relative_to(LAB)):hashlib.sha256(p.read_bytes()).hexdigest() for p in proofs},
                historicalBounds=True,rockBodySweeps=body,nativeCameraPoses=cams,orbitStudy=orbits,
                sweptBodyScope='Continuous box enclosure along the nominal centreline. All yaw, tilt within bound, no lateral deviations. Separate 0..300 m local and 300 m..50 km source chord. Limits are conservative, not measured collision angles.',
                cameraScope='Geometric first contact of a 22 cm physical camera sphere with the proposed combined rock collider; 23 cm pull-in and 160 m zoom cap per runtime. Other props, existing pad, time smoothing and dynamic ship path excluded. Camera clearance at sampled orientations only.',
                limits='Engineering study. C03 uses verified travelling bounds in an older per-port case; its unrelated global receipt failed contact placement. Formal mesh, actual end-to-end flight, real renders and lights pending.')
    (OUT/'flight-space.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n','utf8')
    section_image(tris,orbits,hulls)
    print(body,cams,[(r['siteXM'],r['minArmM'],r['default43mClear'],r['max160mClear']) for r in orbits])


if __name__=='__main__':main()
