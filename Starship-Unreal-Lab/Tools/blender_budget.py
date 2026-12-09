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
from Workflow.resource_budget import acceptance_pending, admit, reserve, sample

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

def next_cap_bps(current_bps,outside,active=1):
    """Same cap rule in hundredths of a percent (1..10000), avoiding 20//3=6 -> 18% floor loss."""
    total=int(round(max(FLOOR,min(CEILING,100-outside-RESERVE))*100))
    target=max(1,total//max(1,active))
    return int(target if target<current_bps else min(target,current_bps+STEP_UP*100))

class LaneLoad:
    r"""Each lane publishes its CPU use, so the others can count live lanes and tell them from outside load.

    One writer per slot. The sequence number is odd while a slot is being written; readers retry.
    Also reads legacy V1 board (Local\WayfarerBlenderLaneLoad) read-only if present during transition.
    """
    def __init__(self):
        import mmap,struct
        self.struct=struct.Struct('QddIQ')  # sequence, percent of machine, time.monotonic(), pid, sequence
        self.v1_struct=struct.Struct('dd')  # legacy V1: percent of machine, time.time()
        self.view=mmap.mmap(-1,self.struct.size*LANES,tagname=r'Local\WayfarerBlenderLaneLoadV2')
        self.sequence=0
    def report(self,lane,percent,pid=None):
        pid=os.getpid() if pid is None else pid
        at=lane*self.struct.size
        self.sequence+=2
        self.struct.pack_into(self.view,at,self.sequence-1,percent,time.monotonic(),pid,self.sequence-1)
        self.struct.pack_into(self.view,at,self.sequence,percent,time.monotonic(),pid,self.sequence)
    def _read_v1(self):
        """Read-only probe of legacy V1 board; never creates V1 if no legacy supervisor is running."""
        handle=open_mapping(0x0004,False,r'Local\WayfarerBlenderLaneLoad')  # FILE_MAP_READ
        if not handle:return {}
        base=None
        try:
            size=self.v1_struct.size*LANES
            base=map_view(handle,0x0004,0,0,size)
            if not base:return {}
            raw1=ctypes.string_at(base,size)
            raw2=ctypes.string_at(base,size)
            now=time.time()
            found={}
            for index in range(LANES):
                off=index*self.v1_struct.size
                p1,t1=self.v1_struct.unpack_from(raw1,off)
                p2,t2=self.v1_struct.unpack_from(raw2,off)
                if p1==p2 and t1==t2 and 0.<=p1<=100. and 0.<=now-t1<3.:
                    found[index]=p1
            return found
        finally:
            if base:unmap_view(base)
            close(handle)
    def live(self,lane):
        """(percent) of every other lane that reported within three seconds."""
        rows=[]
        v1=None
        for index in range(LANES):
            if index==lane:continue
            v2_found=False
            for _ in range(4):
                first,percent,stamp,pid,second=self.struct.unpack_from(self.view,index*self.struct.size)
                if first==second and not first&1:
                    if pid and 0<=time.monotonic()-stamp<3:
                        rows.append(percent)
                        v2_found=True
                    break
            if not v2_found:
                if v1 is None:v1=self._read_v1()
                if index in v1:rows.append(v1[index])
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
open_mapping=api('OpenFileMappingW',[W.DWORD,W.BOOL,W.LPCWSTR],W.HANDLE)
map_view=api('MapViewOfFile',[W.HANDLE,W.DWORD,W.DWORD,W.DWORD,ctypes.c_size_t],W.LPVOID)
unmap_view=api('UnmapViewOfFile',[W.LPVOID],W.BOOL)
create_snapshot=api('CreateToolhelp32Snapshot',[W.DWORD,W.DWORD],W.HANDLE)
open_thread=api('OpenThread',[W.DWORD,W.BOOL,W.DWORD],W.HANDLE)
resume_thread=api('ResumeThread',[W.HANDLE],W.DWORD)

class ThreadEntry32(ctypes.Structure):
    _fields_=[('dwSize',W.DWORD),('cntUsage',W.DWORD),('th32ThreadID',W.DWORD),
              ('th32OwnerProcessID',W.DWORD),('tpBasePri',ctypes.c_long),
              ('tpDeltaPri',ctypes.c_long),('dwFlags',W.DWORD)]

thread32_first=api('Thread32First',[W.HANDLE,ctypes.POINTER(ThreadEntry32)],W.BOOL)
thread32_next=api('Thread32Next',[W.HANDLE,ctypes.POINTER(ThreadEntry32)],W.BOOL)

def resume_process(pid):
    """Resume the initial suspended thread(s) of a child created with CREATE_SUSPENDED."""
    snap=create_snapshot(0x00000004,0)  # TH32CS_SNAPTHREAD
    if snap==W.HANDLE(-1).value or not snap:checked(False)
    resumed=0
    try:
        entry=ThreadEntry32();entry.dwSize=ctypes.sizeof(entry)
        if thread32_first(snap,ctypes.byref(entry)):
            while True:
                if entry.th32OwnerProcessID==pid:
                    th=checked(open_thread(0x0002,False,entry.th32ThreadID))  # THREAD_SUSPEND_RESUME
                    try:
                        if resume_thread(th)==0xffffffff:checked(False)
                        resumed+=1
                    finally:close(th)
                if not thread32_next(snap,ctypes.byref(entry)):break
    finally:close(snap)
    if not resumed:raise RuntimeError(f'No suspended thread found for pid {pid}')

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

def job_cap_bps(job):
    rate=(W.DWORD*2)()
    checked(query_job(job,15,ctypes.byref(rate),ctypes.sizeof(rate),None))
    return int(rate[1]) if rate[0]&5==5 else None

def job_cap(job):
    bps=job_cap_bps(job)
    return bps//100 if bps is not None else None

def set_cap_bps(job,bps):
    # JobObjectCpuRateControlInformation: ENABLE | HARD_CAP, 1/100 percent (1..10000).
    rate=(W.DWORD*2)(0x1|0x4,max(1,min(10000,int(bps))))
    checked(set_job(job,15,ctypes.byref(rate),ctypes.sizeof(rate)))

def set_cap(job,percent):
    set_cap_bps(job,int(round(100*percent)))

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
        # Check RAM/commit admission BEFORE occupying a lane mutex; if RAM drops while waiting
        # for a free lane, release the lane immediately and wait for memory headroom again.
        slot=resources.enter_context(ExitStack())
        while True:
            slot.enter_context(reserve('blender'))
            got=wait_any(LANES,lanes,False,0xffffffff)
            if got<LANES:lane=got
            elif 0x80<=got<0x80+LANES:lane=got-0x80  # abandoned by a killed supervisor
            else:checked(False)
            if admit('blender',*sample()):break
            release(lanes[lane]);lane=None;slot.close()
        # One job per lane: callers arrive inside different parent jobs (terminal, relay session),
        # and Windows refuses to put them into one shared job. Each lane starts at its floor share.
        board=LaneLoad()
        board.report(lane,0.)
        resources.callback(board.close,lane)
        running=lambda:board.active(lane)  # read-only: probing the lane mutexes made lanes miscount each other
        job=checked(create_job(None,None))
        kill_on_close(job)
        set_cap_bps(job,next_cap_bps(CEILING*100,100,running()))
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
        # Keep the supervisor outside the capped job: spawn Blender CREATE_SUSPENDED, assign only
        # Blender (and its future descendants) to the job, then resume. Supervisor stays responsive
        # and close(job) in finally will not self-terminate the supervisor or swallow exit codes.
        with peer:
            os.set_handle_inheritable(peer.fileno(),True)
            startup=subprocess.STARTUPINFO(lpAttributeList={'handle_list':[peer.fileno()]})
            env['WAYFARER_FRAME_PIPE']=str(peer.fileno())
            child=subprocess.Popen(cmd,env=env,stdin=subprocess.DEVNULL,startupinfo=startup,
                creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS|0x00000004)
        handle=W.HANDLE(int(child._handle))
        checked(assign(job,handle))
        owned=W.BOOL()
        checked(in_job(handle,job,ctypes.byref(owned)))
        if not owned.value:raise RuntimeError('Blender did not inherit the CPU limit')
        resume_process(child.pid)
        last=time.monotonic();previous=cpu_seconds(handle);samples=[]
        cores=os.cpu_count() or 1
        idle0,total0=machine_seconds();ours0=job_seconds(job);caps_bps=[job_cap_bps(job)];outside_seen=[]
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
                    cap_bps=next_cap_bps(caps_bps[-1],outside,running())
                    if cap_bps!=caps_bps[-1]:set_cap_bps(job,cap_bps)
                    caps_bps.append(cap_bps);outside_seen.append(outside)
                    idle0,total0,ours0=idle1,total1,ours1
        caps=[round(b/100,2) for b in caps_bps]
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
