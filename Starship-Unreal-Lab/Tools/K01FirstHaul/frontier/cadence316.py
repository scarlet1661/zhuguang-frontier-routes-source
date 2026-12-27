"""Isolated warm dock operations with QPC, access counters and game-frame bins.
No OS input, profile changes or frame capture. A separate command does reduction.
"""
from dock_trial305 import Trial, Cockpit, checkpoint, OUT, open_save, menu, SLOT, load, store, digest
from pathlib import Path
import ctypes as C
import re,time,threading,sys,uuid
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from gpu_load import GpuLoad

def stamp():return time.perf_counter()+16777216.

def observe(c,halt,ready):
    # Only this child process and its own synthetic save. Device use is aggregate.
    io=C.WinDLL('kernel32',use_last_error=True).GetProcessIoCounters
    io.argtypes=[C.c_void_p,C.c_void_p]
    stats=(C.c_uint64*6)()
    child=C.c_void_p(int(c.p._handle))
    slot=c.user/SLOT
    assert slot.resolve()==slot
    data=[];device=[];prev=None;nextGpu=0
    gpu=GpuLoad()
    try:
        while not halt.is_set():
            if not io(child,C.byref(stats)):raise C.WinError(C.get_last_error())
            try:written=slot.stat().st_mtime_ns
            except FileNotFoundError:written=0
            key=(stats[0],stats[3],stats[1],stats[4],written)
            if key!=prev:
                data.append([stamp(),*key]);prev=key
            if stamp()>=nextGpu:
                sample=gpu.sample(c.pid)
                device.append([stamp(),sample['ownedBusyPercent'],sample['externalBusyPercent']])
                nextGpu=device[-1][0]+.42
            if len(device):ready.set()
            halt.wait(.016)
        return dict(io=data,device=device)
    finally:gpu.close()

def bench(version,mode):
    assert re.fullmatch('crossing[0-9]{3,4}',version)and mode in ('load','unload')
    label='cadence'+version[8:]+mode+'-'+uuid.uuid4().hex[:6]
    print(label,flush=True)
    c=Cockpit(version,label,label,1080,0,timeout=200)
    port=checkpoint(c,mode)
    unload=mode=='unload'
    windows=[]
    with c,ThreadPoolExecutor(1)as pool:
        halt=threading.Event();active=threading.Event()
        task=pool.submit(observe,c,halt,active)
        try:
            t=Trial(c);t.port=port
            if not active.wait(6):
                halt.set();task.result();raise RuntimeError('device counters')
            first=open_save(t)
            assert first['dock']==port and first['sit'] and not first['busy'] and not first['credits']
            assert abs(stamp()-first['time'])<1
            def timed(tag,action,settle=.52):
                begin=stamp();action();t.pause(settle)
                windows.append([tag,begin,stamp()])
            def show(tag,prefix):
                row=[r for r in t.pull()['menu'] if r['on']and r['text'].startswith(prefix)]
                if len(row)!=1:raise RuntimeError((prefix,menu(t.pull())))
                b=row[0]
                timed(tag,lambda:c.action('click',b['text'],index=b['i']))
            def turn(tag):
                y=c.latest['yaw']
                timed(tag,lambda:t.turn(19,1,.82),.3)
                t.pause(.16)
                peak=c.latest['yaw']
                timed(tag+'-back',lambda:t.turn(-19,-1,.82),.35)
                swing=(peak-y+180)%360-180
                print(tag,'yaw',round(swing,2),flush=True)
                c.deferred.setdefault('view.json',[]).append([tag,y,peak,c.latest['yaw']])
            show('first-helm','F1')
            turn('first-turn')
            show('first-work','F3')
            show('back-helm','F1')
            turn('turn')
            show('work','F3')
            if not unload and not any('一键装货' in b for b in menu(t.pull())):
                show('dock','F2')
                if not any('一键装货' in b for b in menu(t.pull())):show('contract','委托2')
            show('operate','卸货并结算'if unload else '一键装货')
            start=t.mark('start')
            assert start['busy'] and start['pending']==12 and start['credits']==(1130 if unload else 0)
            show('working-helm','F1')
            turn('loaded-turn')
            show('working-page','F3')
            t.wait(lambda a:a['busy'] and a['pending']==4,'first handoff',39)
            second=t.mark('second')
            assert second['pending']==4
            show('second-helm','F1');show('second-page','F3')
            t.wait(lambda a:a['busy'] and a['pending']==0,'final handoff',44)
            # Do not put an externally requested state read on the handoff itself.
            t.pause(1.2)
            last=t.mark('last')
            assert not last['pending']
            t.wait(lambda a:not a['busy'],'parked',29)
            t.pause(1.22)
            end=t.mark('parked')
            assert end['dock']==port and end['sit'] and not end['move'] and not end['pending']
            assert end['slot']==([0]*5 if unload else t.volume)
            assert end['data']['paid']==(['BR-001']if unload else []) and end['credits']==(1130 if unload else 0)
            if unload:assert end['stock']==t.volume
            assert not c.fps and not c.settings['osInput'] and not c.settings['screenCaptured']
        finally:
            halt.set()
            c.deferred['intervals.json']=windows
            c.deferred['counters.json']=task.result(timeout=5)
            for k in list(c.deferred):
                if k.startswith('state-'):del c.deferred[k]
    stop=load(c.target/'end.json')
    assert not stop['exit'] and stop['normalWindowChecks'] and not stop['exception'] and not stop['closeTimeout']
    assert stop['videoFrames']==0 and stop['lastLayout'][:2]==[0,0] and '-ResX=1920' in c.settings['args'] and '-ResY=1080' in c.settings['args']
    files=['origin.json','frameclock.npy','thread-bins.npy','intervals.json','view.json','samples.json','counters.json','attempts.json','events.json','end.json','start.json']
    store(c.target/'done.json',dict(version=version,source=c.settings['programme'],mode=mode,
                                   hashes={k:digest(c.target/k) for k in files}))
    print('closed',label,flush=True)

