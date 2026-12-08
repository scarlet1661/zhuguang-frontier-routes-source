"""Native import and reopen with existing ordinary-token hidden NullRHI guard."""
import os,sys,importlib.util
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
OUT=LAB/'Automation/Evidence/Vessel460/cockpit-native';HOST=LAB/'Automation/Work/Release382Assets'
P=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1/candidate-p3-cockpit-r1'
sys.path.insert(0,str(LAB/'Tools'))
from Session370.capture import read,write,sha
from Workflow.resource_budget import reserve
s=importlib.util.spec_from_file_location('guard452',LAB/'Tools/World279/native.py');g=importlib.util.module_from_spec(s);s.loader.exec_module(g)
g.idle(HOST)
prior=read(LAB/'Automation/Evidence/Vessel459/cockpit-registration.json')
assert prior['hashesPassed'] and sha(P/'SHA256SUMS.txt')==prior['sha256']
for item in read(P/'manifest.json')['fbx'].values():assert sha(P/item['fbx'])==item['sha256']
assert not OUT.exists(),'Preserve prior run; inspect evidence before resuming'
OUT.mkdir();(OUT/'roundtrip').mkdir()
manifest=read(P/'manifest.json')
materials={p.name:dict(path=str(p),sha256=sha(p)) for p in (HOST/'Content/Wayfarer/Materials').rglob('*.uasset')}
assert all(('M_Glass_TwoSided.uasset' if s=='M_Glass_TwoSided' else 'MI_'+s+'.uasset') in materials for s in sorted({s for item in manifest['fbx'].values() for s in item['slots']}))
for s in sorted({s for item in manifest['fbx'].values() for s in item['slots']}):
    p=Path(materials['M_Glass_TwoSided.uasset' if s=='M_Glass_TwoSided' else 'MI_'+s+'.uasset']['path'])
    assert sha(LAB/p.relative_to(HOST))==sha(p)
write(OUT/'prior-materials.json',materials)
assets=HOST/'Content/Wayfarer/Inspection460/C03Cockpit';assert not assets.exists()
write(OUT/'mutation-plan.json',dict(host=str(HOST),newAssetsOnly=str(assets),priorAssets=[],noExistingAssetsReplaced=True,
    authorManifestSHA=sha(P/'SHA256SUMS.txt'),productionUnchanged=True,savesAccessed=False))
env=dict(os.environ,WF460_LAB=str(LAB),WF460_OUT=str(OUT),PYTHONDONTWRITEBYTECODE='1',WAYFARER_COMMANDLET='1')
for phase in ('create','reload'):
    env['WF460_PHASE']=phase
    args=[str(g.base.ENGINE/'Binaries/Win64/UnrealEditor-Cmd.exe'),str(HOST/'HostProject.uproject'),'-run=pythonscript','-script='+str(HERE/'native_assets.py'),*g.FLAGS]
    with reserve('texture',timeout=120): code=g.hidden(args,HOST,env,phase,OUT)
    assert code==0 and read(OUT/(phase+'.json'))['passed'],phase
assert all(sha(Path(v['path']))==v['sha256'] for v in materials.values())
write(OUT/'assets.json',dict(passed=True,scope='1 repaired carriage inspection assets, no runtime actor, no physics collision or walkability',
    meshes={p.name:dict(path=str(p),sha256=sha(p)) for p in assets.glob('*.uasset')},installed=False,gpuVerified=False,
    materialDependenciesUnchanged=True,ordinaryHiddenNullRHI=True))
print('Imported and reopened 1 repaired carriage inspection meshes in isolated asset host.')
