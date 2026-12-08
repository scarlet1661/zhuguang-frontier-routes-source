"""Fixed read-only current station map probe in the existing CPU host."""
from pathlib import Path
import hashlib,json,shutil
LAB=Path(__file__).resolve().parents[1]; ROOT=LAB.parent
KIT=ROOT/'Starship-Interior/artifacts/gameplay-art/ART-WORLD-02-near-stations-v1/staging-p0'
E=LAB/'Automation/Evidence/World262-20261031'
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def guard():
    assert {p.relative_to(KIT).as_posix():sha(p) for p in KIT.rglob('*') if p.is_file()}==json.loads((E/'package-after.json').read_text('utf-8-sig'))
def setup(host,evidence):
    guard()
    src=host/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private'
    for p in (LAB/'Tools/World262').glob('WayfarerWorld262AuditCommandlet.*'):
        if (src/p.name).exists():shutil.copy2(src/p.name,evidence/('previous-'+p.name))
        shutil.copy2(p,src/p.name)
    # Earlier tool-only commandlets require their editor libraries on a reused host.
    cs=src.parent/'WayfarerRuntime.Build.cs';t=cs.read_text('utf-8-sig')
    old='if (Target.bBuildEditor) PrivateDependencyModuleNames.Add("UnrealEd");'
    assert t.count(old)==1
    cs.write_text(t.replace(old,'if (Target.bBuildEditor) PrivateDependencyModuleNames.AddRange(new[]{"UnrealEd","AssetTools","TargetPlatform"});'),encoding='utf-8')
    (host/'world262-marker.json').write_text(json.dumps(dict(task='MAIN262',frozen=sha(KIT/'SHA256SUMS.txt'))),encoding='utf-8')
    print('MAIN262 fixed installed-map/flight/camera CPU probe; no new assets or user saves.',flush=True)
