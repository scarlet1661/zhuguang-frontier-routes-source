"""Read-only Windows GPU engine counters; no process control or GPU settings."""
import ctypes
import re
import time
from ctypes import wintypes as W

class ValueUnion(ctypes.Union):
    _fields_ = [('longValue', W.LONG), ('doubleValue', ctypes.c_double), ('largeValue', ctypes.c_longlong), ('stringValue', W.LPWSTR)]
class Value(ctypes.Structure):
    _anonymous_ = ('value',)
    _fields_ = [('status', W.DWORD), ('value', ValueUnion)]
class Item(ctypes.Structure):
    _fields_ = [('name', W.LPWSTR), ('value', Value)]

class GpuCounterDataUnavailable(RuntimeError):
    """PDH_CSTATUS_INVALID_DATA is unknown, never an idle-GPU sample."""


class GpuLoad:
    def __init__(self):
        self.api = ctypes.WinDLL('pdh'); self.query = W.HANDLE(); self.counter = W.HANDLE()
        self.api.PdhOpenQueryW.argtypes = [W.LPCWSTR, ctypes.c_size_t, ctypes.POINTER(W.HANDLE)]
        self.api.PdhAddEnglishCounterW.argtypes = [W.HANDLE, W.LPCWSTR, ctypes.c_size_t, ctypes.POINTER(W.HANDLE)]
        self.api.PdhCollectQueryData.argtypes = [W.HANDLE]
        self.api.PdhCloseQuery.argtypes = [W.HANDLE]
        self.api.PdhGetFormattedCounterArrayW.argtypes = [W.HANDLE,W.DWORD,ctypes.POINTER(W.DWORD),ctypes.POINTER(W.DWORD),ctypes.c_void_p]
        for n in ['PdhOpenQueryW','PdhAddEnglishCounterW','PdhCollectQueryData','PdhGetFormattedCounterArrayW','PdhCloseQuery']:
            getattr(self.api,n).restype=W.DWORD
        assert self.api.PdhOpenQueryW(None,0,ctypes.byref(self.query))==0, 'GPU query unavailable'
        try:
            assert self.api.PdhAddEnglishCounterW(self.query, r'\GPU Engine(*)\Utilization Percentage',0,ctypes.byref(self.counter))==0, 'GPU engine counter unavailable'
            assert self.api.PdhCollectQueryData(self.query)==0, 'GPU initial sample unavailable'
        except BaseException:
            self.close();raise
    def close(self):
        if self.query:
            self.api.PdhCloseQuery(self.query);self.query=None
    def sample(self, own_pid=None):
        # Process restarts can invalidate a wildcard snapshot. Recollect at most
        # twice (200 ms total); persistent/other errors still stop acceptance.
        for attempt in range(3):
            try:
                result = self._sample_once(own_pid)
                result['counterResamples'] = attempt
                if attempt:
                    result['counterResampleReason'] = 'PDH_CSTATUS_INVALID_DATA'
                return result
            except GpuCounterDataUnavailable:
                if attempt == 2:
                    raise
                time.sleep(.1)

    def _sample_once(self, own_pid=None):
        assert self.api.PdhCollectQueryData(self.query)==0, 'GPU sample unavailable'
        for _ in range(3):
            # MORE_DATA from a nonempty buffer does not guarantee a usable new
            # size. Start the documented NULL/zero sizing call again each time.
            size,count=W.DWORD(),W.DWORD()
            rc=self.api.PdhGetFormattedCounterArrayW(self.counter,0x200|0x8000,ctypes.byref(size),ctypes.byref(count),None)
            if rc==0xc0000bba:
                raise GpuCounterDataUnavailable('GPU array sizing returned PDH_CSTATUS_INVALID_DATA')
            assert rc in (0,0x800007d2), ('GPU array sizing failed',hex(rc))
            buf=ctypes.create_string_buffer(max(size.value,1))
            rc=self.api.PdhGetFormattedCounterArrayW(self.counter,0x200|0x8000,ctypes.byref(size),ctypes.byref(count),buf)
            if rc==0xc0000bba:
                raise GpuCounterDataUnavailable('GPU array read returned PDH_CSTATUS_INVALID_DATA')
            if rc!=0x800007d2:break
        assert rc==0, ('GPU array read failed',hex(rc))
        rows=ctypes.cast(buf,ctypes.POINTER(Item));groups={};external={};own={};valid=0
        for i in range(count.value):
            row=rows[i]
            if row.value.status not in (0,1):continue
            match=re.match(r'pid_(\d+)_(.*_engtype_(?:3d|compute.*))$',row.name,re.I)
            if not match:continue
            valid+=1;pid=int(match[1]);key=match[2];busy=max(0.,float(row.value.doubleValue))
            groups[key]=groups.get(key,0)+busy
            target=own if pid==own_pid else external
            target[key]=target.get(key,0)+busy
        assert valid, 'No valid 3D/compute GPU counters; cannot establish low load'
        peak=lambda x:round(min(100.,max(x.values(),default=0.)),3)
        return dict(totalBusyPercent=peak(groups),externalBusyPercent=peak(external),ownedBusyPercent=peak(own),validEngineCounters=valid)

if __name__=='__main__':
    import time,json
    reader=GpuLoad()
    try:
        for _ in range(5):
            time.sleep(1);print(json.dumps(reader.sample()),flush=True)
    finally:reader.close()
