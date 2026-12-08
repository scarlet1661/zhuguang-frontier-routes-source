"""One ordinary client comparison for the diagnosed rock texture correction."""
import ast, copy, importlib, sys
from pathlib import Path
sys.dont_write_bytecode = True
from diagnose import L, E, read, write, sha, ref
sys.path.insert(0, str(L / 'Tools'))
from Workflow import plan
T = Path(__file__).parent
R = L / 'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private'
N = E / 'rock-band-fix/native-r1'
O = E / 'normal-r11'
assert not O.exists()
old = read(E / 'revision/native-r1/reload.json')['parts'][0]
new = read(N / 'reload.json')['parts'][0]
for key in ('sections', 'triangles', 'slots', 'noSimpleCollision', 'normalsImported', 'tangentsComputed'):
    assert old[key] == new[key], key
write(E / 'rock-band-fix/native-verification.json', dict(passed=True, native=ref(N/'assets.json'),
    reusedGeometry=ref(E/'revision/native-r1/reload.json'), geometryArraysIdentical=True,
    installed=False, gpuVerified=False))
assembly = read(L / 'Content/World428/Data/assembly.json')
updated = copy.deepcopy(assembly)
rows = [x for x in updated['pieces'] if x['id'] == 'belt_mine/foundation574/rock00']
assert len(rows) == 1 and 'Foundation574' in rows[0]['asset']
rows[0]['asset'] = '/Game/World428/Surface577BandFix/Meshes/SM_W14_MotherRock'
assert sum(a != b for a,b in zip(assembly['pieces'], updated['pieces'])) == 1
write(E/'rock-band-fix/assembly-candidate.json', updated)
changes = {}
def once(s, a, b):
    assert s.count(a) == 1, (a, s.count(a))
    return s.replace(a,b,1)
observer=(T/'observer.inl').read_text('utf8').replace('Map Surface577(', 'Map Surface577Band(').replace('/Game/World428/Surface577/Meshes/', '/Game/World428/Surface577BandFix/Meshes/')
observer=once(observer, '{"normalEntry",ActionsDone}', '{"rockBand",true},{"normalEntry",ActionsDone}')
changes[R/'WayfarerRockBand577Audit.inl']=observer.encode()
p=R/'WayfarerPackageAudit.cpp';s=p.read_text('utf8')
s=once(s, '#include "WayfarerSternSurface577Audit.inl"', '#include "WayfarerSternSurface577Audit.inl"\n#include "WayfarerRockBand577Audit.inl"')
anchor='    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerSternSurface577")))'
s=once(s,anchor,'    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerRockBand577"))){if(auto Result=Surface577Band(R,*Person)){PresentationMetrics=Result;Check(TEXT("ordinary corrected mother rock"),B(Result,"passed"));Finish(R);}return;}\n'+anchor)
changes[p]=s.encode()
assets=read(N/'assets.json')['assets'];assert len(assets)==4
normal_rel='Content/World428/Surface577R1/Textures/T_W14_RockFace_N.uasset'
normal_sha=read(E/'revision/native-r1/assets.json')['assets'][normal_rel]
assert sha(L/'Automation/Work/Release382Assets'/normal_rel)==normal_sha
dependencies=dict(assets, **{normal_rel:normal_sha})
write(E/'rock-band-fix/cook-assets.json', dict(passed=True, assets=dependencies))
p=L/'Tools/UI298/release.py';s=p.read_text('utf8')
stage='''    if version==577 and OUT.name=='normal-r11':
        surface=read(E/'Surface577/rock-band-fix/cook-assets.json')
        assert surface['passed'] and len(surface['assets'])==5
        for name,digest in surface['assets'].items():
            rel=Path(name);assert rel.parts[:2]==('Content','World428')
            src=LAB/'Automation/Work/Release382Assets'/rel;assert sha(src)==digest
            changes[HOST/rel]=src.read_bytes()
        changes[HOST/'Content/World428/Data/assembly.json']=(E/'Surface577/rock-band-fix/assembly-candidate.json').read_bytes()
'''
s=once(s, '    originals={f:f.read_bytes() if f.exists() else None for f in changes}', stage+'    originals={f:f.read_bytes() if f.exists() else None for f in changes}')
s=once(s, "packaged=inspect(root,OUT/'packaged-world',LAB/'Content/World428/Data/assembly.json')", "packaged=inspect(root,OUT/'packaged-world',E/'Surface577/rock-band-fix/assembly-candidate.json' if OUT.name=='normal-r11' else LAB/'Content/World428/Data/assembly.json')")
changes[p]=s.encode()
p=L/'Tools/Session370/capture.py';s=p.read_text('utf8')
s=once(s, "            if p.get('sternSurface'):", "            if p.get('rockBand'):\n                from Surface577.check_band_frames import metrics\n            elif p.get('sternSurface'):")
s=once(s, '        normal_roots = {', "        normal_roots = {\n            (LAB/'Automation/Evidence/Surface577/normal-r11').resolve(): (577, 'Surface577'),")
s=once(s, "        if normal_version==577 and Path(normal).name=='normal-r10':", "        if normal_version==577 and Path(normal).name=='normal-r11': expected_terminal='terminal-r11'\n        if normal_version==577 and Path(normal).name=='normal-r10':")
s=once(s, "    if normal is not None and version==577 and Path(normal).name=='normal-r10':", "    if normal is not None and version==577 and Path(normal).name=='normal-r11': revision='-r11'\n    if normal is not None and version==577 and Path(normal).name=='normal-r10':")
changes[p]=s.encode()
pins={'Automation/Work/Release382Assets/'+n:h for n,h in assets.items()}
pins['Automation/Evidence/Surface577/rock-band-fix/assembly-candidate.json']=sha(E/'rock-band-fix/assembly-candidate.json')
p=L/'Tools/Workflow/plan.py';s=p.read_text('utf8')
s=once(s, '    # MAIN577 r10:', '    # MAIN577 r11: diagnosed BC/roughness band removal, verified unchanged native geometry.\n    rock577='+repr({n.lower():h for n,h in pins.items()})+"\n    if path in rock577 and digest(LAB/str(name))==rock577[path]: return 'visual'\n    # MAIN577 r10:")
changes[p]=s.encode()
rows=[]
for p,data in changes.items():
    if p.suffix=='.py':ast.parse(data)
    backup=None
    if p.exists():
        backup=E/'release-r11-before'/p.relative_to(L);assert not backup.exists()
        backup.parent.mkdir(parents=True,exist_ok=True);backup.write_bytes(p.read_bytes())
    rows.append(dict(path=p.relative_to(L).as_posix(),beforeSHA256=sha(p) if p.exists() else None,backup=str(backup) if backup else None))
    p.write_bytes(data);rows[-1]['afterSHA256']=sha(p)
