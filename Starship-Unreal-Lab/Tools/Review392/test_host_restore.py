"""Targeted tests for the two host-lifecycle failures encountered in MAIN392."""
import json
import os
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from Trade293 import verify as host

def run():
    result={}
    with tempfile.TemporaryDirectory(prefix='wf392-copy-test-') as tmp:
        root=Path(tmp).resolve()
        assert root.parent==Path(tempfile.gettempdir()).resolve() and root.name.startswith('wf392-copy-test-')
        source=Path(tmp)/'backup.bin';destination=Path(tmp)/'host.bin'
        source.write_bytes(b'accepted baseline');destination.write_bytes(b'candidate')
        os.utime(source,ns=(1000000000000000000,1000000000000000000))
        stamp=source.stat().st_mtime_ns
        assert not host.write_if_changed(source,b'accepted baseline')
        assert source.stat().st_mtime_ns==stamp
        assert host.write_if_changed(destination,b'candidate two')
        assert destination.read_bytes()==b'candidate two'
        result['identicalSourceKeepsTimestamp']=True
        real_copy=host.shutil.copy2;calls=[]
        def held(*args,**kwargs):
            calls.append(1)
            if len(calls)<=2:
                exc=OSError('simulated mapped image');exc.winerror=1224;raise exc
            return real_copy(*args,**kwargs)
        with patch.object(host.shutil,'copy2',side_effect=held),patch.object(host.time,'sleep'):
            host.restore_binary(source,destination)
        assert len(calls)==3 and destination.read_bytes()==source.read_bytes()
        result['transientMappedImageRetried']=True
        exc=OSError('simulated permission denial');exc.winerror=5
        with patch.object(host.shutil,'copy2',side_effect=exc) as copy,patch.object(host.time,'sleep') as sleep:
            try:host.restore_binary(source,destination)
            except OSError as caught:assert caught is exc
            else:raise AssertionError('Permission error swallowed')
            assert copy.call_count==1 and sleep.call_count==0
        result['unrelatedErrorNotRetried']=True
        exc=OSError('simulated persistent sharing lock');exc.winerror=32
        with patch.object(host.shutil,'copy2',side_effect=exc) as copy,patch.object(host.time,'monotonic',side_effect=[0,16]):
            try:host.restore_binary(source,destination)
            except OSError as caught:assert caught is exc
            else:raise AssertionError('Persistent lock swallowed')
            assert copy.call_count==1 and source.read_bytes()==b'accepted baseline'
        result['persistentLockBoundedBackupIntact']=True
    out=Path(__file__).resolve().parents[2]/'Automation/Evidence/Review392/host-copy-tests.json'
    out.write_text(json.dumps(dict(passed=True,checks=result),indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result))

if __name__=='__main__':run()
