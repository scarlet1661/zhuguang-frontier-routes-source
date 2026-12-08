"""Locate the industrial service point on the original hall photos before fitting the tray."""
import hashlib
import json
import math
from pathlib import Path
import re

import numpy as np
from PIL import Image, ImageDraw, ImageFont

lab = Path(__file__).resolve().parents[2]
evidence = lab / 'Automation/Evidence'
private = lab / 'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private'
out = evidence / 'BinFold715/industrial-counter'


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def unit(vector):
    return vector / np.linalg.norm(vector)


def xyz(value):
    return np.array([float(v) for v in re.findall(r'[XYZ]=([\d.-]+)', value)])


def hit_box(start, end, box):
    # Intersect the segment used by InteractionTarget with the station's query boxes.
    low, high = 0., 1.
    for a,b,mn,mx in zip(start,end,box['min'],box['max']):
        if a == b:
            if not mn <= a <= mx:
                return False
        else:
            enter, leave = sorted(((mn-a)/(b-a), (mx-a)/(b-a)))
            low, high = max(low,enter), min(high,leave)
    return low <= high


def main():
    model = lab/'Content/Industrial495/Data/assembly.json'
    scene = read(model)
    rows = {p['id'].split('/')[-1]:p for p in scene['pieces']}
    contacts = {p['id'].split('/')[-1]:p for p in scene['contacts']}
    station = (private/'WayfarerStationInterior.cpp').read_text('utf8')
    target = (private/'WayfarerInteraction.cpp').read_text('utf8')
    assert 'Local=FVector(-316,10901,-65);Direction=FVector(0,-1,0)' in station
    assert all(s in target for s in ('DegreesToRadians(15.0)', 'Distance>220', 'Point-Direction*2'))
    point = np.array([-316.,10901.,-65.])
    wall = contacts['018']
    assert rows['018']['asset'] == rows['019']['asset'] and wall['min'][1]-point[1] == 2
    out.mkdir(parents=True,exist_ok=True)
    result = dict(assemblySHA256=sha(model), servicePointCm=point.tolist(), frontFaceCm=wall['min'][1],
                  mesh=rows['018']['asset'], views={})
    for h in (720,1080):
        folder=evidence/f'Review502/client/terminal/shipping/{h}'
        record=read(folder/'phase-126.json')
        assert record['passed'] and record['actualPackagedClient']
        hashes=read(folder/'originals.json')
        for state in ('entry','counter'):
            name=f'industrial-hall-{state}.png'
            sample=next(s for s in record['presentationMetrics']['samples'] if s['file']==name)
            assert sample['fixedObserver'] and hashes[name]==sha(folder/name)
            eye, aim = xyz(sample['eye']), xyz(sample['target'])
            # The photo stores world positions. Both fixed eyes are at local Z=5.
            shift = np.array([0.,0.,eye[2]-5])
            eye, aim = eye-shift, aim-shift
            fwd=unit(aim-eye)
            right=unit(np.cross([0,0,1],fwd))
            up=np.cross(fwd,right)
            im=Image.open(folder/name).convert('RGB')
            w=im.width
            assert im.size==(h*16//9,h)
            focal=w*.5/math.tan(math.radians(38))
            def pixel(position):
                ray=position-eye
                return (float(w*.5+focal*(ray@right)/(ray@fwd)),
                        float(h*.5-focal*(ray@up)/(ray@fwd)))
            d=float(np.linalg.norm(point-eye))
            axis=unit(point-eye)
            aim_angle=math.degrees(math.acos(np.clip(fwd@axis,-1,1)))
            occluders=[b['id'] for b in scene['contacts'] if hit_box(eye,point-axis*2,b)]
            centers={k:pixel(np.array([rows[k]['locationUeCm'][0],point[1],point[2]])) for k in ('018','019')}
            cx,cy=pixel(point)
            item=dict(image=name,sha256=hashes[name],distanceCm=d,aimAngleDeg=aim_angle,
                      servicePixel=[cx,cy],counterCenters=centers,stationBoxOccluders=occluders,
                      withinDistance=d<=220)
            result['views'][f'{state}-{h}']=item
            assert not occluders and ((d<=220) == (state=='counter')) and centers['018'][0]>centers['019'][0]
            if state=='counter':
                # Span on the service plane at handle height for a player aiming laterally.
                half=math.tan(math.radians(15))*d
                item['validWidthAtServiceHeightCm']=2*half
                assert aim_angle<15 and abs(float(axis[0]))<1e-6
            if h!=720:continue
            draw=ImageDraw.Draw(im)
            font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',16)
            if state=='entry':
                for k,caption in [('018','018 交易位'),('019','019 对照柜')]:
                    x,y=centers[k]
                    draw.text((x-42,y+12),caption,font=font,fill='white',stroke_width=2,stroke_fill='#24313a')
            else:
                left=point.copy();left[0]-=half
                right_edge=point.copy();right_edge[0]+=half
                draw.line([pixel(left),pixel(right_edge)],fill='#37dbca',width=2)
                draw.text((cx+10,cy+8),'E 交互点 · 青线为等高瞄准范围',font=font,fill='white',stroke_width=2,stroke_fill='#24313a')
            draw.ellipse((cx-5,cy-5,cx+5,cy+5),outline='#37dbca',width=2)
            im.save(out/f'{state}-registration-720.png')
    (out/'reach.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
    print(json.dumps(result['views']['counter-720'],ensure_ascii=False))


if __name__=='__main__':
    main()
