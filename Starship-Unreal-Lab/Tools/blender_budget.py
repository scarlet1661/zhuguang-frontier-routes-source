"""Wayfarer background Blender only. Up to three lanes; the shared CPU cap follows the machine.

Each lane runs in its own hard-capped Windows job and publishes its CPU use. Twice a second its
supervisor measures what everything that is not a lane is using and resets the cap: the lanes
together get the whole machine minus that load minus a reserve, kept between the 20% floor and
88%, split equally between the lanes that are running. A rise in outside load lowers the cap at
once; spare capacity is taken back in steps. Renders no longer exclude a cook, a build or a client
acceptance. While one of those is announced the lanes hold their floor share: a GPU-bound client uses
little CPU, so its load alone would let the renders climb beside it. If a supervisor is killed, its
job closes and takes its Blender with it.
"""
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
from Workflow.resource_budget import acceptance_pending, reserve

BLENDER=Path('C:/Program Files/Blender Foundation/Blender 5.2/blender.exe')
FLOOR,CEILING,RESERVE,STEP_UP=20,88,12,8  # percent of the whole machine; STEP_UP per half second
LANES=3
THREADS=max(4,(os.cpu_count() or 4)-2)

def next_cap(current,outside,active=1):
    """New cap for one lane from its cap now in force and the load of everything that is not a lane.

    The budget for all lanes together is the machine minus outside load minus the reserve, kept
    between the floor and the ceiling; running lanes take equal shares of it.
    """
    target=max(FLOOR,min(CEILING,100-outside-RESERVE))//max(1,active)
    return int(target if target<current else min(target,current+STEP_UP))

class LaneLoad:
    """Each lane publishes its CPU use, so the others can count live lanes and tell them from outside load.

    One writer per slot. The sequence number is odd while a slot is being written; readers retry.
    """
    def __init__(self):
        import mmap,struct
        self.struct=struct.Struct('QddIQ')  # sequence, percent of machine, time.monotonic(), pid, sequence
        self.view=mmap.mmap(-1,self.struct.size*LANES,tagname=r'Local\WayfarerBlenderLaneLoadV2')
        self.sequence=0
    def report(self,lane,percent,pid=None):
        pid=os.getpid() if pid is None else pid
        at=lane*self.struct.size
        self.sequence+=2
        self.struct.pack_into(self.view,at,self.sequence-1,percent,time.monotonic(),pid,self.sequence-1)
        self.struct.pack_into(self.view,at,self.sequence,percent,time.monotonic(),pid,self.sequence)
    def live(self,lane):
        """(percent) of every other lane that reported within three seconds."""
        rows=[]
        for index in range(LANES):
            if index==lane:continue
            for _ in range(4):
                first,percent,stamp,pid,second=self.struct.unpack_from(self.view,index*self.struct.size)
                if first==second and not first&1:
                    if pid and 0<=time.monotonic()-stamp<3:rows.append(percent)
                    break
        return rows
    def others(self,lane):
        return sum(self.live(lane))
    def active(self,lane):
        return 1+len(self.live(lane))
    def close(self,lane):
        self.report(lane,0.,0);self.view.close()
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
system_times=api('GetSystemTimes',[ctypes.POINTER(W.FILETIME)]*3,W.BOOL)
query_job=api('QueryInformationJobObject',[W.HANDLE,ctypes.c_int,W.LPVOID,W.DWORD,W.LPVOID],W.BOOL)
wait_any=api('WaitForMultipleObjects',[W.DWORD,ctypes.POINTER(W.HANDLE),W.BOOL,W.DWORD],W.DWORD)

class Accounting(ctypes.Structure):
    _fields_=[(k,ctypes.c_longlong) for k in ('user','kernel','periodUser','periodKernel')]+[
        (k,W.DWORD) for k in ('faults','processes','active','terminated')]

def machine_seconds():
    """(idle, total) CPU seconds summed over all logical processors."""
    idle,kernel,user=W.FILETIME(),W.FILETIME(),W.FILETIME()
    checked(system_times(ctypes.byref(idle),ctypes.byref(kernel),ctypes.byref(user)))
    value=lambda t:((t.dwHighDateTime<<32)+t.dwLowDateTime)*1.e-7
    return value(idle),value(kernel)+value(user)  # kernel time includes idle time

def job_seconds(job):
    info=Accounting()
    checked(query_job(job,1,ctypes.byref(info),ctypes.sizeof(info),None))
    return (info.user+info.kernel)*1.e-7

