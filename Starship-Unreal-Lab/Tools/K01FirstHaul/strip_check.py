"""First-haul HUD check from the displayed pixels at the R34 seated eye, never from the progress formula."""
import sys
import numpy as np
from PIL import Image
from isolate import OUT,load,store,digest
from edition import clean_name

KEYS=['launch'+str(t) for t in (*range(44,55),56,58,61)]+['berth3','berth7']

def strip_layout(manifest):
    # The compass assembly moved the guide into the tray above the E2
    # readout. Identify it by the actual mounted plate, never by a match
    # search in the footage. Both read paths use the same origin margin.
    if manifest['mounts'].get('WayfarerCandidate/Content/Paks/pakchunk993-Windows.ucas') in (
            'c3b0cbf2d5232d3f71de6cadcefdf7be2ceb4e3a9fb9ddab4eb775bae2b459b9',
            'aee4a89cd7d0281d4b8e558bdcd9bf3d1a32d24b73011a200b7b1b9ad94db20c'):
        return 504,732,646,12
    return 300,1000,940,16

def read_strip(name):
    folder=OUT/'tests'/clean_name(name)
    begin=load(folder/'start.json')
    assert all(k in begin['args'] for k in ['-ResX=1920','-ResY=1080','-RenderOffScreen'])
    assert load(folder/'end.json')['exit']==0
    shots={v['photo']:v for v in load(folder/'events.json') if v.get('photo') in KEYS}
    if set(shots)!=set(KEYS):raise ValueError((name,'missing',set(KEYS)-set(shots)))
    x0,y0,width,height=strip_layout(begin)
    answer={}
    for key in KEYS:
        shot=folder/(key+'.png')
        assert digest(shot)==shots[key]['hash']
        with Image.open(shot) as image:
            assert image.size==(1920,1080)
            # The lit band is cyan. Count it on its own row, excluding the
            # bearing ticks and the text. Sampling a band tolerates subpixel jitter.
            v=np.asarray(image.convert('RGB').crop((x0,y0+2,x0+width,y0+height-1)),dtype=np.int16)
            mask=(v[:,:,2]-v[:,:,0]>42)&(v[:,:,1]>108)
            row=int(mask.sum(axis=1).argmax())
            indices=np.flatnonzero(mask[row])
            if not len(indices) or not 20<=indices[0]<42:raise ValueError((key,'strip not visible'))
            answer[key]=dict(width=int(len(indices)),start=int(indices[0])+x0,
                             y=row+y0+2,sha256=shots[key]['hash'])
    return answer

def film(tag):
    import subprocess
    r=OUT/'tests'/clean_name(tag)
    clip=r/'continuous.mp4'
    capture=load(r/'capture.json')
    assert digest(clip)==capture['sha256'] and capture['rate']==30
    samples=load(r/'samples.json')
    first=next(a['time'] for a in samples if a['move'] and not a['dock'])
    gate=next(a['time'] for a in samples if a['time']>first and a['qPhase']=='inactive' and a['time']>first+47 and a['move'])
    at=gate-capture['clockStart']-3.
    x0,y0,width,height=strip_layout(load(r/'start.json'))
    raw=subprocess.check_output(['ffmpeg','-v','error','-nostdin','-ss',f'{at:.6f}','-i',str(clip),
        '-vf',f'crop={width}:{height}:{x0}:{y0}','-frames:v','180','-pix_fmt','rgb24','-f','rawvideo','pipe:1'],
        creationflags=subprocess.CREATE_NO_WINDOW,timeout=60)
    data=np.frombuffer(raw,np.uint8).reshape(180,height,width,3).astype('int16')
    active=((data[:,:,:,2]-data[:,:,:,0]>32)&(data[:,:,:,1]>101))
    # Two lit rows suppress compression noise. Bridge graduation cutouts
    # within the bar, but don't attach a one-column tick to its leading edge.
    runs=active.sum(axis=1)>=2
    readings=[];sparse=[];coverage=[]
    for row in runs:
        points=np.flatnonzero(row)
        if not len(points):raise ValueError('unlit strip frame')
        gaps=np.flatnonzero(np.diff(points)>4)
        # The guide starts 30 pixels inside the crop. Exclude separate graduation marks.
        parts=np.split(points,gaps+1)
        chain=max(parts,key=len)
        if not 20<=chain[0]<43:raise ValueError(('strip origin',chain[0]))
        edge=np.flatnonzero(np.diff(chain)==1)
        if not len(edge):raise ValueError('no contiguous lit band')
        sparse.append(int(chain[-1]-chain[0]+1))
        coverage.append(len(chain))
        readings.append(int(chain[edge[-1]+1]-chain[0]+1))
    return dict(clip=capture['sha256'],startSeconds=round(at,4),frames=len(readings),
                dropWithIsolatedTicks=int(max(0,-min(np.diff(sparse)))),
                coverageDrop=int(max(0,-min(np.diff(coverage)))),
                low=min(readings),high=max(readings),largestDrop=int(max(0,-min(np.diff(readings)))),values=readings)

def compare(before,after):
    reports=[read_strip(n) for n in (before,after)]
    amounts=[[r[f]['width'] for f in KEYS] for r in reports]
    # At the original cut near 300 m the gauge visibly reset to a quarter.
    print(KEYS)
    for tag,series in zip((before,after),amounts):
        print(tag,series,'largest backwards step',-min(0,min(np.diff(series))))
    assert amounts[0][10]-amounts[0][11]>350
    assert min(np.diff(amounts[1]))>=-6 and amounts[1][-1]>amounts[1][0]+150
    continuous=[film(n) for n in (before,after)]
    for name,m in zip([before,after],continuous):
        print(name,m['startSeconds'],m['frames'],m['low'],m['high'],'largest single-frame drop',m['largestDrop'])
    assert continuous[0]['largestDrop']>350 and continuous[1]['largestDrop']<=6
    assert continuous[0]['coverageDrop']>350 and continuous[1]['coverageDrop']<=6
    store(OUT/'tests'/after/'strip-check.json',dict(before=before,after=after,frames=reports,continuous=continuous))
if __name__=='__main__':
    if not __debug__:raise RuntimeError('require verification')
    compare(*sys.argv[1:])
