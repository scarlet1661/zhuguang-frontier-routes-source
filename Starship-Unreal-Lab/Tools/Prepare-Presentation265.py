"""Fixed CPU-only device projection acceptance in the existing isolated host."""
from pathlib import Path
import json,shutil
LAB=Path(__file__).resolve().parents[1]
def setup(host,evidence):
    src=host/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private'
    for p in (LAB/'Tools/Presentation265').glob('WayfarerPresentation265AuditCommandlet.*'):
        if (src/p.name).exists():shutil.copy2(src/p.name,evidence/('previous-'+p.name))
        shutil.copy2(p,src/p.name)
    cs=src.parent/'WayfarerRuntime.Build.cs';t=cs.read_text('utf-8-sig')
    old='if (Target.bBuildEditor) PrivateDependencyModuleNames.Add("UnrealEd");'
    assert t.count(old)==1
    cs.write_text(t.replace(old,'if (Target.bBuildEditor) PrivateDependencyModuleNames.AddRange(new[]{"UnrealEd","AssetTools","TargetPlatform"});'),encoding='utf-8')
    (host/'presentation265-marker.json').write_text(json.dumps(dict(task='MAIN265')),encoding='utf-8')
