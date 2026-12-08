"""Bind pilot samples to fixed, ordinary-client captures and compare both real camera views."""
import hashlib
import json
import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

LAB=Path(__file__).resolve().parents[2]
OUT=LAB/'Automation/Evidence/Helm303/r2'
def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))
def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()

def main(out=OUT,version=303):
    build=read(out/'normal/plan.json')
    assert build['hostRestored'] and build['version']==version
    captures={}
    for case,phase in [('yaw',51),('overspeed',52)]:
        for height in (720,1080):
            key=f'{case}{height}'
            r=read(out/f'normal/{key}.json')
            assert r['passed'] and not r['personalSaveAccessed'] and not r['osInput'] and r['nativeWindows']==0
            assert r['sha256']==build['normalExecutableSHA']
            folder=Path(r['output'])
            game=read(folder/f'phase-{phase}.json')
            assert game['passed'] and game['actualPackagedClient']
            images=game['presentationMetrics']['images']
            assert len(images)==(10 if phase==51 else 12)
            for seat,chase in zip(images[::2],images[1::2]):
                assert seat['view']=='seat' and chase['view']=='chase'
                for field in ('event','speedMps','rightDeg','upDeg','distanceM','localSeconds','travelCaption','adviceId','berthOffsetM'):
                    assert seat[field]==chase[field]
                if not seat['dock']:
                    assert not seat['externalPlateVisible'] and chase['externalPlateVisible']
                if seat['event'] in ('off_axis','corrected','brake_advised','slowing'):
                    assert chase['cameraDirectionX']<0,('camera has not followed ship movement',key,chase)
                for row in (seat,chase):
                    path=folder/row['file']
                    with Image.open(path) as image:
                        assert image.size==(height*16//9,height)
                        image.verify()
                    row['sha256']=digest(path)
            frames={row['event']:row for row in images[::2]}
            if version==304:
                prior=read(OUT/'paired-frames.json')['captures'][key]['images']
                assert len(images)==len(prior)
                for row,old in zip(images,prior):
                    assert (row['view'],row['event'],row['mode'],row['travelCaption'])==(old['view'],old['event'],old['mode'],old['travelCaption'])
                    for field in ('speedMps','distanceM','rightDeg','localSeconds','brakeM'):
                        assert abs(row[field]-old[field])<.01,(key,field,row,old)
                    manual=row['mode'] in ('manual','braking')
                    assert row['crossTrackColumnVisible']==(manual and row['view']=='chase')
                    assert row['brakeKeyHintVisible']==(row['view']=='chase' and row['event']=='brake_advised')
                if case=='yaw':
                    off=frames['off_axis'];x,_,z=off['berthOffsetM']
                    angle=math.degrees(math.atan2(-x,z-math.copysign(90,z))-math.atan2(-x,z))
                    expected=(off['rightDeg']+angle+180)%360-180
                    assert off['offsetText'].startswith('左 ') and off['offCentre'] and off['alignValid']
                    assert abs(off['alignRightDeg']-expected)<.01 and not frames['corrected']['alignValid']
            if case=='yaw':
                assert abs(frames['off_axis']['berthOffsetM'][0])>8 and abs(frames['off_axis']['rightDeg'])>18
                assert abs(frames['corrected']['berthOffsetM'][0])<1.5 and abs(frames['corrected']['rightDeg'])<3
            else:
                warning,edge,slow=(frames[name] for name in ('brake_advised','brake_edge','slowing'))
                assert warning['adviceId']=='brake' and warning['brakeM']>=warning['guideDistanceM']
                assert warning['speedMps']==edge['speedMps'] and warning['distanceM']==edge['distanceM']
                assert 0<slow['speedMps']<edge['speedMps'] and abs(slow['localSeconds']-edge['localSeconds']-.6)<.001
                assert frames['resumed']['auto'] and frames['resumed']['speedMps']==slow['speedMps']
            assert frames['docked']['dock']=='relay' and frames['docked']['distanceM']==0
            captures[key]=dict(output=folder.relative_to(LAB).as_posix(),images=images)
        for a,b in zip(captures[f'{case}720']['images'],captures[f'{case}1080']['images']):
            assert a['event']==b['event'] and a['view']==b['view']
            for field in ('speedMps','rightDeg','distanceM'):
                assert abs(a[field]-b[field])<.1,(case,field,a[field],b[field])
    (out/'paired-frames.json').write_text(json.dumps(dict(exe=build['normalExecutableSHA'],captures=captures),ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    frames=[('yaw1080','off_axis','seat','偏航时'),('yaw1080','corrected','seat','转回后'),
            ('overspeed1080','brake_advised','chase','出现制动建议'),('overspeed1080','slowing','chase','按 X 之后 0.6 秒')]
    sheet=Image.new('RGB',(1536,932),(14,22,26))
    draw=ImageDraw.Draw(sheet)
    font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',22)
    for i,(key,event,view,label) in enumerate(frames):
        cap=captures[key];row,=[r for r in cap['images'] if r['event']==event and r['view']==view]
        x,y=i%2*768,i//2*466
        draw.text((x+12,y+2),label,font=font,fill=(224,237,235))
        with Image.open(LAB/cap['output']/row['file']) as im:
            sheet.paste(im.convert('RGB').resize((768,432),Image.Resampling.LANCZOS),(x,y+34))
    sheet.save(out/'approach-review.jpg',quality=93)
    print('44 paired-camera captures verified')

if __name__=='__main__':
    main()
