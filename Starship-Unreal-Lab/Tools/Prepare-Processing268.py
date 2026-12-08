"""Fixed NullRHI commission audit; no external art or personal-save input."""
from pathlib import Path
import json, shutil
LAB = Path(__file__).resolve().parents[1]

def setup(host, evidence):
    target = host / 'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private'
    for p in (LAB / 'Tools/Processing268').glob('WayfarerProcessing268AuditCommandlet.*'):
        if (target / p.name).exists():
            shutil.copy2(target / p.name, evidence / ('previous-' + p.name))
        shutil.copy2(p, target / p.name)
    cs = target.parent / 'WayfarerRuntime.Build.cs'
    text = cs.read_text(encoding='utf-8-sig')
    old = 'if (Target.bBuildEditor) PrivateDependencyModuleNames.Add("UnrealEd");'
    assert text.count(old) == 1
    cs.write_text(text.replace(old, 'if (Target.bBuildEditor) PrivateDependencyModuleNames.AddRange(new[]{"UnrealEd","AssetTools","TargetPlatform"});'), encoding='utf-8')
    (host / 'processing268-marker.json').write_text(json.dumps({'task': 'MAIN268'}), encoding='utf-8')
