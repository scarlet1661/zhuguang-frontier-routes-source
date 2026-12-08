"""Read two native wall meshes/materials in the existing isolated host; no asset save."""
from pathlib import Path
import hashlib
import importlib.util
import json
import os
import re
import sys

sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2]
H=L/'Automation/Work/Release382Assets'
E=L/'Automation/Evidence/Cabin605'
O=E/'native-r2'
read=lambda p:json.loads(Path(p).read_bytes())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def write(p,v):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_bytes(json.dumps(v,ensure_ascii=False,indent=2).encode('utf-8'))
def module(name,p):
    spec=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def main():
    assert not (O/'read.json').exists(), 'Reuse existing native read instead of rerunning.'
    guard=module('cabin605_guard',L/'Tools/World279/native.py')
    guard.idle(H)
    c=read(L/'Docs/ArtContracts/ART-K01-04-cockpit-structure-main604.json')
    rows=[dict(id=r['id'],asset=r['nativeAsset'],native=r['native']) for r in c['sourceParts'] if r['id'] in ('part_00122','part_02243')]
    assert len(rows)==2 and all(sha(r['native']['path'])==r['native']['sha256'] for r in rows)
    deps={};queue=[r['asset'] for r in rows]
    while queue:
        asset=queue.pop();rel='Content/'+asset.removeprefix('/Game/')+'.uasset'
        if rel in deps:
            continue
        p=L/rel
        if not p.is_file():
            assert p.with_suffix('').is_dir(),rel
            continue
        deps[rel]=sha(p)
        queue.extend(s.decode() for s in set(re.findall(rb'/Game/[A-Za-z0-9_/-]+',p.read_bytes())) if s.decode()!=asset)
    for rel,digest in deps.items():
        if (H/rel).exists():
            assert sha(H/rel)==digest, 'Isolated dependency differs: '+rel
    write(E/'inputs.json',dict(parts=rows,dependencies=deps,scope='Native wall normals and material graph read only. No new art acceptance.'))
    made=[]
    try:
        for rel in deps:
            p=H/rel
            if not p.exists():
                p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((L/rel).read_bytes());made.append(rel)
        args=[str(guard.base.ENGINE/'Binaries/Win64/UnrealEditor-Cmd.exe'),str(H/'HostProject.uproject'),
              '-run=pythonscript','-script='+str(Path(__file__).with_name('native_read.py')),*guard.FLAGS]
        env=dict(os.environ,WF605_LAB=str(L),WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
        sys.path.insert(0,str(L/'Tools/Workflow'))
        from resource_budget import reserve
        with reserve('texture',timeout=60):
            code=guard.hidden(args,H,env,'read',O)
        assert code==0 and read(O/'read.json')['readCompleted'], 'Native read failed; see log'
    finally:
        assert all(sha(L/rel)==digest and sha(H/rel)==digest for rel,digest in deps.items())
        for rel in made:
            p=H/rel
            assert p.resolve().is_relative_to(H.resolve()) and sha(p)==deps[rel]
            p.unlink()
        write(E/'protection.json',dict(productionUnchanged=True,isolatedAssetsUnchanged=True,
              temporaryCopiesRemoved=len(made),personalSaveAccessed=False))
    print('Two wall meshes/material chains read natively; no GPU or asset changes.')

if __name__=='__main__':main()