def first_page(version,mode,moving=""):
    """Short visual control, deliberately kept out of the no-capture series."""
    assert moving in ("","motion")
    assert re.fullmatch('crossing[0-9]{3,4}',version) and mode in ('load','unload')
    label='artwork'+version[8:]+'-'+uuid.uuid4().hex[:6]
    print(label,flush=True)
    c=Cockpit(version,label,label,1080,3,timeout=110)
    port=checkpoint(c,mode)
    times=[]
    with c:
        t=Trial(c);t.port=port
        start=open_save(t)
        assert start['dock']==port and not start['busy'] and start['sit']
        for key,action in [('cold','F1'),('warm','F1')]:
            t.hit(action,.52)
            t.turn(19,1,.82);t.pause(.46);t.turn(-19,-1,.82);t.pause(.35)
            a=stamp();t.hit('F3',.52)
            times.append((key,a,stamp()))
            t.pause(.55)
            view=t.mark(key,True)
            assert view['dock']==port and not view['busy'] and view['slot']==start['slot']
            assert any(option.startswith('卸货并结算' if mode=='unload' else '一键装货') for option in menu(view)),menu(view)
        if moving:
            # Visual proof only. No pixel capture during the timing run.
            assert mode=='unload'
            t.hit('卸货并结算',.25)
            def slide(tag):
                v=t.mark(tag,True)
                assert v['busy'] and v['credits']==1130 and v['sit'] and not v['move']
                return v
            t.wait(lambda a:a['busy'] and a['cart'][0]<12,'lift',9)
            slide('lift')
            t.wait(lambda a:a['busy'] and a['cart'][2]<-2,'slot',8)
            slide('slot')
            t.wait(lambda a:a['carrying'],'loaded',8)
            slide('full')
            t.wait(lambda a:a['cart'][0]>5.5 and a['carrying'],'outside',9)
            slide('leave')
            t.hit('F1',.66)
            slide('back')
            t.turn(-12,0,.62)
            t.pause(.58)
            slide('helm')
            t.hit('F3',.70)
            slide('again')
            t.hit('F1',.70)
            slide('return')
        t.pause(.72)
        c.deferred['intervals.json']=times
        for k in list(c.deferred):
            if k.startswith('state-'):del c.deferred[k]
    stop=load(c.target/'end.json')
    assert not stop['exit'] and stop['normalWindowChecks'] and not stop['exception'] and not stop['closeTimeout']
    assert stop['videoFrames']>0 and not c.settings['screenCaptured'] and not c.settings['osInput']
    names=['cold.png','warm.png','start.json','origin.json','frameclock.npy','intervals.json','end.json','attempts.json']
    if moving:names.extend(t+'.png' for t in ('lift','slot','full','leave','back','helm','again','return'))
    store(c.target/'visual.json',dict(version=version,source=c.settings['programme'],fps=c.fps,mode=mode,
        hashes={k:digest(c.target/k)for k in names}))
    print('visual',label,stop['videoFrames'],flush=True)

if __name__=='__main__':
    if sys.argv[1:2]==['--visual']:first_page(*sys.argv[2:])
    else:bench(*sys.argv[1:])
