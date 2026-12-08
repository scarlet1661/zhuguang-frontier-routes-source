"""Make a time-preserving review clip from completed, fixed-view Shipping captures."""
import json
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

def read(path):
    return json.loads(path.read_text('utf-8-sig'))

def export(capture, out):
    status=read(capture/'status.json')
    assert status['passed'] and not status['pid']
    assert status['phases']==[35,36] or (status['phases']==[36] and read(Path(status['replayedPhase35']))['passed'])
    report=read(capture/'phase-36.json')
    metrics=report['presentationMetrics']
    assert report['actualPackagedClient'] and metrics['normalFrameDelta'] and metrics['actualPlayerViewport']
    view=status['lockedView']
    frames=[f for f in metrics['images'] if f['docking']]
    assert len(frames)>=12 and all((f['external']==(view=='external')) for f in frames)
    first=next(f for f in frames if f['dockDistanceM']<88)
    assert frames[-1]['dockDistanceM']<2
    groups=[f for f in metrics['images'] if first['time']<=f['time']<=frames[-1]['time']]
    assert len(groups)>8 and all(f['external']==(view=='external') for f in groups)
    stamp=status['task']+'-'+view+'-'+str(status['resolution'][1])
    out.mkdir(exist_ok=True,parents=True)
    film=[]; times=[]
    for f in groups:
        with Image.open(capture/f['file']) as source:
            assert list(source.size)==status['resolution']
            film.append(source.convert('RGB').resize((960,540),Image.Resampling.LANCZOS))
        times.append(f['time'])
    durations=[max(1,round((b-a)*1000)) for a,b in zip(times,times[1:])]
    assert all(b>a for a,b in zip(times,times[1:]))
    film[0].save(out/(stamp+'.webp'),save_all=True,append_images=film[1:],duration=durations+[250],loop=0,quality=85,method=3)
    with Image.open(out/(stamp+'.webp')) as check:
        assert check.n_frames>=len(film)-1
    # Same pixels and timings. Keep the left window and centre but exclude
    # the upper status card, right navigation panel and bottom speed readout.
    outside=[im.crop((0,60,745,340)) for im in film]
    outside[0].save(out/(stamp+'-window.webp'),save_all=True,append_images=outside[1:],
        duration=durations+[250],loop=0,quality=89,method=3)
    picks=[min(frames,key=lambda f:abs(f['dockDistanceM']-d)) for d in [75,35,15,2]]
    sheet=Image.new('RGB',(1120,700),'#131a20')
    font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',19)
    draw=ImageDraw.Draw(sheet)
    for i,f in enumerate(picks):
        x=(i%2)*560;y=(i//2)*350
        with Image.open(capture/f['file']) as im:
            sheet.paste(im.convert('RGB').resize((560,315),Image.Resampling.LANCZOS),(x,y))
        draw.text((x+13,y+320),f"{f['dockDistanceM']:.1f} m     {f['speedMps']:.1f} m/s",font=font,fill='white')
    sheet.save(out/(stamp+'-frames.jpg'),quality=90)
    data=dict(capture=str(capture),view=view,scope='Normal time, fixed player camera. Includes sampled manual-brake and resumed frames between the first and last docking frames.',
              reviewFrames=len(film),clipFiles=[f['file'] for f in groups],clipSeconds=round(times[-1]-times[0],3),snapshot=picks[1]['file'],selected=picks,
              outsideCropAt960x540=[0,60,745,340])
    (out/(stamp+'.json')).write_text(json.dumps(data,ensure_ascii=False,indent=2),'utf8')
    print(stamp,len(groups),'frames',data['clipSeconds'],'seconds')

if __name__=='__main__':
    capture,out=Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve()
    export(capture,out)
    if '--compact-reviewed' in sys.argv[3:]:
        sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'Workflow'))
        from media import finalize_process
        status=read(capture/'status.json')
        stamp=status['task']+'-'+status['lockedView']+'-'+str(status['resolution'][1])
        finalize_process(capture,out/(stamp+'.json'),apply=True)
