"""Rebind CPU evidence after a change solely to the not-yet-run Shipping capture script."""
import hashlib,json,sys
from pathlib import Path
LAB=Path(__file__).resolve().parents[2];OUT=LAB/'Automation/Evidence/Review387';path=OUT/'cpu.json'
old=json.loads(path.read_text('utf8'));root=LAB/'Plugins/WayfarerRuntime/Source'
current={p.relative_to(root).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in root.rglob('*') if p.is_file()}
changed={k for k in old['sourceHashes'].keys()|current.keys() if old['sourceHashes'].get(k)!=current.get(k)}
assert changed and changed<={'WayfarerRuntime/Private/WayfarerPractice387Audit.inl','WayfarerRuntime/Private/WayfarerPackageAudit.cpp'},changed
backup=OUT/('cpu-before-capture-finalize-'+str(len(list(OUT.glob('cpu-before-capture-finalize*'))))+'.json');backup.write_bytes(path.read_bytes())
old.setdefault('nativeSourceHashes',old['sourceHashes']);old['sourceHashes']=current
old.setdefault('captureOnlyAmendments',[]).append(dict(files=sorted(changed),reason=(sys.argv[1] if len(sys.argv)>1 else 'Only ordinary Shipping capture sources changed; the NullRHI-tested HUD/runtime is unchanged. Shipping compile and execution remain mandatory.')))
path.write_text(json.dumps(old,ensure_ascii=False,indent=2),'utf8')
