"""Inspect the actual UFS assembly, not the loose project or staging journal."""
import os
import sys
from pathlib import Path

sys.dont_write_bytecode=True
try:
    from .diagnose import L,E,read,write,sha,ref,module
except ImportError:
    from diagnose import L,E,read,write,sha,ref,module


def inspect(root,out,expected_path):
    root=Path(root).resolve();out=Path(out)
    name='WayfarerCandidate/Content/Paks/WayfarerCandidate-Windows.pak'
    pak=root/name
    assert not out.exists(),'Retain and reuse the previous package check.'
    out.mkdir()
    target=out/'extracted'
    g=module('assembly577guard',L/'Tools/World279/native.py')
    args=[str(g.base.ENGINE/'Binaries/Win64/UnrealPak.exe'),str(pak),'-Extract',str(target),
        '-Filter=*Content/World428/Data/assembly.json','-unattended','-NoCrashDialog',
        '-notraceserver','-notracethreading','-traceautostart=0']
    assert g.hidden(args,L,dict(os.environ),'extract',out)==0
    files=[p for p in target.rglob('*') if p.is_file()]
    assert len(files)==1 and files[0].name=='assembly.json'
    actual=read(files[0]);expected=read(expected_path)
    missing=[p for p in expected['pieces'] if p not in actual['pieces']]
    unexpected=[p for p in actual['pieces'] if p not in expected['pieces']]
    result=dict(task='Packaged world assembly',extracted=True,passed=actual==expected,
        actual=ref(files[0]),expected=ref(expected_path),pak=ref(pak),
        actualInstances=actual['instances'],expectedInstances=expected['instances'],
        missing=missing,unexpected=unexpected,clientExecuted=False,gpuVerified=False,
        personalSaveAccessed=False,assetsModified=False)
    write(out/'review.json',result)
    return result


def check(revision):
    assert revision in ('r7','r8')
    s=read(E/f'normal-{revision}/static.json')
    root=Path(s['root']).resolve()
    assert root==(L/f'Builds/Wayfarer-Playable-577-{revision}/Windows').resolve()
    name='WayfarerCandidate/Content/Paks/WayfarerCandidate-Windows.pak'
    assert sha(root/name)==s['hashes'][name]
    result=inspect(root,E/f'packaged-assembly-{revision}',L/'Content/World428/Data/assembly.json')
    result['revision']=revision
    print({k:result[k] for k in ('revision','passed','actualInstances','expectedInstances','missing','unexpected')})


if __name__=='__main__':check(sys.argv[1])
