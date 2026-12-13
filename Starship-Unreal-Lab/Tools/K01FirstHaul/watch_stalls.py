"""Tie whole-haul frame spikes to file writes and device load without reading a campaign or inspecting other processes."""
import ctypes as C
import sys,time
from concurrent.futures import ThreadPoolExecutor
from threading import Event
from pathlib import Path
from pilot import Cockpit,FlightJournal
from isolate import OUT,store

def observe(c,stop,profile):
    io=C.WinDLL('kernel32',use_last_error=True).GetProcessIoCounters
    io.argtypes=[C.c_void_p,C.c_void_p]
    stats=(C.c_uint64*6)()
    filename=profile/'Saved'/'WayfarerRuntime'/'campaign-unreal.json'
    handle=C.c_void_p(int(c.p._handle))
    # UE uses QueryPerformanceCounter with the Win64 epoch bias.
    def stamp():return time.perf_counter()+16777216.
    assert abs(stamp()-c.latest['time'])<5.
    device=C.c_void_p()
    api=C.WinDLL('C:/Windows/System32/nvml.dll')
    rate=(C.c_uint*2)()
    writes=[];util=[];previous=None
    next_sample=0.
    if api.nvmlInit_v2()!=0:raise RuntimeError('NVML unavailable')
    try:
        if api.nvmlDeviceGetHandleByIndex_v2(0,C.byref(device))!=0:raise RuntimeError('Device unavailable')
        while not stop.is_set():
            if not io(handle,C.byref(stats)):raise C.WinError(C.get_last_error())
            try:modified=filename.stat().st_mtime_ns
            except FileNotFoundError:modified=None
            key=(stats[1],stats[4],modified)
            if key!=previous:
                writes.append([stamp(),*key])
                previous=key
            if stamp()>=next_sample:
                if api.nvmlDeviceGetUtilizationRates(device,C.byref(rate))!=0:raise RuntimeError('Load unavailable')
                util.append([stamp(),*rate])
                next_sample=util[-1][0]+.45
            stop.wait(.018)
    finally:
        api.nvmlShutdown()
    return dict(changes=writes,deviceWideGPU=util,periodMinSeconds=.018)

if __name__=='__main__':
    if not __debug__:raise RuntimeError("Need assertions")
    version,tag=sys.argv[1:]
    c=Cockpit(version,tag,tag,1080,0,live=False,perf=True)
    assert c.user.resolve()==OUT/'profiles'/tag and c.target.resolve()==OUT/'tests'/tag
    end=Event()
    with c,ThreadPoolExecutor(1) as pool:
        assert not c.settings['existing']
        task=pool.submit(observe,c,end,c.user)
        try:
            FlightJournal(c).regular()
        finally:end.set()
        report=task.result()
    store(c.target/'stalls.json',report)
    from pace import analyse
    metrics=analyse(tag)
    store(c.target/'pace.json',metrics)
    print(tag,metrics['during'],len(report['changes']),len(report['deviceWideGPU']))
