"""Audit one take, preserving phase alignment. Encode directly from client PNGs without interpolation."""
from pathlib import Path
import sys, json, subprocess, shutil, math
from collections import Counter
import numpy as np
from PIL import Image
from accept1038 import root,take,read,sha
from route1076 import views

def visible_hem(path,key):
    with Image.open(path/(key+'.png')) as im:
        arr=np.asarray(im.crop((524,838,1350,859)).convert("RGB"),dtype='int16')
    mask=(arr[:,:,0]>39)&(arr[:,:,0]-arr[:,:,2]>16)
    edge=np.where(mask,np.arange(524,1350)[None,:],0).max(axis=1)
    return int(np.median(edge))

def audit(tag,zone):
    path,cam,client,series=take(tag,zone)
    planned=views(tag)
    rows=list(series.values())
    assert [r['view'] for r in rows]==[q['name'] for q in planned]
    assert all(r['capsuleHeightCm']==178 and r['capsuleRadiusCm']==32 and not r['blocker'] for r in rows)
    assert all(b['clock60']-a['clock60']==3 for a,b in zip(rows,rows[1:]))
    events=[]
    for i,(p,r)in enumerate(zip(planned,rows)):
        if p.get('act'):
            assert p['act']==r['responseToE'],(p,r['responseToE'])
            events.append(dict(frame=i,view=r['view'],accepted=r['responseToE'],at=r['capsuleCenter']))
    def span(name):
        return [min(r[name] for r in rows),max(r[name] for r in rows)]
    pulse={k:span(k) for k in ('pathCm','upperDegrees','readingGain','sitTravel','mealPressure','speed','swayV','twistMotion','hemMotion')}
    result=dict(client=client,model=read(root/zone/'changes.json')['modelSHA256'],
                tag=tag,tagPhaseSHA256=sha(path/'phase-108.json'),presentations=len(cam),
                runMode='isolated packaged client, fixture camera and interaction input, simulation clock 60 Hz',
                framesHz=20,capsuleRadius=32,capsuleHeight=178,blocks=0,events=events,ranges=pulse)
    if tag.startswith('turn76'):
        assert all(r['curtainLive'] for r in rows)
        assert sum(bool(p.get('depart')) for p in planned)==1
        onset=next(i for i,p in enumerate(planned) if p.get('depart'))
        assert all(r['speed']==0 and r['hemMotion']==0 for r in rows[:onset])
        assert pulse['speed'][1]>45 and pulse['hemMotion'][1]>.06 and pulse['swayV'][1]>.04
        assert len({(r['eye'],r['fov']) for r in rows[1:]})==1
        hem=[visible_hem(path,r['view']) for r in rows[1:]]
        result['witness']=dict(depart=onset,startX=hem[0],minX=min(hem),maxX=max(hem),finishX=hem[-1],
                              firstMaximumOffsetFrame=1+hem.index(min(hem)))
        assert min(hem)>530 and hem[0]-min(hem)>16 and abs(hem[-1]-hem[0])<12, result['witness']
    else:
        assert len(events)==10 and rows[-1]['atHelm']
        assert abs(rows[-1]['pathCm']-1082.4)<1
        assert pulse['upperDegrees']==[0,86] and rows[-1]['upperDegrees']==0
        assert pulse['readingGain'][0]<.70 and rows[-1]['readingGain']==1
        assert pulse['mealPressure']==[0,1] and rows[-1]['mealPressure']==0
        assert pulse['sitTravel']==[0,1] and rows[-1]['sitTravel']==0
        heat=[r['warming'] for r in rows if r['responseToE']=='mess_warmer']
        assert heat==[True,False] and not rows[-1]['warming']
        assert rows[-1]['diningDisplay']!=rows[0]['diningDisplay']
        assert any(r['mealGuest'] and r['mealPressure']==1 and r['warming'] for r in rows)
        assert not rows[-1]['mealGuest']
        result['settledSeat']=next(r['view']for r in rows if r['mealPressure']==1 and r['mealGuest'])
        result['standing']=next(r['view'] for r in rows if r['view'].startswith('release') and not r['mealGuest'])
    return result,path,[r['view'] for r in rows]

def encode(keys,path,target):
    assert target.is_absolute() and target.is_relative_to(root) and not target.exists()
    target.parent.mkdir(parents=True,exist_ok=True)
    tmp=target.with_name('encoder-'+target.name)
    assert not tmp.exists()
    try:
        with subprocess.Popen([shutil.which('ffmpeg'),'-nostdin','-v','error','-framerate','20','-f','image2pipe','-vcodec','png','-i','pipe:0',
                 '-an','-threads','5','-c:v','libx264','-preset','slow','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart',str(tmp)],
                 stdin=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW) as process:
            for name in keys:
                with (path/(name+'.png')).open('rb') as src:shutil.copyfileobj(src,process.stdin)
            process.stdin.close()
            assert process.wait(timeout=240)==0
        info=json.loads(subprocess.check_output([shutil.which('ffprobe'),'-v','error','-show_streams','-of','json',str(tmp)],
                                                creationflags=subprocess.CREATE_NO_WINDOW))
        video,=info['streams']
        assert video['width']==1920 and video['height']==1080 and video['avg_frame_rate']=='20/1'
        assert int(video['nb_frames'])==len(keys)
        tmp.rename(target)
        return dict(filename=target.name,frames=len(keys),seconds=len(keys)/20,sha256=sha(target))
    finally:
        if tmp.is_file():tmp.unlink()

if __name__=='__main__':
    tag,zone=sys.argv[1:3]
    report,path,order=audit(tag,zone)
    if len(sys.argv)>3:
        assert tag.startswith(('voyage76','turn76'))
        report['mp4']=encode(order[1:] if tag.startswith('turn76')else order,path,Path(sys.argv[3]))
    (path/'route-evidence.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf8')
    print(tag,len(order),report.get('witness'),report.get('mp4',''))
