import hashlib,importlib.util,json,os,re,sys
from pathlib import Path
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Greenhouse546';H=L/'Automation/Work/Release382Assets'
sys.dont_write_bytecode=True;sys.path.insert(0,str(L/'Tools'));from Workflow.resource_budget import reserve
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_bytes())
def write(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())
def main():
    assert not (E/'native').exists();r=read(E/'inputs.json')
    spec=importlib.util.spec_from_file_location('guard546',L/'Tools/World279/native.py');g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g);g.idle(H)
    dependencies={};queue=[r['material']['slot0'],'/Game/Wayfarer/Runtime/World/Meshes/batch_021_text_wpart_02322']
    partial=read(E/'partial-import.json')
    for part in r['parts']:
        name='Content/'+part['asset'].removeprefix('/Game/')+'.uasset';p=H/name
        if p.exists():assert partial['assets'].get(name)==sha(p),(name,'unknown existing candidate')
    while queue:
        asset=queue.pop();name='Content/'+asset.removeprefix('/Game/')+'.uasset'
        if name in dependencies:continue
        p=L/name
        if not p.is_file():assert p.with_suffix('').is_dir(),p;continue
        dependencies[name]=sha(p);queue.extend(v.decode() for v in set(re.findall(rb'/Game/[A-Za-z0-9_/-]+',p.read_bytes())) if v.decode()!=asset)
    assert dependencies['Content/'+r['material']['slot0'].removeprefix('/Game/')+'.uasset']==r['material']['sha256']
    for name,digest in dependencies.items():
        if (H/name).exists():assert sha(H/name)==digest
    write(E/'native/dependencies.json',dependencies);made=[]
    try:
        for name,digest in dependencies.items():
            p=H/name
            if not p.exists():p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((L/name).read_bytes());made.append(name)
        for phase in ('create','reload'):
            env=dict(os.environ,WF546_LAB=str(L),WF546_PHASE=phase,WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
            args=[str(g.base.ENGINE/'Binaries/Win64/UnrealEditor-Cmd.exe'),str(H/'HostProject.uproject'),'-run=pythonscript','-script='+str(Path(__file__).with_name('native_assets.py')),*g.FLAGS]
            with reserve('texture',timeout=60):code=g.hidden(args,H,env,phase,E/'native')
            assert code==0 and read(E/'native'/f'{phase}.json')['passed'],phase
        assets={p.relative_to(H).as_posix():sha(p) for p in (H/'Content/Wayfarer/Greenhouse546').glob('*.uasset')};assert len(assets)==4
        write(E/'native/assets.json',dict(passed=True,assets=assets,importedAndReopened=True,unrealVerified=True,gpuVerified=False,installed=False))
    finally:
        assert all(sha(L/n)==h for n,h in dependencies.items())
        for n in made:
            p=H/n;assert p.resolve().is_relative_to(H.resolve()) and sha(p)==dependencies[n];p.unlink()
        write(E/'native/protection.json',dict(mainUnchanged=True,temporaryCopiesRemoved=True,personalSaveAccessed=False))
    print('Four label meshes imported/reopened; no new materials or textures.')
if __name__=='__main__':main()
