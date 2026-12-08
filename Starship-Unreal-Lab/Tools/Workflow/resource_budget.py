"""Local admission for Wayfarer builds, Blender and texture generation. All capacities in GiB."""
import contextlib
import ctypes as C
from ctypes import wintypes as W
import json
import os
from pathlib import Path
import subprocess
import sys
import time

GIB=2**30
NEED={'blender':8,'texture':4,'build':12,'cook':16}
K=C.WinDLL('kernel32',use_last_error=True)
K.CreateMutexW.argtypes=[C.c_void_p,W.BOOL,W.LPCWSTR]
K.CreateMutexW.restype=W.HANDLE
K.OpenMutexW.argtypes=[W.DWORD,W.BOOL,W.LPCWSTR]
K.OpenMutexW.restype=W.HANDLE
ACCEPTANCE=r'Local\WayfarerAcceptanceRequested'
for name,args in [('WaitForSingleObject',[W.HANDLE,W.DWORD]),('CloseHandle',[W.HANDLE]),('ReleaseMutex',[W.HANDLE])]:
    getattr(K,name).argtypes=args

class Performance(C.Structure):
    _fields_=[('cb',W.DWORD)]+[(k,C.c_size_t) for k in ('total','limit','peak','physical','available','system','kernel','paged','nonpaged','page')]+[(k,W.DWORD) for k in ('handles','processes','threads')]

def sample():
    info=Performance();info.cb=C.sizeof(info)
    if not C.windll.psapi.GetPerformanceInfo(C.byref(info),info.cb):raise C.WinError()
    return info.available*info.page,(info.limit-info.total)*info.page

def admit(kind,ram,commit):
    need=NEED[kind]*GIB
    return ram>=need+4*GIB and commit>=need+8*GIB

def bounded_blender_running():
    """Recognize only our live 20% hard-capped Windows job, never by image name alone."""
    K.OpenJobObjectW.argtypes=[W.DWORD,W.BOOL,W.LPCWSTR];K.OpenJobObjectW.restype=W.HANDLE
    K.QueryInformationJobObject.argtypes=[W.HANDLE,C.c_int,C.c_void_p,W.DWORD,C.c_void_p]
    job=K.OpenJobObjectW(4,False,r'Local\WayfarerBackgroundBlenderCpuBudget')
    if not job:return False
    try:
        rate=(W.DWORD*2)();members=(W.ULONG*256)()
        return bool(K.QueryInformationJobObject(job,15,rate,C.sizeof(rate),None)
                    and rate[0]&5==5 and 0<rate[1]<=2000
                    and K.QueryInformationJobObject(job,3,members,C.sizeof(members),None)
                    and members[0]>=2)
    finally:K.CloseHandle(job)

@contextlib.contextmanager
def acceptance_requested():
    # Existence indicates demand. Each waiting/running acceptance holds its own
    # handle; Windows drops it on process exit, including an aborted acceptance.
    handle=K.CreateMutexW(None,False,ACCEPTANCE)
    if not handle:raise C.WinError(C.get_last_error())
    try:yield
    finally:K.CloseHandle(handle)

def acceptance_pending():
    handle=K.OpenMutexW(0x00100000,False,ACCEPTANCE)  # SYNCHRONIZE
    if handle:
        K.CloseHandle(handle)
        return True
    error=C.get_last_error()
    if error!=2:raise C.WinError(error)
    return False

@contextlib.contextmanager
def _artist_turn():
    handle=K.CreateMutexW(None,False,r'Local\WayfarerArtistFrame')
    if not handle:raise C.WinError(C.get_last_error())
    try:
        if K.WaitForSingleObject(handle,0xffffffff) not in (0,128):raise C.WinError(C.get_last_error())
        try:yield
        finally:K.ReleaseMutex(handle)
    finally:K.CloseHandle(handle)

@contextlib.contextmanager
def acceptance_session():
    """Cover gaps between primary stages without holding a mutex a child needs."""
    with acceptance_requested():
        with _artist_turn():pass  # Drain only an active artist, even inside a reserved cook.
        yield

@contextlib.contextmanager
def reserve(kind,timeout=1800,*,three_action_compile=False):
    priority=kind in ('cook','build') and not three_action_compile
    with acceptance_requested() if priority else contextlib.nullcontext():
        while True:
            with _reserve(kind,timeout,three_action_compile):
                with _artist_turn() if kind=='blender' else contextlib.nullcontext():
                    if kind=='blender' and acceptance_pending():
                        continue  # A primary request arrived while acquiring the artist turn.
                    yield
                    return

