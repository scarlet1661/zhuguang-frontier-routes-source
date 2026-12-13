"""Measure only pixels visibly changing from plot to same-eye game in a captured opening."""
from edition import *
import numpy as np
from statistics import median

def evaluate(tag):
    r=OUT/'tests'/clean_name(tag)
    cap=load(r/'capture.json')
    state=load(r/'order.json')
    take=r/'continuous.mp4'
    assert cap['sha256']==digest(take)
    duration=state['title']['time']-cap['clockStart']
    assert 0<duration<90 and cap['rate']==30
    command=['ffmpeg','-nostdin','-v','error','-threads','1','-i',str(take),
             '-t',f'{duration:.3f}','-vf','scale=160:90,format=gray','-f','rawvideo','-']
    buf=subprocess.check_output(command,creationflags=subprocess.CREATE_NO_WINDOW)
    y=np.frombuffer(buf,dtype=np.uint8).reshape(-1,90,160).astype(float)
    before=y[:6].mean(axis=0)
    after=y[-10:].mean(axis=0)
    diff=after-before
    mask=np.abs(diff)>55
    assert mask.sum()>1000
    # Luma projection of the strongly varying pixels. This is not UI opacity.
    phase=(((y-before)[:,mask])*diff[mask]).sum(axis=1)/(diff[mask]**2).sum()
    onset=int(np.argmax(phase>.1))
    near=int(np.argmax(phase>.9))
    assert 0<onset<=near<len(y)
    samples=load(r/'samples.json')
    active=[q for q in samples if q.get('opening',0)>0 and q['title']]
    if active:
        assert all(q['scene']['f']==[1,0,0] and q['pitch']==0 and q['yaw']==0 for q in active)
        assert all(a['opening']<=b['opening'] for a,b in zip(active,active[1:]))
    a=state['start']
    assert a['at']==state['title']['at'] and a['yaw']==0 and a['pitch']==0
    report=dict(clip=cap['sha256'],sampleFrames=len(y),samplePixels=int(mask.sum()),
        projection10s=round(onset/30,3),projection90s=round(near/30,3),
        intermediateFrames=int(((phase>.1)&(phase<.9)).sum()),
        greatestStep=round(float(np.diff(phase).max()),4),
        largestReverse=round(float(np.diff(phase).min()),4),
        exposedEyeSamples=len(active),initial=a['at'],target='haven')
    store(r/'entry-motion.json', report)
    print(tag,report)
    return report
if __name__=='__main__':
    for name in sys.argv[1:]:evaluate(name)
