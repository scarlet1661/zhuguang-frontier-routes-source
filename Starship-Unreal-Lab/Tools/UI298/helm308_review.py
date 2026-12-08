"""Compare real first-view switches against the unchanged, fixed MAIN307 approach."""
import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import release

OUT=release.E/'Helm308'

def load_run(revision,case,size):
    out=OUT/revision/'normal'
    job=release.read(out/f'{case}{size}.json')
    assert job['passed'] and not job['osInput'] and not job['nativeWindows'] and not job['personalSaveAccessed']
    assert job['sha256']==release.read(out/'plan.json')['normalExecutableSHA']
    folder=Path(job['output'])
    capture=release.read(folder/('phase-59.json' if case=='switch' else 'phase-60.json'))['presentationMetrics']
    frames=capture['images']
    assert not capture['noReadouts'] and len(frames)==311
    for r in frames:
        if 'file' in r:
            path=folder/r['file']
            with Image.open(path) as im:assert im.size==(size*16//9,size)
            r['sha256']=release.sha(path)
    return folder,frames

def behind_motion(previous,row):
    # Convert the actual displacement to the engine's ship-relative camera basis.
    dx,dy,dz=[a-b for a,b in zip(row['offset'],previous['offset'])]
    c,s=math.cos(row['yaw']),math.sin(row['yaw'])
    travel=(-dz*c-dx*s,-dz*s+dx*c,dy)
    return -sum(a*b for a,b in zip(travel,row['orbit']))/math.hypot(*travel)

def onscreen(row,size):
    p=row['port']
    return p['front'] and 0<=p['x']<size*16/9 and 0<=p['y']<size

def main():
    legacy=release.read(release.E/'Flight307/r2/normal/window-chase720.json')
    reference=release.read(Path(legacy['output'])/'phase-58.json')['presentationMetrics']['images']
    runs={};results={}
    for case,first in [('switch',6),('reverse',260)]:
        for revision,size in [('before',720),('final',720),('final',1080)]:
            key=(case,revision,size)
            folder,frames=load_run(revision,case,size)
            runs[key]=(folder,frames)
            assert all(v['view']=='seat' for v in frames[:first]) and frames[first]['view']=='chase'
            for r,original in zip(frames,reference):
                assert all(r[k]==original[k] for k in ('t','offset','yaw','speed','auto','align','dock')),(key,r['frame'])
                assert not r['penetrating']
            dot=behind_motion(frames[first-1],frames[first])
            results[f'{case}-{revision}-{size}']=dict(first=first,behindTravelDot=dot,
                berthOnscreen=onscreen(frames[first],size),berthProjection=frames[first]['port'],fov=frames[first]['fov'])
            if revision=='final':
                assert dot>.85 and onscreen(frames[first],size),(key,dot,frames[first]['port'])
                assert frames[100]['speed']==0 and frames[100]['hud']['trend']=='静止'
                if case=='switch':assert onscreen(frames[100],size)
                assert frames[267]['manualOrbit'] and frames[275]['manualOrbit'] and not frames[278]['manualOrbit']
                assert frames[270]['view']=='seat' and frames[275]['view']=='chase'
                assert math.dist(frames[267]['orbit'],frames[275]['orbit'])<1e-8
            elif case=='switch':assert dot<0 and not onscreen(frames[first],size)
    source=runs['switch','final',720][1]
    for _,frames in runs.values():
        assert all(r['hud']==base['hud'] for r,base in zip(frames,source))
    projection=[dict(frame=row['frame'],seconds=row['t'],speedMps=row['speed'],
        rangeM=math.hypot(*row['offset']),docked=row['dock'],**row['hud']) for row in source]
    release.write(OUT/'helm-fields.json',dict(route='MAIN307 r2',fps=12.5,source='WFUI225::Read / WFFlightGuidance::Readout',frames=projection))
    review=Image.new('RGB',(1536,932),(14,22,26));draw=ImageDraw.Draw(review);font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',21)
    for i,(case,rev,size,n,title) in enumerate([('switch','before',720,6,'改前 · 正向进港首次按 V'),
        ('switch','final',720,6,'改后 · 同一时刻'),('reverse','final',1080,259,'倒车入泊 · 切换前'),
        ('reverse','final',1080,260,'倒车入泊 · 切换首帧')]):
        folder,frames=runs[case,rev,size];x=i%2*768;y=i//2*466
        draw.text((x+12,y+2),title,font=font,fill='#e6efeb')
        with Image.open(folder/frames[n]['file']) as im:review.paste(im.convert('RGB').resize((768,432),Image.Resampling.LANCZOS),(x,y+34))
    review.save(OUT/'first-view.jpg',quality=94)
    evidence={f'{case}-{rev}-{size}':dict(directory=folder.relative_to(release.LAB).as_posix(),photos=[
        dict(frame=r['frame'],view=r['view'],file=r['file'],sha256=r['sha256']) for r in frames if 'file' in r])
        for (case,rev,size),(folder,frames) in runs.items()}
    release.write(OUT/'review.json',dict(identicalNavigation=True,manualOrbitPreserved=True,firstSwitch=results,captures=evidence))
    print(results)

if __name__=='__main__':main()
