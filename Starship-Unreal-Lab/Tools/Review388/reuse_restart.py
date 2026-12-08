"""Record a Shipping probe correction without rerunning unchanged native HUD code."""
import hashlib,json
from pathlib import Path
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Review388';P=E/'cpu.json'
r=json.loads(P.read_bytes());root=L/'Plugins/WayfarerRuntime/Source'
now={p.relative_to(root).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in root.rglob('*') if p.is_file()}
changed=[k for k,v in now.items() if r['sourceHashes'].get(k)!=v]
assert changed==['WayfarerRuntime/Private/WayfarerPractice388Audit.inl'],changed
assert (E/'cpu-before-restart-audit-fix.json').read_bytes()==P.read_bytes()
r.setdefault('sourceReuseHistory',[]).append(r.pop('sourceReuse',{}))
r['sourceReuse']=dict(originalReport=str(E/'cpu-before-restart-audit-fix.json'),changed=changed,nativeSuiteReexecuted=False,
 reason='Shipping timing probe requested restart while its button was not present. Open existing pause page before clicking restart. Gameplay/HUD untouched; corrected audit requires full ordinary-client GPU execution.')
r['sourceHashes']=now;P.write_text(json.dumps(r,ensure_ascii=False,indent=2),'utf8')
a=json.loads((E/'attempts.json').read_bytes());a['attempts'].append(dict(evidence=str(E/'terminal-attempt1/shipping/720/phase-113.json'),failure='restart quiet: audit clicked missing button during active practice',fix='use existing pause page before restart',retained=True));(E/'attempts.json').write_text(json.dumps(a,ensure_ascii=False,indent=2),'utf8')
print(changed)
