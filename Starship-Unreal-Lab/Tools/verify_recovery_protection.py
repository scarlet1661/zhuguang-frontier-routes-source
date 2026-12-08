"""Compare against the explicitly new post-incident protection baseline."""
import json,hashlib,datetime
from pathlib import Path
from prepare_source import protected
LAB=Path(__file__).resolve().parents[1];E=LAB/'Automation/Evidence'
base=json.loads((E/'recovery-protection-baseline.json').read_text(encoding='utf-8'))
after=protected()
unity_changed=[p for p,h in base['unity'].items() if after.get(p)!=h]
unity_added=sorted(set(after)-set(base['unity']))
intentional={'Content/Wayfarer/Maps/WayfarerPlay.umap'}
unexpected=[];expected=[]
for path,h in base['unreal'].items():
    p=LAB/path
    if not p.exists() or hashlib.sha256(p.read_bytes()).hexdigest()!=h:
        (expected if path in intentional else unexpected).append(path)
report={'task':'MAIN-131-post-incident-protection','baseline':'recovery-protection-baseline.json',
        'historicalPreIncidentEvidence':False,'passed':not unity_changed and not unity_added and not unexpected,
        'unityFiles':len(base['unity']),'unityChangedOrMissing':unity_changed,'unityAdded':unity_added,
        'existingUnrealAssets':len(base['unreal']),'unexpectedUnrealChanges':unexpected,'expectedRuntimeMapChanges':expected,'saveFilesAccessed':False}
stamp=datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
with (E/('recovery-protection-'+stamp+'.json')).open('x',encoding='utf-8') as f:json.dump(report,f,indent=2)
print(json.dumps(report));raise SystemExit(0 if report['passed'] else 1)
