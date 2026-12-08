"""Apply the accepted single-line sheath proposal in isolation and reopen."""
import hashlib,importlib.util,json,os,sys
from pathlib import Path
L=Path(__file__).resolve().parents[2];H=L/'Automation/Work/Release382Assets';E=L/'Automation/Evidence/Quantum542'
P=L.parent/'Starship-Interior/artifacts/gameplay-art/ART-FLIGHT-03-quantum-boundary-v1/candidate-soft-edge-p1'
sys.dont_write_bytecode=True;sys.path.insert(0,str(L/'Tools'));from Workflow.resource_budget import reserve
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_bytes())
def write(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())
def main():
    assert read(L/'Automation/Evidence/Review541/source-review.json')['sourceScopePassed']
    assert sha(P/'SHA256SUMS.txt')=='8ec3ef77cddae493dc74d5a4e51d53701ae467b2cd492d228c4835bae5663f2e'
    assert not (E/'native/sources.json').exists()
    spec=importlib.util.spec_from_file_location('guard542',L/'Tools/World279/native.py');g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g);g.idle(H)
    refs=['Content/Flight237/Materials/M_FX_Sheath.uasset','Content/Flight237/Textures/T_FX_SheathFlow.uasset']
    original=read(L/'Automation/Evidence/Quantum537/native/assets.json')['assets'];assert all(sha(L/n)==s for n,s in original.items())
    assert all(not (H/n).exists() for n in refs)
    rows=[dict(path=n,sha256=sha(L/n)) for n in refs];write(E/'native/sources.json',rows);made={}
    try:
        for row in rows:
            p=H/row['path'];p.parent.mkdir(exist_ok=True,parents=True);p.write_bytes((L/row['path']).read_bytes());made[row['path']]=row['sha256']
        for phase in ('create','reopen'):
            env=dict(os.environ,WF542_LAB=str(L),WF542_PHASE=phase,WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
            args=[str(g.base.ENGINE/'Binaries/Win64/UnrealEditor-Cmd.exe'),str(H/'HostProject.uproject'),'-run=pythonscript','-script='+str(Path(__file__).with_name('native_material.py')),*g.FLAGS]
            with reserve('texture',timeout=60):code=g.hidden(args,H,env,phase,E/'native')
            made[refs[0]]=sha(H/refs[0]);assert code==0 and read(E/f'native/{phase}.json')['passed']
        p=E/'candidate'/refs[0];p.parent.mkdir(exist_ok=True,parents=True);p.write_bytes((H/refs[0]).read_bytes())
        write(E/'native/assets.json',dict(passed=True,importedAndReopened=True,onlySheathEdgeWeightChanged=True,assets={refs[0]:sha(p)}))
    finally:
        assert all(sha(L/n)==s for n,s in original.items())
        for n,digest in made.items():
            p=H/n;assert p.resolve().is_relative_to(H.resolve()) and sha(p)==digest;p.unlink()
        write(E/'native/protection.json',dict(mainMaterialsUnchanged=True,temporaryCopiesRemoved=True,personalSaveAccessed=False))
    print('Sheath edge proposal compiled and reopened in isolation.')
if __name__=='__main__':main()
