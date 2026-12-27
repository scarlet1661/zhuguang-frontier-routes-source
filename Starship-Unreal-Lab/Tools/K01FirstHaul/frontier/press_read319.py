"""Report the intervals containing actual (private) save slot replacements.
ReadDirectoryChangesW timestamps are notification observations, not kernel timings.
Keep frame pace and time until receipt separate from Slate's click acknowledgement.
"""
from pathlib import Path
import re,sys,json,hashlib
import numpy as np

TESTS=Path(__file__).resolve().parents[3]/'Automation/Evidence/K01FirstHaul/tests'
def load(p):
    return json.loads(p.read_bytes())
def detail(label):
    assert re.fullmatch('press[0-9]{3,4}-[0-9a-f]{6}',label)
    p=TESTS/label
    assert p.resolve()==p
    log=load(p/'press.json');start=load(p/'start.json');end=load(p/'end.json')
    verify=load(p/'attempts.json')
    assert not start['osInput'] and not start['screenCaptured']
    assert not end['exit'] and not end['closeTimeout'] and not end['videoFrames'] and not end['exception']
    assert verify['charged']['pending']==12 and verify['charged']['busy']
    unloading=log['mode']=='unload'
    assert verify['charged']['credits']==(1130 if unloading else 0)
    assert verify['charged']['paid']==(['BR-001'] if unloading else [])
    assert start['programme']==load(TESTS.parent/(log['version']+'-play')/'inputs.json')['gameSourceHash']
    window=log['request']
    slots=[t for t,op,name in log['events'] if op==5 and name=='slot' and t>=window]
    assert len(slots)>=2,slots
    frames=np.load(p/'frameclock.npy',allow_pickle=False)
    thread=np.load(p/'thread-bins.npy',allow_pickle=False).astype('int32')*2
    assert len(thread)==len(frames) and np.all(np.diff(frames[:,0])>0)
    idx=[int(np.searchsorted(frames[:,0],t)) for t in slots]
    # Both saves used to fall inside a single frame. Keep any extras visible.
    rows=[dict(frame=i+1,ms=round(1000*frames[i,1],3),cpuWaitRtRhi=thread[i].tolist()) for i in sorted(set(idx))]
    value=lambda t:round(1000*(t-window),3)
    allms=frames[(frames[:,0]>=window)&(frames[:,0]<=window+.50),1]*1000
    assert len(allms)>0
    return dict(trial=label,mode=log['mode'],build=log['version'],source=start['programme'],
        ackMs=value(log['ack']),replacedMs=[value(t)for t in slots],frames=rows,
        clickHalfSecondMaxMs=round(float(max(allms)),3),longestWriteFrameMs=max(q['ms'] for q in rows),
        origin=load(p/'origin.json'),privateSlotChanges=len(slots),
        paid=verify['charged']['paid'],raw={n:hashlib.sha256((p/n).read_bytes()).hexdigest()
          for n in ('press.json','origin.json','attempts.json','frameclock.npy','thread-bins.npy')})
def report(olderLoad,olderUnload,currentLoad,currentUnload):
    trials=[detail(n)for n in (olderLoad,olderUnload,currentLoad,currentUnload)]
    for p,q in zip(trials[:2],trials[2:]):
        assert p['mode']==q['mode'] and p['origin']==q['origin']
    for t in trials:
        print(t['trial'],t['replacedMs'],t['frames'],t['clickHalfSecondMaxMs'])
    checks=dict(baselineSameFrame=all(len(x['frames'])==1 and x['privateSlotChanges']==2 for x in trials[:2]),
           separateFrames=all(len(x['frames'])==2 and x['privateSlotChanges']==2 for x in trials[2:]))
    print(checks)
    ev=dict(proof=checks,rows=trials,limitations='Private slot directory notifications on the same QPC clock. The filesystem or scheduler can delay them. Click ACK is not proof of payment. Not a full voyage or a throughput test.')
    (TESTS/currentLoad/'replacements.json').write_text(json.dumps(ev,ensure_ascii=False,indent=1),'utf8')
    return ev
if __name__=='__main__':report(*sys.argv[1:])