def job_cap(job):
    rate=(W.DWORD*2)()
    checked(query_job(job,15,ctypes.byref(rate),ctypes.sizeof(rate),None))
    return rate[1]//100 if rate[0]&5==5 else None

def set_cap(job,percent):
    # JobObjectCpuRateControlInformation: ENABLE | HARD_CAP, 1/100 percent.
    rate=(W.DWORD*2)(0x1|0x4,100*percent)
    checked(set_job(job,15,ctypes.byref(rate),ctypes.sizeof(rate)))

class BasicLimits(ctypes.Structure):
    _fields_=[('processTime',ctypes.c_longlong),('jobTime',ctypes.c_longlong),('flags',W.DWORD),
              ('minWorkingSet',ctypes.c_size_t),('maxWorkingSet',ctypes.c_size_t),('activeProcesses',W.DWORD),
              ('affinity',ctypes.c_size_t),('priority',W.DWORD),('scheduling',W.DWORD)]

class ExtendedLimits(ctypes.Structure):
    _fields_=[('basic',BasicLimits),('io',ctypes.c_ulonglong*6),('processMemory',ctypes.c_size_t),
              ('jobMemory',ctypes.c_size_t),('peakProcess',ctypes.c_size_t),('peakJob',ctypes.c_size_t)]

def kill_on_close(job):
    """A killed supervisor must not leave Blender running under a frozen cap in a lane others think is free."""
    limits=ExtendedLimits();limits.basic.flags=0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
    checked(set_job(job,9,ctypes.byref(limits),ctypes.sizeof(limits)))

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
    # The first lane keeps the old queue name, so a supervisor started before this change still
    # occupies exactly one lane.
    names=[r'Local\WayfarerBackgroundBlenderQueue']+[rf'Local\WayfarerBackgroundBlenderQueue{i}' for i in range(2,LANES+1)]
    lanes=(W.HANDLE*LANES)(*(checked(create_mutex(None,False,name)) for name in names))
    job=None
    lane=None
    child=None
    resources=ExitStack()
    try:
        got=wait_any(LANES,lanes,False,0xffffffff)
        if got<LANES:lane=got
        elif 0x80<=got<0x80+LANES:lane=got-0x80  # abandoned by a killed supervisor
        else:checked(False)
        slot=resources.enter_context(ExitStack())
        slot.enter_context(reserve('blender'))
        # One job per lane: callers arrive inside different parent jobs (terminal, relay session),
        # and Windows refuses to put them into one shared job. Each lane starts at its floor share.
        board=LaneLoad()
        board.report(lane,0.)
        resources.callback(board.close,lane)
        running=lambda:board.active(lane)  # read-only: probing the lane mutexes made lanes miscount each other
        job=checked(create_job(None,None))
        kill_on_close(job)
        set_cap(job,next_cap(CEILING,100,running()))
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
        cores=os.cpu_count() or 1
        idle0,total0=machine_seconds();ours0=job_seconds(job);caps=[job_cap(job)];outside_seen=[]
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
                samples.append(100*(used-previous)/((now-last)*cores))
                last,previous=now,used
                # Follow the machine: everything outside this job is somebody else's work.
                idle1,total1=machine_seconds();ours1=job_seconds(job)
                span=total1-total0
                if span>0:
                    busy=100*(1-(idle1-idle0)/span)
                    mine=100*(ours1-ours0)/span
                    board.report(lane,mine)
                    outside=100. if acceptance_pending() else max(0.,busy-mine-board.others(lane))
                    cap=next_cap(caps[-1],outside,running())
                    if cap!=caps[-1]:set_cap(job,cap)
                    caps.append(cap);outside_seen.append(outside)
                    idle0,total0,ours0=idle1,total1,ours1
        print('WF_BLENDER_BUDGET '+json.dumps(dict(pid=child.pid,started=started,ended=time.time(),
            threads=THREADS,lane=lane+1,lanes=LANES,
            cpuLimitPercent=dict(floor=FLOOR,ceiling=CEILING,min=min(caps),max=max(caps),last=caps[-1]),
            outsideLoadPercent=dict(min=round(min(outside_seen),1),max=round(max(outside_seen),1)) if outside_seen else None,
            inJob=bool(owned.value),samples=len(samples),
            peakSamplePercent=round(max(samples),2) if samples else None,exitCode=child.returncode)),flush=True)
        return child.returncode
    finally:
        if child is not None and child.poll() is None:child.kill();child.wait()
        resources.close()
        if job:close(job)
        if lane is not None:release(lanes[lane])
        for handle in lanes:close(handle)

if __name__=='__main__':
    sys.exit(main(sys.argv[1:]))
