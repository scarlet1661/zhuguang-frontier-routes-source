import hashlib,importlib.util,json,os,sys
from pathlib import Path
L=Path(__file__).resolve().parents[2];H=L/'Automation/Work/Release382Assets';E=L/'Automation/Evidence/Identity550'
P=L.parent/'Starship-Interior/artifacts/gameplay-art/ART-K01-01-exterior-refinement-v1/candidate-identity-p0'
sys.dont_write_bytecode=True;sys.path.insert(0,str(L/'Tools'));from Workflow.resource_budget import reserve
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_bytes())
def write(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())
def main():
    assert read(E/'source-review.json')['passed'] and sha(P/'SHA256SUMS.txt')=='ea2624665c9dbf3347b934672fc1ff9b60ce123ccd3667f294110a8e7f823c12'
    assert not (E/'native/sources.json').exists()
    spec=importlib.util.spec_from_file_location('guard550',L/'Tools/World279/native.py');g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g);g.idle(H)
    name='Content/Exterior417/Textures/T_K01StarboardHullFore_BC.uasset';original='af6f1d73c6c1d1b4ee5e036be2f537fae82df3a2c72c401e22d9bcfa3101181e'
    assert sha(L/name)==original and not (H/name).exists()
    write(E/'native/sources.json',dict(path=name,sha256=original,sourcePNG=str(P/'textures/T_K01StarboardHullFore_BC.png')))
    dst=H/name;dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes((L/name).read_bytes());expected=original
    try:
        for phase in ('create','reload'):
            env=dict(os.environ,WF550_LAB=str(L),WF550_PHASE=phase,WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
            args=[str(g.base.ENGINE/'Binaries/Win64/UnrealEditor-Cmd.exe'),str(H/'HostProject.uproject'),'-run=pythonscript','-script='+str(Path(__file__).with_name('native_texture.py')),*g.FLAGS]
            with reserve('texture',timeout=60):code=g.hidden(args,H,env,phase,E/'native')
            expected=sha(dst);assert code==0 and read(E/f'native/{phase}.json')['passed']
        candidate=E/'candidate'/name;candidate.parent.mkdir(parents=True,exist_ok=True);candidate.write_bytes(dst.read_bytes())
        backup=E/'before'/name;backup.parent.mkdir(parents=True,exist_ok=True);backup.write_bytes((L/name).read_bytes())
        write(E/'native/assets.json',dict(passed=True,importedAndReopened=True,assets={name:expected},rollback=str(backup),installed=False,gpuVerified=False))
    finally:
        assert sha(L/name)==original
        assert dst.resolve().is_relative_to(H.resolve()) and sha(dst)==expected;dst.unlink()
        write(E/'native/protection.json',dict(mainTextureUnchanged=True,temporaryCopyRemoved=True,personalSaveAccessed=False))
    print('Private K01 BC imported and reopened; original settings and production asset preserved.')
if __name__=='__main__':main()
