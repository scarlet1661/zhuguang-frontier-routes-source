"""Reuse completed gameplay/HUD checks only for an isolated Shipping-audit-only edit."""
from pathlib import Path
import hashlib,json
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Review388';P=E/'cpu.json'
r=json.loads(P.read_bytes());root=L/'Plugins/WayfarerRuntime/Source'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
now={p.relative_to(root).as_posix():sha(p) for p in root.rglob('*') if p.is_file()}
changed=[k for k,v in now.items() if r['sourceHashes'].get(k)!=v]
assert changed==['WayfarerRuntime/Private/WayfarerPractice388Audit.inl'],changed
assert r['passed'] and not (E/'cpu-before-shipping-audit-fix.json').exists()
(E/'cpu-before-shipping-audit-fix.json').write_bytes(P.read_bytes())
r['sourceReuse']=dict(originalReport=str(E/'cpu-before-shipping-audit-fix.json'),changed=changed,
 reason='Shipping-only diagnostic: rename Frames to avoid C4459 global shadow; compare reduced motion at same terminal state. No gameplay/HUD/native-suite implementation changed. New audit still requires ordinary Shipping compilation and GPU execution.',
 nativeSuiteReexecuted=False)
r['sourceHashes']=now;P.write_text(json.dumps(r,ensure_ascii=False,indent=2),'utf8')
a=json.loads((E/'attempts.json').read_bytes());a['attempts'].append(dict(evidence=str(E/'normal/cook-194646.log'),failure='Shipping C4459: diagnostic Frames shadows package-global counter',fix='rename to MotionFrames388; preserve native-scope reuse evidence',retained=True));(E/'attempts.json').write_text(json.dumps(a,ensure_ascii=False,indent=2),'utf8')
print(changed)
