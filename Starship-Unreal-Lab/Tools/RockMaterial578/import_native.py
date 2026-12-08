"""Run the existing guarded NullRHI host; preserve all production inputs."""
import argparse,hashlib,importlib.util,json,os,re,sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];H=L/'Automation/Work/Release382Assets';E=L/'Automation/Evidence/RockMaterial578'
sys.path.insert(0,str(L/'Tools'))
from Workflow.resource_budget import reserve
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
read=lambda p:json.loads(p.read_bytes())
def write(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(d,indent=2)+'\n').encode())
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--run',default='native-r1');ap.add_argument('--reload-only',action='store_true');ap.add_argument('--resume-textures',action='store_true');ap.add_argument('--resume-material',action='store_true');a=ap.parse_args()
    assert re.fullmatch(r'native-r[1-9][0-9]*',a.run)
    out=E/a.run;assert not out.exists();r=read(E/'native-input.json')
    assert r['passed'] and sha(Path(r['package'])/'SHA256SUMS.txt')==r['SHA256SUMS']
    target=H/'Content/World428/RockMaterial578'
    assert target.exists()==(a.reload_only or a.resume_textures or a.resume_material),'Never overwrite an earlier isolated import'
    if a.resume_textures:
        assert not a.reload_only and a.run=='native-r2'
        saved={p.relative_to(target).as_posix():sha(p) for p in target.rglob('*.uasset')}
        assert set(saved)=={'Textures/'+x['name']+'.uasset' for x in r['textures']}
        assert (E/'native-r1/protection.json').is_file()
        write(out/'reused-textures.json',dict(assets=saved,reason='r1 stopped on unnamed ComponentMask input; persisted textures are reused without reimport.'))
    if a.resume_material:
        assert not a.reload_only and not a.resume_textures and a.run=='native-r3'
        saved={p.relative_to(target).as_posix():sha(p) for p in target.rglob('*.uasset')}
        assert set(saved)=={'Textures/'+x['name']+'.uasset' for x in r['textures']}|{'Materials/M_W14_RockTwoScale.uasset','Materials/MI_W14_RockPhoto.uasset'}
        write(out/'reused-material.json',dict(assets=saved,reason='r2 graph saved; native Python readback must use get_editor_property for material flags. Continue with mesh.'))
    spec=importlib.util.spec_from_file_location('guard578',L/'Tools/World279/native.py');guard=importlib.util.module_from_spec(spec);spec.loader.exec_module(guard)
    guard.idle(H)
    dependencies={};queue=[r['sharedCut']]
    while queue:
        asset=queue.pop();rel='Content/'+asset.removeprefix('/Game/')+'.uasset'
        if rel in dependencies:continue
        p=L/rel
        if not p.is_file():assert p.with_suffix('').is_dir();continue
        dependencies[rel]=sha(p)
        queue.extend(x.decode() for x in set(re.findall(rb'/Game/[A-Za-z0-9_/-]+',p.read_bytes())) if x.decode()!=asset)
    for rel,digest in dependencies.items():assert not (H/rel).exists() or sha(H/rel)==digest
    baseline=read(E/'baseline.json')['installed'];assert sha(Path(baseline['path']))==baseline['sha256']
    made=[];write(out/'dependencies.json',dependencies)
    try:
        for rel in dependencies:
            p=H/rel
            if not p.exists():p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((L/rel).read_bytes());made.append(rel)
        for phase in (('reload',) if a.reload_only else ('create','reload')):
            env=dict(os.environ,WF561_LAB=str(L),WF561_PHASE=phase,WF561_RUN=a.run,WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
            args=[str(guard.base.ENGINE/'Binaries/Win64/UnrealEditor-Cmd.exe'),str(H/'HostProject.uproject'),'-run=pythonscript','-script='+str(Path(__file__).with_name('native.py')),*guard.FLAGS]
            with reserve('texture',timeout=60):code=guard.hidden(args,H,env,phase,out)
            assert code==0 and read(out/(phase+'.json'))['passed'],phase
        assets={p.relative_to(H).as_posix():sha(p) for p in target.rglob('*.uasset')};assert len(assets)==7,len(assets)
        write(out/'assets.json',dict(passed=True,assets=assets,importedAndReopened=True,unrealVerified=True,gpuVerified=False,installed=False,packageSHA256SUMS=r['SHA256SUMS']))
    finally:
        assert all(sha(L/rel)==digest for rel,digest in dependencies.items())
        assert sha(Path(baseline['path']))==baseline['sha256']
        for rel in made:
            p=H/rel;assert p.resolve().is_relative_to(H.resolve()) and not p.is_symlink() and sha(p)==dependencies[rel];p.unlink()
        write(out/'protection.json',dict(productionUnchanged=True,temporaryCopiesRemoved=len(made),personalSaveAccessed=False))
    print('Seven isolated assets imported and reopened; production unchanged.')
if __name__=='__main__':main()
