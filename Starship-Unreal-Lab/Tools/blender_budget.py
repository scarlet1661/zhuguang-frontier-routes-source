"""Wayfarer background Blender only. One render at a time, four threads, 20% CPU."""
import ctypes
from ctypes import wintypes as W
from contextlib import ExitStack
import json
from multiprocessing import Pipe
import os
from pathlib import Path
import subprocess
import sys
import time
from Workflow.resource_budget import reserve

BLENDER=Path('C:/Program Files/Blender Foundation/Blender 5.2/blender.exe')
CPU_PERCENT=20
THREADS=min(4,os.cpu_count() or 1)
kernel=ctypes.WinDLL('kernel32',use_last_error=True)

def api(name,args,result):
    fn=getattr(kernel,name)
    fn.argtypes=args
    fn.restype=result
    return fn

create_mutex=api('CreateMutexW',[W.LPVOID,W.BOOL,W.LPCWSTR],W.HANDLE)
wait=api('WaitForSingleObject',[W.HANDLE,W.DWORD],W.DWORD)
release=api('ReleaseMutex',[W.HANDLE],W.BOOL)
close=api('CloseHandle',[W.HANDLE],W.BOOL)
create_job=api('CreateJobObjectW',[W.LPVOID,W.LPCWSTR],W.HANDLE)
set_job=api('SetInformationJobObject',[W.HANDLE,ctypes.c_int,W.LPVOID,W.DWORD],W.BOOL)
assign=api('AssignProcessToJobObject',[W.HANDLE,W.HANDLE],W.BOOL)
in_job=api('IsProcessInJob',[W.HANDLE,W.HANDLE,ctypes.POINTER(W.BOOL)],W.BOOL)
this_process=api('GetCurrentProcess',[],W.HANDLE)
process_times=api('GetProcessTimes',[W.HANDLE]+[ctypes.POINTER(W.FILETIME)]*4,W.BOOL)

def checked(value):
    if not value:raise ctypes.WinError(ctypes.get_last_error())
    return value

def cpu_seconds(handle):
    times=[W.FILETIME() for _ in range(4)]
    checked(process_times(handle,*(ctypes.byref(value) for value in times)))
    return sum((t.dwHighDateTime<<32)+t.dwLowDateTime for t in times[2:])*1.e-7

def main(args):
    options=args[:args.index('--')] if '--' in args else args
    if '--background' not in options or '--python' not in options or any(k in options for k in ('--threads','-t')):
        raise ValueError('Expected project background script arguments without a thread override')
    if ctypes.windll.shell32.IsUserAnAdmin():raise RuntimeError('Start Blender as a normal user')
    kernel.SetErrorMode(0x8003)
    mutex=checked(create_mutex(None,False,r'Local\WayfarerBackgroundBlenderQueue'))
    job=None
    acquired=False
    child=None
    resources=ExitStack()
    try:
        acquired=wait(mutex,0xffffffff) in (0,0x80)
        checked(acquired)
        # Acquire the art queue first. A second artist must never hold the
        # resource needed to resume the first artist between images.
        slot=resources.enter_context(ExitStack())
        slot.enter_context(reserve('blender'))
        job=checked(create_job(None,r'Local\WayfarerBackgroundBlenderCpuBudget'))
        # JobObjectCpuRateControlInformation: ENABLE | HARD_CAP, 1/100 percent.
        rate=(W.DWORD*2)(0x1|0x4,100*CPU_PERCENT)
        checked(set_job(job,15,ctypes.byref(rate),ctypes.sizeof(rate)))
        # This short-lived wrapper joins before starting Blender. Its children
        # inherit the job during creation, including native denoising helpers.
        checked(assign(job,this_process()))
        i=options.index('--python')
        flight_source=Path(__file__).resolve().parents[2]/'Starship-Interior/artifacts/gameplay-art/ART-FLIGHT-02-cockpit-motion-v1/source/fm_chase_bl.py'
        preload=['--python',str(Path(__file__).parent/'Workflow/frame_cache.py')] if Path(args[i+1]).resolve()==flight_source else []
        boundary=Path(__file__).parent/'Workflow/blender_frame_boundary.py'
        cmd=[str(BLENDER),*args[:i],'--threads',str(THREADS),'--python',str(boundary),*preload,*args[i:]]
        env=os.environ.copy()
        for var in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS','BLIS_NUM_THREADS','NUMEXPR_NUM_THREADS'):
            env[var]=str(THREADS)
        started=time.time()
        channel,peer=Pipe()
        resources.callback(channel.close)
        with peer:
            os.set_handle_inheritable(peer.fileno(),True)
            startup=subprocess.STARTUPINFO(lpAttributeList={'handle_list':[peer.fileno()]})
            env['WAYFARER_FRAME_PIPE']=str(peer.fileno())
            child=subprocess.Popen(cmd,env=env,stdin=subprocess.DEVNULL,startupinfo=startup,
                creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS)
        owned=W.BOOL()
        handle=W.HANDLE(int(child._handle))
        checked(in_job(handle,job,ctypes.byref(owned)))
        if not owned.value:raise RuntimeError('Blender did not inherit the CPU limit')
        last=time.monotonic();previous=cpu_seconds(handle);samples=[]
        while child.poll() is None:
            if channel.poll(.5):
                try:message=channel.recv_bytes()
                except EOFError:
                    child.wait()
                    break
                if message!=b'boundary':raise RuntimeError('Unexpected Blender frame message')
                print('WF_ART yielding at image boundary',flush=True)
                slot.close()
                slot.enter_context(reserve('blender'))
                channel.send_bytes(b'resume')
                print('WF_ART resumed in same Blender process',flush=True)
            now=time.monotonic();used=cpu_seconds(handle)
            if now-last>=.45:
                samples.append(100*(used-previous)/((now-last)*(os.cpu_count() or 1)))
                last,previous=now,used
        print('WF_BLENDER_BUDGET '+json.dumps(dict(pid=child.pid,started=started,ended=time.time(),
            threads=THREADS,cpuLimitPercent=CPU_PERCENT,inJob=bool(owned.value),samples=len(samples),
            peakSamplePercent=round(max(samples),2) if samples else None,exitCode=child.returncode)),flush=True)
        return child.returncode
    finally:
        if child is not None and child.poll() is None:child.kill();child.wait()
        resources.close()
        if job:close(job)
        if acquired:release(mutex)
        close(mutex)

if __name__=='__main__':
    sys.exit(main(sys.argv[1:]))
