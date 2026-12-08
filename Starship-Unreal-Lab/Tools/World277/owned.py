"""Retain handles and creation times: a recycled PID is never an owned child."""
import ctypes
from ctypes import wintypes as W
K=ctypes.WinDLL('kernel32',use_last_error=True)
K.OpenProcess.argtypes=[W.DWORD,W.BOOL,W.DWORD];K.OpenProcess.restype=W.HANDLE
K.CloseHandle.argtypes=[W.HANDLE]
K.GetProcessTimes.argtypes=[W.HANDLE,*([ctypes.POINTER(W.FILETIME)]*4)]
K.GetExitCodeProcess.argtypes=[W.HANDLE,ctypes.POINTER(W.DWORD)]
K.TerminateProcess.argtypes=[W.HANDLE,W.UINT]
def started(h):
 t=[W.FILETIME() for _ in range(4)]
 assert K.GetProcessTimes(h,*[ctypes.byref(x) for x in t])
 return (t[0].dwHighDateTime<<32)|t[0].dwLowDateTime
def alive(h):
 x=W.DWORD();return bool(K.GetExitCodeProcess(h,ctypes.byref(x))) and x.value==259
class Owned:
 def __init__(self,pid):
  h=K.OpenProcess(0x1001,False,pid);assert h
  self.rows={pid:(h,started(h))};self.history=[pid]
 def active(self):return {pid:row for pid,row in self.rows.items() if alive(row[0])}
 def discover(self,metadata):
  active=self.active()
  for pid,row in metadata.items():
   parent=row['parent']
   if pid in active or parent not in active:continue
   h=K.OpenProcess(0x1001,False,pid)
   if not h:continue
   birth=started(h)
   # The parent must still be this exact retained process, and the child
   # must have been created after it. Never follow an exited PID.
   if alive(h) and alive(active[parent][0]) and birth>=active[parent][1]:
    if pid in self.rows:K.CloseHandle(self.rows[pid][0])
    self.rows[pid]=(h,birth);self.history.append(pid)
   else:K.CloseHandle(h)
 def stop(self):
  for h,_ in self.rows.values():
   if alive(h):K.TerminateProcess(h,9)
 def close(self):
  for h,_ in self.rows.values():K.CloseHandle(h)
