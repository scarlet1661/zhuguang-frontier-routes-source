"""One fixed-camera, no-movie pass. Only the station's 12 synthetic peers move."""
from contextlib import ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory
from statistics import median
import math,struct,sys,threading,time,uuid
from visitors_trial import setup,OUT,load,store
from visitors_probe import wave
from rig import read_u
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from gpu_load import GpuLoad


def run(tag):
    if not __debug__:raise RuntimeError("checks required")
    label="frames"+tag[8:]+"-"+uuid.uuid4().hex[:6]
    print(label,flush=True)
    with TemporaryDirectory(dir=OUT,prefix="berth-cadence-") as tmp,ExitStack() as stack:
        lane,desk,before=setup(stack,Path(tmp).resolve(),tag,label)
        c=desk.c
        gpu=GpuLoad()
        stack.callback(gpu.close)
        leader=threading.current_thread()
        calls=[]
        handle=lane.handle
        def timed(*args,**kwargs):
            start=time.perf_counter()
            reply=handle(*args,**kwargs)
            if threading.current_thread()!=leader and args and args[0].endswith("/position"):
                calls.append((read_u(c.vm,64),round((time.perf_counter()-start)*1e3,3)))
            return reply
        lane.handle=timed
        stack.callback(setattr,lane,'handle',handle)
        submit=wave(lane)
        def count():return read_u(c.vm,64)
        def read():return c.action("state","quay")["visiting"]
        def span(lo,hi):
            assert 0<hi-lo<16384
            t=[]
            for index in range(lo+1,hi+1):
                at=524288+(index%16384)*32
                assert read_u(c.vm,at+24)==index
                ms=struct.unpack_from("<d",c.vm,at+8)[0]*1000
                t.append([index,round(ms,3),*(n*2 for n in c.vm[at+28:at+32])])
            rpc=[e for e in calls if lo<e[0]<=hi]
            return dict(first=lo+1,frames=len(t),p50=median(x[1] for x in t),
                p95=sorted(x[1] for x in t)[math.ceil(.95*len(t))-1],maximum=max(x[1] for x in t),
                over50=[x for x in t if x[1]>50],serverReports=len(rpc),
                serverOver20=[x for x in rpc if x[1]>20],serverMax=max((x[1] for x in rpc),default=None))
        def sample():
            g=gpu.sample(c.pid)
            return [count(),g['ownedBusyPercent'],g['externalBusyPercent']]
        results=[]
        sample()
        for dist in (6200,700,250,94,250,700,6200):
            n=0 if dist==6200 else 12
            tier={700:2,250:1,94:0,6200:-1}[dist]
            lo=count()
            until=time.monotonic()+12.
            while True:
                submit(dist)
                desk.pause(.31)
                v=read()
                if v["shown"]==n and (not n or (v["level"]==tier and
                       v["detail"]==(12 if dist==94 else 0) and v["gear"]==(12 if dist in (250,94) else 0))):break
                if time.monotonic()>until:raise AssertionError((dist,v))
            desk.pause(.48)
            submit(dist)
            v=read()
            assert v["shown"]==n and v["lampStatus"]==0 and v["boundLights"]==n
            switching=sample()
            a=count()
            ticks=[]
            # Keep the same steady window as the old probe. No screenshot or
            # injected state change until it ends. Counters are coarse windows.
            start=time.perf_counter()
            for step in (.38,.76,1.14,1.55):
                desk.pause(max(0.,step+start-time.perf_counter()))
                ticks.append(sample())
            b=count()
            final=read()
            assert final["shown"]==n and (not n or final["level"]==tier),final
            if int(tag[8:])>=301:
                # Guard against apparent wins from keeping ships hidden or
                # omitting the finer tier. Check every hull at both ends.
                for value in (v,final):
                    counts=[value[name] for name in ('nearCount','middleCount','farCount')]
                    assert counts==[n if j==tier else 0 for j in range(3)],(dist,counts)
                    # Incoming 700 m builds only base parts. At 250 m the
                    # full rig is present and 852 out of 912 were simplified in 300.
                    if dist in (94,250):
                        assert value['heavy']==912 and value['simplified']==(852 if dist==250 else 0),(dist,value)
                    elif n:assert 0<value['heavy']<=912
                    else:assert value['heavy']==0
            stats=dict(distance=dist,tier=tier,changed=span(lo,a),steady=span(a,b),gpuSwitch=switching,
                 seen=v['shown'],heavy=v['heavy'],tiers=[v.get(name) for name in ('nearCount','middleCount','farCount')],
                 gpuWindows=ticks,lastGC=[v.get("lastGC"),final.get("lastGC")],simplified=v["simplified"])
            results.append(stats)
            store(c.target/"windows.json",results)
            print(dist,stats["steady"]["frames"],stats["steady"]["maximum"],len(stats["steady"]["over50"]),flush=True)
        out=c.action("state","quay")
        for key in ("dock","stage","credits","slot","xyz"):assert before[key]==out[key],key
        with lane.lock:assert lane.db.execute("SELECT count(*) FROM freight_receipts").fetchone()[0]==0
        assert sum(q["steady"]["serverReports"] for q in results)>0
    end=load(c.target/"end.json")
    assert end["exit"]==0 and not end["closeTimeout"] and not end["exception"]
    store(c.target/"checked.json",dict(tag=tag,ue=1,synthetic=12,windowCount=len(results),
        route="static pilot; synthetic distances; client defaults; no video capture requested",
        bins="frame, total, prior game, game wait, render, RHI (ms, threads quantized at 2 ms)",
        gpu="frame, process busy %, external busy %; interval samples, not per-frame timings",
        server="handler only, position RPC for pilot; excludes round trip and client waits",exit=0))

if __name__=="__main__":run(*sys.argv[1:])
