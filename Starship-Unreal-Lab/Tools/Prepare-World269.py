"""Fixed MAIN269 native physics in the retained full-game CPU host."""
from pathlib import Path
import json,shutil,hashlib
LAB=Path(__file__).resolve().parents[1];E=LAB/'Automation/Evidence/World269-20261031'
KIT=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-WORLD-02-near-stations-v1/staging-p1'
def read(p):return json.loads(p.read_text('utf-8-sig'))
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def guard():assert {p.relative_to(KIT).as_posix():sha(p) for p in KIT.rglob('*') if p.is_file()}==read(E/'package-before.json')
def setup(host,ev):
    guard();assert read(E/'native-independent.json')['passed']
    native=read(E/'native-run.json');assert native['state']=='completed' and native['pid'] is None and native['productionUnchanged']
    for rel,h in read(Path(native['evidence'])/'assets.json').items():
        assert Path(rel).as_posix().startswith('Content/World269/') and sha(Path(native['host'])/rel)==h
        dst=host/rel;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(Path(native['host'])/rel,dst)
    plan=read(KIT/'data/assembly.json');plan['collisions']={s:read(KIT/f'data/collision_{s}.json')['proposals'] for s in ('meadow','relay')}
    (host/'SourceData/world269-plan.json').write_text(json.dumps(plan,ensure_ascii=False),'utf-8')
    for name in ('cargo-unity-oracle.json','runtime-cargo-bindings.json'):
        shutil.copy2(LAB/'SourceData'/name,host/'SourceData'/name)
    src=host/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private'
    for p in (LAB/'Tools/World269').glob('WayfarerWorld269AuditCommandlet.*'):
        if (src/p.name).exists():shutil.copy2(src/p.name,ev/('previous-'+p.name))
        shutil.copy2(p,src/p.name)
    cs=src.parent/'WayfarerRuntime.Build.cs';t=cs.read_text('utf-8-sig');old='if (Target.bBuildEditor) PrivateDependencyModuleNames.Add("UnrealEd");';assert t.count(old)==1
    cs.write_text(t.replace(old,'if (Target.bBuildEditor) PrivateDependencyModuleNames.AddRange(new[]{"UnrealEd","AssetTools","TargetPlatform"});'),'utf-8')
    (host/'world269-marker.json').write_text(json.dumps(dict(task='MAIN269',manifest=sha(KIT/'SHA256SUMS.txt'))),'utf-8')