@contextlib.contextmanager
def _reserve(kind,timeout,three_action_compile):
    if three_action_compile and kind!='build':raise ValueError('Only bounded compilation may share capacity')
    handle=K.CreateMutexW(None,False,r'Local\WayfarerHeavyWork290')
    if not handle:raise C.WinError(C.get_last_error())
    secondary=K.CreateMutexW(None,False,r'Local\WayfarerSpareCompile290')
    if not secondary:
        K.CloseHandle(handle);raise C.WinError(C.get_last_error())
    owned=False
    spare=False
    try:
        end=time.monotonic()+timeout
        while True:
            if kind=='blender' and acceptance_pending():
                if timeout==0:raise TimeoutError('blender deferred by primary acceptance')
                started=time.monotonic()
                time.sleep(.15)
                end+=time.monotonic()-started
                continue
            # While a spare compiler is active, fresh batches yield even if the render finished.
            avail=K.WaitForSingleObject(secondary,0)
            if avail not in (0,128,258):raise C.WinError(C.get_last_error())
            if avail in (0,128):K.ReleaseMutex(secondary)
            wait=K.WaitForSingleObject(handle,0) if avail!=258 else 258
            if wait in (0,128):
                owned=True
                ram,commit=sample()
                if admit(kind,ram,commit) and not (kind=='blender' and acceptance_pending()):break
                K.ReleaseMutex(handle);owned=False
            elif wait!=258:raise C.WinError(C.get_last_error())
            elif three_action_compile and avail!=258 and bounded_blender_running():
                ram,commit=sample()
                if ram>=40*GIB and commit>=48*GIB and K.WaitForSingleObject(secondary,0) in (0,128):
                    spare=True
                    if bounded_blender_running():break
                    K.ReleaseMutex(secondary);spare=False
            if time.monotonic()>=end:raise TimeoutError(f'{kind} deferred by CPU-work lane or RAM/commit headroom')
            time.sleep(min(1,max(0,end-time.monotonic())))
        yield
    finally:
        if owned:K.ReleaseMutex(handle)
        if spare:K.ReleaseMutex(secondary)
        K.CloseHandle(secondary)
        K.CloseHandle(handle)

def limit_texture_tree():
    from ctypes import wintypes as T
    class Basic(C.Structure):
        _fields_=[('user',C.c_longlong),('job',C.c_longlong),('flags',T.DWORD),('min',C.c_size_t),('max',C.c_size_t),('n',T.DWORD),('affinity',C.c_size_t),('priority',T.DWORD),('sched',T.DWORD)]
    class Extended(C.Structure):
        _fields_=[('basic',Basic),('io',C.c_ulonglong*6),('process',C.c_size_t),('job',C.c_size_t),('peak',C.c_size_t),('peakJob',C.c_size_t)]
    K.CreateJobObjectW.argtypes=[C.c_void_p,T.LPCWSTR];K.CreateJobObjectW.restype=T.HANDLE
    K.SetInformationJobObject.argtypes=[T.HANDLE,C.c_int,C.c_void_p,T.DWORD]
    K.AssignProcessToJobObject.argtypes=[T.HANDLE,T.HANDLE]
    handle=K.CreateJobObjectW(None,'Local\\WayfarerTexture290-'+str(os.getpid()))
    limits=Extended();limits.basic.flags=0x200;limits.job=NEED['texture']*GIB
    if not handle or not K.SetInformationJobObject(handle,9,C.byref(limits),C.sizeof(limits)) or not K.AssignProcessToJobObject(handle,T.HANDLE(-1)):
        raise C.WinError(C.get_last_error())
    return handle

def check_ubt_trace_access(args):
    """UE 5.8 enumerates old Trace.uba files before entering its exception handler."""
    names={Path(arg).name.lower() for arg in args}
    launches_ubt='unrealbuildtool.dll' in names or {'automationtool.dll','buildcookrun','-build'}<=names
    if not launches_ubt:
        return
    folder=C.create_unicode_buffer(260)
    result=C.windll.shell32.SHGetFolderPathW(None,0x1c,None,0,folder)  # LocalApplicationData
    if result or not folder.value:
        raise OSError('Cannot resolve the Windows local UnrealBuildTool trace directory')
    trace_dir=Path(folder.value)/'UnrealBuildTool'
    try:
        entries=os.scandir(trace_dir)
    except FileNotFoundError:
        entries=os.scandir(trace_dir.parent)
    with entries:
        next(entries,None)

def run(kind,args):
    env=os.environ.copy()
    # Only this background worker and its descendants inherit the error mode.
    # CREATE_NO_WINDOW alone does not suppress a CLR crash dialog.
    previous=K.GetErrorMode()
    K.SetErrorMode(previous|0x8003)
    try:
        try:
            check_ubt_trace_access(args)
        except OSError as exc:
            print(f'Build preflight failed; dotnet was not started: {exc}',file=sys.stderr)
            return 1
        return run_reserved(kind,args,env)
    finally:
        K.SetErrorMode(previous)

def run_reserved(kind,args,env):
    with reserve(kind):
        handle=None
        if kind=='texture':
            handle=limit_texture_tree()
            env['WAYFARER_TEXTURE_JOB']='Local\\WayfarerTexture290-'+str(os.getpid())
            for var in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):env[var]='1'
        try:return subprocess.run(args,creationflags=subprocess.CREATE_NO_WINDOW,env=env,
                                  stdout=sys.stdout,stderr=sys.stderr,stdin=subprocess.DEVNULL).returncode
        finally:
            if handle:K.CloseHandle(handle)

if __name__=='__main__':
    if sys.argv[1]=='try':
        with reserve(sys.argv[2],timeout=0):print('admitted',sys.argv[2])
    elif sys.argv[1]=='sample':print(json.dumps(dict(zip(('physicalAvailable','commitAvailable'),sample()))))
    elif sys.argv[1]=='run' and sys.argv[2] in NEED:sys.exit(run(sys.argv[2],sys.argv[3:]))
    else:raise SystemExit('sample | try <kind> | run <kind> <command> [args]')
