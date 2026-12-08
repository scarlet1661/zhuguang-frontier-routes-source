"""Overlay B2 at the 14 existing visual asset paths in a disposable MAIN741 client."""
import json
import os
from pathlib import Path
import re
import shutil
import sys


LAB = Path(__file__).resolve().parents[2]
OUT = LAB/'Automation/Evidence/PumpFlanges742'
BASE = OUT.parent/'PumpShoulder741/normal'
sys.path[:0] = [str(LAB/'Tools/UI298'),str(LAB/'Tools/RockStation613'),str(LAB/'Tools')]
import release
from candidate_review import game, observe_stop_request
from Workflow.resource_budget import reserve


def dependencies(materials):
    todo=['/Game/Wayfarer/Materials/Instances/MI_'+s for s in sorted(materials)]
    checked={}
    while todo:
        name=todo.pop()
        rel=Path('Content')/(name[6:]+'.uasset')
        if rel in checked:
            continue
        p=LAB/rel
        if not p.is_file():
            assert p.with_suffix('').is_dir(),str(p)
            continue
        checked[rel]=game.digest(p)
        todo.extend(v.decode() for v in set(re.findall(rb'/Game/[A-Za-z0-9_/-]+',p.read_bytes())) if v.decode()!=name)
    return checked


def editor(phase):
    label=phase
    i=1
    while (OUT/(label+'.log')).exists():
        i+=1
        label=f'{phase}-r{i}'
    receipt=OUT/(phase+'.json')
    assert not receipt.exists()
    args=[str(game.engine/'UnrealEditor-Cmd.exe'),game.project,'-run=pythonscript',
          '-script='+str(Path(__file__).with_name('native.py').resolve()),*game.guard.FLAGS]
    env=dict(os.environ,WF_B2_LAB=str(LAB),WF_B2_PHASE=phase,WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
    with reserve('texture'):
        game.run_tool(args,game.host,label,OUT,env)
    if not receipt.exists():
        raise RuntimeError(f'B2 {phase} did not produce its receipt; see {label}.log')


def prepare():
    parts=game.read(OUT/'geometry.json')['parts']
    drawing=LAB/'Automation/Evidence/C02FlangeStudy/b-refined/b1-b2-detail.png'
    assert game.digest(drawing)==game.read(drawing.parent/'references.json')['images'][0]['sha256']
    for row in parts.values():
        for lod in row['lods']:
            assert game.digest(OUT/'fbx'/lod['file'])==lod['sha256']
    names=['/Game/Wayfarer/Meshes/batch_009_'+k for k in parts]
    rels=[Path('Content')/(s[6:]+'.uasset') for s in names]
    hashes={p:game.digest(LAB/p) for p in rels}
    deps=dependencies({s for row in parts.values() for s in row['slots']})
    def as_json(files):
        return {r.as_posix():v for r,v in files.items()}
    inputs=dict(geometry=game.digest(OUT/'geometry.json'),model=game.digest(Path(__file__).with_name('model.py')),
                native=game.digest(Path(__file__).with_name('native.py')),bindings=as_json(hashes),materials=as_json(deps))
    ready=OUT/'native-ready.json'
    if ready.exists():
        verified=game.read(ready)
        assert verified['inputs']==inputs and game.read(OUT/'import.json')==game.read(OUT/'reopen.json')
        assert all(game.digest(OUT/'native'/r)==v for r,v in verified['products'].items())
        if (OUT/'bundle/files.json').exists():
            return
    game.guard.idle(game.host)
    missing_deps=[]
    detached={}
    staged=[]
    refs=[game.host/'Content/Wayfarer/Inspection742Ref'/r.name for r in rels]
    assert not any(p.exists() for p in refs)
    try:
        for r,checksum in deps.items():
            dest=game.host/r
            if not dest.exists():
                dest.parent.mkdir(parents=True,exist_ok=True)
                shutil.copy2(LAB/r,dest)
                missing_deps.append((dest,checksum))
            assert game.digest(dest)==checksum
        for r in rels:
            dest=game.host/r
            hold=OUT/'host-hold'/r.name
            assert not hold.exists()
            if dest.exists():
                assert game.digest(dest)==hashes[r]
                hold.parent.mkdir(exist_ok=True)
                os.replace(dest,hold)
                detached[dest]=hold
            dest.parent.mkdir(exist_ok=True,parents=True)
            staged.append(dest)
            if ready.exists():
                shutil.copy2(OUT/'native'/r,dest)
            else:
                shutil.copy2(LAB/r,dest)
        if not ready.exists():
            stock=OUT/'stock.json'
            if not stock.exists():
                editor('stock')
            elif any(v['simple'] for v in game.read(stock).values()):
                # Recreate the isolated reference copies if a prior import stopped.
                archive=OUT/'prior-stock.json'
                os.replace(stock,archive)
                editor('stock')
                assert game.read(archive)==game.read(stock)
            for r in rels:
                dest=game.host/r
                assert game.digest(dest)==hashes[r]
                dest.unlink()
            imported=OUT/'import.json'
            if not imported.exists():
                editor('import')
            else:
                # Reopen a successfully archived import after an interrupted cook.
                for r in rels:
                    shutil.copy2(OUT/'native'/r,game.host/r)
            for r in rels:
                dst=OUT/'native'/r
                dst.parent.mkdir(parents=True,exist_ok=True)
                shutil.copy2(game.host/r,dst)
            if not (OUT/'reopen.json').exists():
                editor('reopen')
            assert game.read(imported)==game.read(OUT/'reopen.json')
            game.write(ready,dict(inputs=inputs,products=as_json({r:game.digest(OUT/'native'/r) for r in rels})))
        game.write(OUT/'asset.json',dict(asset=names[0],cookSinglePackageNoRefs=True))
        game.bundle(OUT,Path(names[0][6:]),'PumpFlanges742Cook',assets_only=True,
                    extra_assets=names[1:],container_name='zzzzPumpFlanges742_42_P')
    finally:
        for dest in staged:
            assert dest.resolve().is_relative_to((game.host/'Content/Wayfarer/Meshes').resolve())
            if dest in detached:
                os.replace(detached[dest],dest)
            else:
                dest.unlink(missing_ok=True)
        for r in refs:
            assert r.resolve().is_relative_to((game.host/'Content/Wayfarer/Inspection742Ref').resolve())
            r.unlink(missing_ok=True)
        for dest,checksum in missing_deps:
            assert dest.resolve().is_relative_to((game.host/'Content').resolve()) and game.digest(dest)==checksum
            dest.unlink()
        assert all(game.digest(LAB/r)==v for r,v in {**hashes,**deps}.items())
        assert all(game.digest(p)==hashes[p.relative_to(game.host)] for p in detached)
        game.write(OUT/'host-restored.json',dict(canonicalUnchanged=True,originals=as_json(hashes),
                   originallyInHost=[str(r.relative_to(game.host)) for r in detached],personalSaveAccessed=False))


def capture(height):
    folder=OUT/'shipping'/str(height)
    shots=['pump-ready.png','pump-withdraw.png']
    old=BASE/'shipping'/str(height)
    if not (folder/'captures.json').exists():
        game.capture('PumpCore737',folder=folder,bundle_dir=OUT/'bundle',height=height,
                     seed=old/'crew-seed.json',base_version=741,fixed_step=True,expected_images=shots)
    actual=game.read(folder/'captures.json')
    original=game.read(old/'captures.json')
    assert actual['images'].keys()==original['images'].keys() and actual['clientSha256']==original['clientSha256']
    assert actual['samples']==original['samples'] and game.digest(folder/'crew-seed.json')==game.digest(old/'crew-seed.json')


if __name__=='__main__':
    observe_stop_request()
    for arg in sys.argv[1:]:
        if arg=='prepare':
            prepare()
        elif arg in ('720','1080'):
            capture(int(arg))
        else:
            raise ValueError(arg)
