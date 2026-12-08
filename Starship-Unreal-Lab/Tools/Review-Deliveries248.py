"""Fixed MAIN248 frozen-package review. No engine, GPU, player saves or package writes."""
from pathlib import Path
import hashlib, json, os, subprocess, sys
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
LAB = ROOT/'Starship-Unreal-Lab'
ART = ROOT/'Starship-Interior/artifacts/gameplay-art'
OUT = LAB/'Automation/Evidence/Deliveries248-20261030'
PACKS = {
 'ui': ('ART-UI-04-encounter-guidance-v1/staging-p1-fix2', 'bcc330c7391b4b31d339c497e8f0b9b89970b9abb02f95bb4ecc20ad41efd0e0', 157),
 'old': ('ART-UI-04-encounter-guidance-v1/staging-p1-fix', '20e4e555cfe7c8ab18b25b1334c9ced22bda774ef3c00bb2857d96450ee051b6', 151),
 'turret': ('ART-GP-010-K01-defense-grey-v1/staging-p0', 'fa12e7e6da6d1b59d40d1e9bf28aa20a7b8ee94afe8b7f4a4acea02441ac9c96', 53),
}
def sha(p):
    with p.open('rb') as f: return hashlib.file_digest(f, 'sha256').hexdigest()
def write(n,v): (OUT/n).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def snap(p): return {f.relative_to(p).as_posix():sha(f) for f in p.rglob('*') if f.is_file()}
def verify(k):
    rel, expected, count = PACKS[k]; p=ART/rel; before=snap(p)
    assert before['SHA256SUMS.txt']==expected
    listed={}
    for line in (p/'SHA256SUMS.txt').read_text('utf-8-sig').splitlines():
        if not line.strip(): continue
        h, r=line.split(maxsplit=1); r=r.lstrip('*').replace('\\','/')
        assert (p/r).resolve().is_relative_to(p.resolve()) and r not in listed
        assert before[r]==h.lower(), r
        listed[r]=h.lower()
    assert len(before)==count and set(before)==set(listed)|{'SHA256SUMS.txt'}
    write(k+'-hashes-before.json',before)
    return p,before
def run(k):
    OUT.mkdir(parents=True,exist_ok=True)
    p,before=verify(k)
    if k=='old':
        write('old-frozen.json',dict(passed=True,files=len(before),scope='unchanged; prior MAIN246 evidence reused'))
        print('old: 151 frozen files unchanged');return
    script='enc_check.py' if k=='ui' else 'k01d_check.py'
    env=os.environ.copy();env.update(PYTHONDONTWRITEBYTECODE='1',PYTHONUTF8='1')
    with (OUT/(k+'-author.log')).open('w',encoding='utf-8') as log:
        r=subprocess.run([sys.executable,'-B','-X','utf8',str(p/'source'/script),str(p),str(ROOT),'--report',str(OUT/(k+'-author.json'))],cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW,timeout=600)
    write(k+'-process.json',dict(exitCode=r.returncode,gpu=False,packageUnchanged=snap(p)==before))
    assert snap(p)==before
    print(k+': author exit '+str(r.returncode),flush=True)
    if k=='ui':
        # Reuse every independent MAIN246 input without running the old package again.
        old=(LAB/'Tools/Review-Encounter246.py').read_text('utf-8')
        code=old[old.index("sys.path.insert(0,str(PKG/'source'))"):old.index('assert snapshot()==before',old.index('sys.path.insert'))]
        g=dict(PKG=p,write=write,json=json,sys=sys)
        exec(compile(code,'MAIN246-independent-probes','exec'),g)
        checks=g['checks']; M=g['M']
        # Propagate all three cursor values, as the runtime adapter must do.
        for v in ('unavailable','active-unknown','epoch-unknown','hold-unknown'):
            s=M.state('R2'); s['enc']['snapshot'].update(active=False,epoch='E1');s['enc']['result']['ended']=True;s['enc']['holds']['holdReason']='none'
            if v=='unavailable':s['enc']['available']=False
            if v=='active-unknown':s['enc']['snapshot']['active']=None
            if v=='epoch-unknown':s['enc']['snapshot']['epoch']=None
            if v=='hold-unknown':s['enc']['holds']['holdReason']=None
            s['events']=[dict(id=dict(epoch='E1',sequence=100),kind='ended',args=dict(outcome='escaped'),time=20)]
            s['enc']['fx']={'targetFired':[dict(eventId=dict(epoch='E1',sequence=101),sourceActorId='probe',effectId='muzzle',positionCm=[0,0,0],directionUE=[1,0,0])]}
            def step():
                o=M.consume(s)
                for key in ('watermark','fxWatermark','cursorReady'):s[key]=o[key]
                return o
            a=step();s['enc']['available']=True;s['enc']['snapshot'].update(active=False,epoch='E1');s['enc']['holds']['holdReason']='none';b=step()
            s['events'][0]['id']['sequence']=102;s['enc']['fx']['targetFired'][0]['eventId']['sequence']=103;c=step();d=step()
            quiet=lambda o:not(o['journal'] or o['toasts'] or o['fx'])
            checks.append(dict(name='independent recovery/new/duplicate '+v,passed=quiet(a) and quiet(b) and bool(c['journal']) and bool(c['fx']) and quiet(d),observed=[a,b,c,d]))
        write('ui-independent.json',dict(passed=all(x['passed'] for x in checks),checks=checks,packageUnchanged=snap(p)==before,unrealVerified=False,gpuVerified=False,installed=False))
        print('UI independent:',len(checks),'failures:',[c['name'] for c in checks if not c['passed']],flush=True)
    assert r.returncode==0
if __name__=='__main__':run(sys.argv[1])
