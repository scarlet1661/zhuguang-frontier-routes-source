"""One isolated P27 mesh. Resume only the recorded launch that never started."""
import hashlib,importlib.util,json,os,sys
from pathlib import Path
L=Path(__file__).resolve().parents[2];T=Path(__file__).parent;E=L/'Automation/Evidence/Liner528';H=L/'Automation/Work/Release382Assets'
P=L.parent/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1/candidate-p27-side-liner';out=E/'native'
sys.dont_write_bytecode=True;sys.path.insert(0,str(L/'Tools'));from Workflow.resource_budget import reserve
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_bytes())
def write(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())
assert read(E/'cpu-review.json')['passed']
spec=importlib.util.spec_from_file_location('guard528',L/'Tools/World279/native.py');g0=importlib.util.module_from_spec(spec);spec.loader.exec_module(g0)
executable=g0.base.ENGINE/'Binaries/Win64/UnrealEditor-Cmd.exe'
if not executable.is_file():
 raise SystemExit('Unreal binary missing; import not started. Restore the registered UE5.8 installation before resuming: '+str(executable))
resume='--resume-unstarted' in sys.argv
if resume:
 assert read(out/'launch-failure.json')['noProcessStarted']
 assert out.exists() and (out/'create.log').stat().st_size==0 and not (H/'Content/Wayfarer/Inspection527/C03StarboardLiner').exists()
 assert not (out/'create-safety.json').exists()
else:assert not out.exists()
sys.path.insert(0,str(L/'Tools/Joints522'));from check import mesh,K
_,g,vs,ts=mesh(P/'fbx/SM_C03_StarboardLiner.fbx');ns=K.value(g.one('LayerElementNormal').one('Normals').props[0]).reshape(-1,3);ni=K.value(g.one('LayerElementNormal').one('NormalsIndex').props[0])
write(E/'expected-native.json',dict(triangles=ts.tolist(),triangleNormalsUE=(ns[ni]*[1,-1,1]).reshape(-1,3,3).tolist(),bounds=[vs.min(0).tolist(),vs.max(0).tolist()]))
# Reuse exact tested importer + nearest actual-corner comparison; explicit changes only.
source=(L/'Tools/Joints522/native_assets.py').read_text('utf-8')
for a,b in [('WF522','WF528'),('candidate-p24-cockpit-joints','candidate-p27-side-liner'),('Inspection522/C03Joints','Inspection527/C03StarboardLiner'),('SM_C03_CockpitClosure','SM_C03_StarboardLiner'),('==233','==38'),('range(233)','range(38)')]:source=source.replace(a,b)
# The material lookup remains the accepted P23/P24 private material, not a new path.
source=source.replace('/Game/Wayfarer/Inspection519/C03Closure/Meshes/SM_C03_StarboardLiner','/Game/Wayfarer/Inspection519/C03Closure/Meshes/SM_C03_CockpitClosure')
script=out/'native_assets.py';script.parent.mkdir(parents=True,exist_ok=resume)
if resume:assert script.read_bytes()==source.encode()
else:script.write_bytes(source.encode())
g0.idle(H)
refs=list(read(L/'Automation/Evidence/Cockpit517/native/assets.json')['assets'])+['Content/Wayfarer/Inspection519/C03Closure/Meshes/SM_C03_CockpitClosure.uasset']
protected={str(root/n):sha(root/n) for root in (L,H) for n in refs};protected[str(L/'Content/Vessels/C03/bindings.json')]=sha(L/'Content/Vessels/C03/bindings.json')
if resume:assert read(out/'protected.json')==protected
else:write(out/'protected.json',protected)
env=dict(os.environ,WF528_LAB=str(L),WF528_OUT=str(out),WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
for phase in ('create','reload'):
 env['WF528_PHASE']=phase
 args=[str(executable),str(H/'HostProject.uproject'),'-run=pythonscript','-script='+str(script),*g0.FLAGS]
 with reserve('texture',timeout=60):code=g0.hidden(args,H,env,phase,out)
 assert code==0 and read(out/(phase+'.json'))['passed'],phase
assert all(sha(p)==h for p,h in protected.items())
assets={p.relative_to(H).as_posix():sha(p) for p in (H/'Content/Wayfarer/Inspection527/C03StarboardLiner').rglob('*.uasset')};assert len(assets)==1
write(out/'assets.json',dict(passed=True,assets=assets,protectedUnchanged=True,unrealVerified=True,installed=False,gpuVerified=False))
print('P27 isolated native import/reopen passed: 38 triangles, source normals, two UVs, private material, no collision.')
