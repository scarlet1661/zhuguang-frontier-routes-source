"""One read-only NullRHI batch. Preserve original resources and existing receipts."""
import os
import sys
from pathlib import Path

sys.dont_write_bytecode=True
from diagnose import L,E,sha,read,write,ref,module


def main():
    H=L/'Automation/Work/Release382Assets'
    O=E/'drive-material-native'
    assert not O.exists(),'Inspect existing evidence instead of repeating the batch.'
    g=module('drive577guard',L/'Tools/World279/native.py')
    g.idle(H)
    copies=[]
    pins={}
    for pid in ('part_02511','part_02512'):
        rel='Content/Wayfarer/Meshes/batch_013_'+pid+'.uasset'
        pins[rel]=sha(L/rel)
        if (H/rel).exists():
            assert sha(H/rel)==pins[rel],rel
        else:copies.append(rel)
    O.mkdir()
    write(O/'inputs.json',dict(task='MAIN577-drive-material',meshPins=pins,
        readScript=ref(Path(__file__).with_name('read_drive_material.py')),
        reusedMaterial='mat_0238 already inspected; no repeated read of its graph.'))
    made=[]
    try:
        for rel in copies:
            p=H/rel;p.parent.mkdir(parents=True,exist_ok=True)
            p.write_bytes((L/rel).read_bytes());made.append(rel)
        args=[str(g.base.ENGINE/'Binaries/Win64/UnrealEditor-Cmd.exe'),str(H/'HostProject.uproject'),
            '-run=pythonscript','-script='+str(Path(__file__).with_name('read_drive_material.py')),*g.FLAGS]
        env=dict(os.environ,WF577_LAB=str(L),WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
        sys.path.insert(0,str(L/'Tools/Workflow'))
        from resource_budget import reserve
        with reserve('texture',timeout=60):code=g.hidden(args,H,env,'read',O)
        assert code==0 and (O/'read.json').exists(),'Read failed; retain original log.'
        result=read(O/'read.json')
        assert all(sha(L/p)==sha(H/p)==h for p,h in result['sourceHashes'].items())
    finally:
        for rel in made:
            p=(H/rel).resolve()
            assert p.is_relative_to((H/'Content').resolve())
            assert sha(p)==sha(L/rel)==pins[rel]
            p.unlink()
        write(O/'protection.json',dict(productionUnchanged=all(sha(L/p)==h for p,h in pins.items()),
            hostCopiesRemoved=made,personalSaveAccessed=False))
    print(dict(nativeRead=True,assetsSaved=False,report=str(O/'read.json')))


if __name__=='__main__':main()
