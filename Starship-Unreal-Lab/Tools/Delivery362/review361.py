"""Read-only author MAIN360 new-package review, independent of Shipping MAIN360 acceptance."""
from pathlib import Path
import hashlib
import json
import sys

sys.dont_write_bytecode = True
LAB = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(LAB/'Tools/Workflow'))
from handoff import verify
from builds import write
ART = LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-UI-11-emergency-return-v1'
PKG = ART/'staging-main361'
OUT = LAB/'Automation/Evidence/Delivery362/author361'
SHA = 'ea41f2397515ec33c1654d9b11822bdb1879dc8d81b3ca0a08f2e463b3d50493'
read = lambda p: json.loads(p.read_text('utf-8-sig'))
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    entries = verify(PKG,SHA)
    assert len(entries)+1 == 16
    refs = read(PKG/'inputs.json')
    old = ART/refs['reuses']['package']
    old_entries = verify(old,refs['reuses']['sha256sums'])
    d = read(PKG/'data/session-states.json')
    images = set()
    for sizes in d['img'].values():
        for rel in sizes.values():
            p = (PKG/rel).resolve()
            assert p.is_relative_to(old) and sha(p)==old_entries[p.relative_to(old).as_posix()]
            images.add(str(p))
    assert len(images)==140
    for name in ('receipt361','nativeValues','pendingCaptures'):
        ref = refs[name]
        assert sha(LAB.parent/ref['path'])==ref['sha256']
    v = read(LAB.parent/refs['nativeValues']['path'])
    assert v['cpuOnly'] and not v['gpuVerified']
    s=d['states']; m=d['money']; checks={}
    checks['arrivalBalance']=m[s['b4-arrive']['at']]['credits']==f"{v['beforeCredits']} CR"
    checks['failureBalance']=m[s['b4-save-failed']['at']]['credits']==f"{v['beforeCredits']} CR"
    for state in refs['br004States'][2:]:
        checks[state+'-balance']=m[s[state]['at']]['credits']==f"{v['afterCredits']} CR"
    ledger=' '.join(s['b4-ledger']['cardLines'])
    for name,value in v['ledger']['valuesCR'].items():
        checks['ledger-'+name]=f'{name} {value} CR' in ledger
    checks['historyReceipt']=f"+{v['receipt']['net']} CR" in ' '.join(s['b4-history']['cardLines'])
    checks['offbayPending12']='待卸仍 12 U' in m[s['b4-offbay']['at']]['cargo']
    checks['firstReceivedPending4']='待卸 4 U' in m[s['b4-first']['at']]['cargo']
    checks['returningStillBusy']='搬运车归位后可启航。'==s['b4-returning']['refuse']['act:depart']
    checks['doneF2Connected']=s['b4-done']['on']['tab:F2']=='b4-yard'
    # The package includes one annotated contact sheet, but no new player frames.
    checks['noPlayerImagesBundled']=not any(n.startswith('player/') for n in entries)
    assert all(checks.values()),[k for k,val in checks.items() if not val]
    write(OUT/'resources.json',dict(task='MAIN362',passed=True,package=str(PKG),sha256sums=SHA,
          files=16,reusedImages=140,nativeValuesSHA=refs['nativeValues']['sha256'],
          checks=checks,gpuVerified=False,sourceModified=False))
    src=PKG/'source-main361/ss_shots.js'
    js=src.read_text('utf-8'); find='executablePath: EDGE, headless: true'
    assert js.count(find)==1
    js=js.replace(find,find+", args: ['--disable-gpu', '--disable-gpu-compositing']")
    (OUT/'ss_shots_cpu.js').write_text(js,'utf-8')
    write(OUT/'browser-source.json',dict(path=str(src),sha256=sha(src),
        runner=str(OUT/'ss_shots_cpu.js'),runnerSHA=sha(OUT/'ss_shots_cpu.js'),
        change='Only headless GPU disabling; output outside author package'))
    print(json.dumps(dict(passed=True,files=16,reusedImages=140,checks=len(checks))))

if __name__=='__main__':main()
