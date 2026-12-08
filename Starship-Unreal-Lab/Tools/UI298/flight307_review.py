"""Verify matched camera traces, then encode actual viewport frames for offline review."""
import base64
import io
import json
import math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from flight307 import EVIDENCE, release

MODES={'seat':56,'before':57,'chase':58}
ROOT=release.LAB
FONT=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',21)

def onscreen(point):
    return point['front'] and 0<=point['x']<1280 and 0<=point['y']<720

def collect():
    recordings={}
    exe=release.read(EVIDENCE/'normal/plan.json')['normalExecutableSHA']
    for name,phase in MODES.items():
        job=release.read(EVIDENCE/f'normal/window-{name}720.json')
        assert job['passed'] and job['sha256']==exe and not job['nativeWindows'] and not job['personalSaveAccessed'] and not job['osInput']
        directory=Path(job['output'])
        capture=release.read(directory/f'phase-{phase}.json')['presentationMetrics']
        assert capture['noReadouts'] and capture['fps']==12.5
        frames=capture['images']
        for i,f in enumerate(frames):
            assert i==f['frame'] and abs(i*.08-f['t'])<.0001
            assert f['file']==f'window-{i:04d}.png' and not f['penetrating']
        recordings[name]=(directory,frames)
    seat,old,new=[recordings[n][1] for n in MODES]
    assert len(seat)==len(old)==len(new) and new[-1]['dock']=='relay'
    for a,b,c in zip(seat,old,new):
        for prop in ('offset','yaw','speed','auto','align','dock'):
            assert a[prop]==b[prop]==c[prop],(a['frame'],prop)
        assert math.dist(b['eye'],c['eye'])<.01 and b['fov']==52 and 52<=c['fov']<=62.01
    still=[r for r in new[57:105] if r['speed']==0]
    assert len(still)>=12 and new[105]['auto']
    assert all(math.dist(still[0]['offset'],r['offset'])<.001 for r in still)
    pixels=lambda pt:(pt['x'],pt['y'])
    drift=max(math.dist(pixels(still[0]['port']),pixels(r['port'])) for r in still)
    assert all(r['port']['front'] for r in still) and drift<1.,('parked camera drift',drift)
    rates={n:sum(onscreen(r['port']) for r in rec[1][:105])/105 for n,rec in recordings.items()}
    assert old[0]['port']['y']<0 and onscreen(new[0]['port']) and rates['chase']>rates['before']+.25
    # Measured translation with a fixed seat orientation, not a zoom or yaw comparison.
    first,last=seat[3],seat[9]
    assert math.dist(first['look'],last['look'])<1e-5 and first['fov']==last['fov']
    mark=lambda r,key:next(m for m in r['markers'] if m['id']==key)
    key='relay/approach/2/right'
    assert onscreen(mark(first,key)) and onscreen(mark(last,key))
    near=math.dist(pixels(mark(last,key)),pixels(mark(first,key)))
    far=math.dist(pixels(last['port']),pixels(first['port']))
    assert near>far+1
    def star(frame):
        with Image.open(recordings['seat'][0]/frame['file']) as shot:
            patch=np.asarray(shot.crop((645,7,675,28)).convert('L'),dtype=float)
        assert patch.max()>=90
        weights=np.maximum(patch-20,0); yy,xx=np.indices(patch.shape)
        return (float((xx*weights).sum()/weights.sum()),float((yy*weights).sum()/weights.sum()))
    jitter=math.dist(star(first),star(last))
    assert jitter<1.,('fixed-attitude star shift',jitter)
    summary=dict(exeSHA256=exe,framesPerView=len(new),fps=12.5,flightSeconds=new[-1]['t'],
        stationarySeconds=still[-1]['t']-still[0]['t'],stationaryPortDriftPx=drift,
        firstAnchorY={n:rec[1][0]['port']['y'] for n,rec in recordings.items()},portAnchorInFrameBeforeTakeover=rates,
        fixedAttitude=dict(seconds=last['t']-first['t'],gate=key,gateShiftPx=near,berthShiftPx=far,starPixelShift=jitter),
        identicalFlight=True,identicalChaseEye=True,files={n:directory.relative_to(ROOT).as_posix() for n,(directory,_) in recordings.items()})
    return recordings,summary

def write_player(captures,folder,diagnostic=False):
    photos={}
    for name,(directory,rows) in captures.items():
        photos[name]=[]
        for row in rows:
            with Image.open(directory/row['file']) as src:
                assert src.size==(1280,720)
                buf=io.BytesIO()
                src.convert('RGB').resize((768,432),Image.Resampling.LANCZOS).save(buf,'JPEG',quality=85)
                photos[name].append(base64.b64encode(buf.getvalue()).decode())
    template=(Path(__file__).with_name('flight307_player.html')).read_text('utf8')
    if diagnostic:
        template=template.replace('远望站进近 · 客户端实拍','首轮诊断 · 提前接管与过高构图').replace('保持停稳','接管前（仍在移动）')
    (folder/'flight-comparison.html').write_text(template.replace('/*FRAMES*/null',json.dumps(photos,separators=(',',':'))),'utf8')

def render():
    captures,summary=collect()
    write_player(captures,EVIDENCE)
    def frame(name,index):
        directory,rows=captures[name]
        with Image.open(directory/rows[index]['file']) as im:return im.convert('RGB')
    sheet=Image.new('RGB',(1536,932),(14,22,26))
    draw=ImageDraw.Draw(sheet)
    for i,(mode,n,title) in enumerate([('before',5,'改前 · 追尾'),('chase',5,'改后 · 同一帧'),
                                       ('seat',21,'驾驶座 · 偏航'),('chase',100,'追尾 · 港外停稳')]):
        x=i%2*768;y=i//2*466
        draw.text((x+12,y+2),title,font=FONT,fill='#e6efeb')
        sheet.paste(frame(mode,n).resize((768,432),Image.Resampling.LANCZOS),(x,y+34))
    sheet.save(EVIDENCE/'window-review.jpg',quality=94)
    # A lightweight inline preview. The scrubber carries all three complete recordings.
    excerpt=[]
    for i in range(66):
        shot=Image.new('RGB',(1024,310),(14,22,26))
        title=ImageDraw.Draw(shot)
        title.text((7,0),'改前',font=FONT,fill='#e6efeb')
        title.text((519,0),'同帧追尾 · 改后',font=FONT,fill='#e6efeb')
        for k,mode in enumerate(('before','chase')):
            shot.paste(frame(mode,i).resize((512,288),Image.Resampling.LANCZOS),(512*k,22))
        excerpt.append(shot)
    target=EVIDENCE/'chase-before-after.webp'
    excerpt[0].save(target,save_all=True,append_images=excerpt[1:],duration=80,loop=0,quality=84,method=2)
    with Image.open(target) as clip:assert clip.n_frames==len(excerpt)
    summary['excerptSha256']=release.sha(target)
    summary['playerSha256']=release.sha(EVIDENCE/'flight-comparison.html')
    release.write(EVIDENCE/'window-review.json',summary)
    print(json.dumps(summary,ensure_ascii=False),flush=True)

if __name__=='__main__':render()
