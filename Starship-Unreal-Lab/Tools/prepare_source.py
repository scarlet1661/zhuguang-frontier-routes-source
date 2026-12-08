"""Copy authored Unity assets into an isolated, non-game export project.

Only Assets, selected project configuration and the explicit export script are read.
No Library, Automation, account files, BugReports, save files or model-study caches.
"""
import hashlib
import json
import shutil
from pathlib import Path

LAB = Path(__file__).resolve().parents[1]
UNITY = LAB.parent / 'Starship-Unity-Lab'
ISOLATED = LAB / 'Intermediate/UnityReadOnlyExport'
EVIDENCE = LAB / 'Automation/Evidence'

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def protected():
    result = {}
    for name in ['Assets', 'ArtSource', 'Packages', 'ProjectSettings']:
        for p in sorted((UNITY / name).rglob('*')):
            if p.is_file():
                result[p.relative_to(UNITY).as_posix()] = sha(p)
    return result

def main():
    if ISOLATED.exists() or (LAB/'SourceData/ship.json').exists():
        raise RuntimeError('Existing isolated export/snapshot: do not recreate even if an evidence receipt is missing.')
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    baseline = EVIDENCE / 'unity-protection-before.json'
    if baseline.exists():
        raise RuntimeError('Export workspace already prepared; preserve the original baseline.')
    baseline.write_text(json.dumps(protected(), indent=2), encoding='utf-8')
    target = ISOLATED / 'Assets/Wayfarer'
    target.mkdir(parents=True)
    for name in ['Generated', 'Art', 'Fonts', 'Resources', 'Shaders', 'World']:
        shutil.copytree(UNITY / 'Assets/Wayfarer' / name, target / name)
        meta = UNITY / 'Assets/Wayfarer' / (name + '.meta')
        if meta.exists(): shutil.copy2(meta, target / meta.name)
    for name in ['ShipPart.cs', 'ShipPart.cs.meta']:
        shutil.copy2(UNITY / 'Assets/Wayfarer' / name, target / name)
    # Serialized marker only. The inspection copy never executes gameplay behaviour.
    marker = UNITY / 'Assets/Wayfarer/Runtime/Presentation/InnerHullCollision.cs'
    (target / 'InnerHullCollision.cs').write_text(
        'namespace Wayfarer.Presentation { public sealed class InnerHullCollision : UnityEngine.MonoBehaviour {} }', encoding='utf-8')
    shutil.copy2(str(marker)+'.meta', target / 'InnerHullCollision.cs.meta')
    (ISOLATED / 'Assets/Editor').mkdir(parents=True)
    shutil.copy2(LAB / 'Tools/UnityReadOnlyExport.cs', ISOLATED / 'Assets/Editor/UnityReadOnlyExport.cs')
    (ISOLATED / 'ProjectSettings').mkdir()
    shutil.copy2(UNITY / 'ProjectSettings/ProjectVersion.txt', ISOLATED / 'ProjectSettings/ProjectVersion.txt')
    (ISOLATED / 'Packages').mkdir()
    original = json.loads((UNITY / 'Packages/manifest.json').read_text(encoding='utf-8-sig'))
    dependencies = {k:v for k,v in original['dependencies'].items()
                    if k.startswith('com.unity.modules.') or k=='com.unity.render-pipelines.universal'}
    (ISOLATED / 'Packages/manifest.json').write_text(json.dumps({'dependencies':dependencies}, indent=2))
    (LAB / 'SourceData').mkdir(exist_ok=True)
    print(json.dumps({'protectedFiles':len(json.loads(baseline.read_text())), 'exportProject':str(ISOLATED), 'unityWritten':False}))

if __name__=='__main__': main()
