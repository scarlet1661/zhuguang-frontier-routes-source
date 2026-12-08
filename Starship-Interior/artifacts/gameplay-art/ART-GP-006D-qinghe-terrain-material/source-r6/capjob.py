# ART-GP-006D r5 (Claude): the job-object memory cap of gen_terrain_textures.py as a module for the r5 check scripts - same rule: the
# process caps itself (JOB_OBJECT_LIMIT_PROCESS_MEMORY) before allocating anything and exits 3 ('CAP_NOT_APPLIED') if the cap cannot be
# set, unless allow_uncapped; mem() returns the process peaks for the stats json read by run_textures_sequential.py.
import sys, os, ctypes
import ctypes.wintypes as wt
K32 = ctypes.windll.kernel32; K32.GetCurrentProcess.restype = wt.HANDLE; K32.CreateJobObjectW.restype = wt.HANDLE
K32.AssignProcessToJobObject.argtypes = [wt.HANDLE, wt.HANDLE]; K32.SetInformationJobObject.argtypes = [wt.HANDLE, ctypes.c_int, ctypes.c_void_p, wt.DWORD]
K32.K32GetProcessMemoryInfo.argtypes = [wt.HANDLE, ctypes.c_void_p, wt.DWORD]
class _PMC(ctypes.Structure):
    _fields_ = [("cb", wt.DWORD), ("PageFaultCount", wt.DWORD), ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t), ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPagedPoolUsage", ctypes.c_size_t), ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t), ("QuotaNonPagedPoolUsage", ctypes.c_size_t), ("PagefileUsage", ctypes.c_size_t),
                ("PeakPagefileUsage", ctypes.c_size_t), ("PrivateUsage", ctypes.c_size_t)]
class _BASIC(ctypes.Structure):
    _fields_ = [("PerProcessUserTimeLimit", ctypes.c_longlong), ("PerJobUserTimeLimit", ctypes.c_longlong), ("LimitFlags", wt.DWORD), ("MinimumWorkingSetSize", ctypes.c_size_t),
                ("MaximumWorkingSetSize", ctypes.c_size_t), ("ActiveProcessLimit", wt.DWORD), ("Affinity", ctypes.c_size_t), ("PriorityClass", wt.DWORD), ("SchedulingClass", wt.DWORD)]
class _IO(ctypes.Structure): _fields_ = [(k, ctypes.c_ulonglong) for k in ("R", "W", "O", "RT", "WT", "OT")]
class _EXT(ctypes.Structure): _fields_ = [("Basic", _BASIC), ("Io", _IO), ("ProcessMemoryLimit", ctypes.c_size_t), ("JobMemoryLimit", ctypes.c_size_t), ("PeakProcessMemoryUsed", ctypes.c_size_t), ("PeakJobMemoryUsed", ctypes.c_size_t)]
def mem():
    c = _PMC(); c.cb = ctypes.sizeof(c); K32.K32GetProcessMemoryInfo(K32.GetCurrentProcess(), ctypes.byref(c), c.cb)
    return {"peakWorkingSetMB": round(c.PeakWorkingSetSize / 2 ** 20, 1), "peakCommitMB": round(c.PeakPagefileUsage / 2 ** 20, 1), "privateNowMB": round(c.PrivateUsage / 2 ** 20, 1)}
def apply_cap(cap_gb, allow_uncapped=False):
    job = K32.CreateJobObjectW(None, None); e = _EXT(); e.Basic.LimitFlags = 0x100; e.ProcessMemoryLimit = int(cap_gb * 2 ** 30)
    ok = bool(K32.SetInformationJobObject(job, 9, ctypes.byref(e), ctypes.sizeof(e)) and K32.AssignProcessToJobObject(job, K32.GetCurrentProcess()))
    if os.environ.get("QH_SIMULATE_CAP_FAIL") == "1": ok = False
    if not ok and not allow_uncapped:
        sys.stderr.write("CAP_NOT_APPLIED: the job-object memory cap could not be set - refusing to run uncapped\n"); sys.exit(3)
    return ok