write(E/'rock-band-fix/integration.json',dict(files=rows,productionAssetsChanged=False,desktopInstalled=False))
check=(T/'check.py').read_text('utf8').replace('/Game/World428/Surface577/Meshes/', '/Game/World428/Surface577BandFix/Meshes/')
for name,data in [('check_band_frames.py',check),
 ('release_r11.py',(T/'release_r10.py').read_text('utf8').replace('normal-r10','normal-r11').replace('577-r10','577-r11').replace("prior=L/'Automation/Evidence/Surface577/normal-r8/installed.json'","prior=L/'Automation/Evidence/Surface577/normal-r10/installed.json'")),
 ('capture_r11.py',(T/'capture_r10.py').read_text('utf8').replace('normal-r10','normal-r11').replace('terminal-r10','terminal-r11').replace('check_stern_frames','check_band_frames').replace('WayfarerSternSurface577','WayfarerRockBand577'))]:
    p=T/name;assert not p.exists();ast.parse(data);p.write_bytes(data.encode())
importlib.reload(plan)
paths=list(pins)+[x['path'] for x in rows]+['Tools/Surface577/'+n for n in ('prepare_band_release.py','check_band_frames.py','release_r11.py','capture_r11.py','prepare_band_fix.py','rock_band_fix.py','native_band_fix.py','import_band_fix.py')]
q=plan.create(paths,task='MAIN577',publish=True,impacts=['visual'],surfaces=2,
 baseline='Automation/Evidence/Surface577/normal-r10/static.json',
 scope_review='One engineering removal of identified global sine bands from BC/roughness, same linear average albedo and identical N/AO/metallic. Reuse native-verified P2 mesh, protected faces, materials, self-shadow bias and collision. Two fixed before/after pairs per resolution. Capture 720 first; reject early if no clear gain, otherwise 1080. Ordinary route/native query is part of capture. No unrelated hull/economy/input or repeated accepted tests. Desktop/production assembly retained until visual gain accepted.')
assert not q['fullRegression'],[(p,plan.classify(p)) for p in paths if plan.classify(p)=='core']
O.mkdir();write(O/'acceptance-plan.json',q)
from check_band_frames import STATES
write(O/'capture-plan.json',[dict(height=h,state=s) for h in (720,1080) for s in STATES])
write(O/'workflow-tests.json',dict(passed=True,inputHashes=q['inputs'],pythonSyntaxPassed=True,nativeVerification=ref(E/'rock-band-fix/native-verification.json')))
print(q['requiredChecks'])
