"""Reproduce an isolated 30 Hz capture from the game's recorded 60 Hz telemetry. No interpolated images."""
from accept1051 import run,delta,read,root,sha
import sys,json,subprocess
from PIL import Image
import numpy as np
from pathlib import Path

def clip(p,keys,name):
    video=root/'review/H25-H26'/name
    tmp=video.with_suffix('.tmp.mp4')
    try:
        with subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','image2pipe','-vcodec','png','-framerate','30','-i','-',
                '-an','-threads','5','-c:v','libx264','-crf','15','-pix_fmt','yuv420p','-movflags','+faststart',str(tmp)],
                stdin=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW) as enc:
            for k in keys:enc.stdin.write((p/(k+'.png')).read_bytes())
            enc.stdin.close()
            if enc.wait():raise RuntimeError('encoding error')
        info=json.loads(subprocess.check_output(['ffprobe','-loglevel','error','-count_frames','-show_streams','-of','json',str(tmp)],
                                               creationflags=subprocess.CREATE_NO_WINDOW))
        v,=info['streams']
        assert int(v['nb_read_frames'])==len(keys) and v['width']==1920 and v['height']==1080 and v['avg_frame_rate']=='30/1'
        tmp.replace(video)
    finally:tmp.unlink(missing_ok=True)
    return dict(name=name,sha256=sha(video),frames=len(keys),fps=30)

def verify(z):
    p,keys,exe,f=run('sway53',z)
    frames=[f'pleats-{i:03d}' for i in range(0,242,2)]
    assert list(f)==frames+['pleats-420'] and len({str(k[1:]) for k in keys})==1
    sw=read(root/z/'swing53.json')
    assert sw['model']==read(root/z/'changes.json')['modelSHA256'] and len(sw['poses'])==147 and not sw['hits']
    live={q['axis']:q for q in sw['poses'] if q['tilt']=='live'}
    assert list(live)==list(f)
    for k,q in live.items():
        assert q['rate']==[f[k]['rateX'],f[k]['rateY']]
    assert min(q['vertexToDuvetCm'] for q in sw['poses'])>0
    def image(k):
        with Image.open(p/(k+'.png')) as i:return np.asarray(i.convert('RGB'),np.int16)
    zero=image(frames[0])
    count=[]
    step=[]
    prev=zero
    for k in frames:
        im=image(k)
        count.append(int((abs(im-zero).max(axis=2)>25).sum()))
        step.append(int((abs(im-prev).max(axis=2)>25).sum()))
        prev=im
    assert max(count)>20000 and count[-1]<max(count)*.05
    assert live['pleats-420']['travelCm']==0 and delta(p/'pleats-000.png',p/'pleats-420.png')<100
    info=dict(exe=exe,cam=sha(p/'player-camera.json'),bounds=sha(root/z/'swing53.json'),phase=sha(p/'phase-108.json'),
              fixture='Simulated speed / heading at 60Hz. Frame 420 only used to validate rest.',
              peakPixels=max(count),lastPixels=count[-1],maxFrameDelta=max(step),peakCm=max(x['travelCm'] for x in live.values()),
              clearanceCm=min(x['vertexToDuvetCm'] for x in live.values()),spreadCm=max(max(x['hemSpreadCm']) for x in live.values()),
              clip=clip(p,frames,'sway53.mp4'))
    (root/z/'sway53-trial.json').write_text(json.dumps(info,indent=1),encoding='utf8')
    print(info)
if __name__=='__main__':verify(sys.argv[1])
