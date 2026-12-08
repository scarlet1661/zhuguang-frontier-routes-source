"""Read-only MAIN244 receipt for the fixed frozen UI-04-P1 package. CPU only."""
import hashlib, json, os, subprocess, sys
from pathlib import Path
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
LAB = ROOT / 'Starship-Unreal-Lab'
PKG = ROOT / 'Starship-Interior/artifacts/gameplay-art/ART-UI-04-encounter-guidance-v1/staging-p1'
OUT = LAB / 'Automation/Evidence/EncounterUI244-20261030'
EXPECTED = 'd209bb3f38dfa777a432e2cdb0d550173b1cb53b4ad9b215b1b940622cf7bee4'
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def snapshot(): return {p.relative_to(PKG).as_posix():sha(p) for p in PKG.rglob('*') if p.is_file()}
def write(name, value): (OUT/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
OUT.mkdir(parents=True,exist_ok=True)
before=snapshot()
assert before['SHA256SUMS.txt']==EXPECTED
listed={}
for line in (PKG/'SHA256SUMS.txt').read_text(encoding='utf-8-sig').splitlines():
    if not line.strip(): continue
    digest, rel=line.split(maxsplit=1); rel=rel.lstrip('*').replace('\\','/')
    assert rel not in listed and '..' not in Path(rel).parts and not Path(rel).is_absolute()
    assert before[rel]==digest.lower(),rel
    listed[rel]=digest.lower()
assert set(before)==set(listed)|{'SHA256SUMS.txt'} and len(before)==206 and len(listed)==205
baseline=OUT/'package-before.json'
if baseline.exists(): assert json.loads(baseline.read_text(encoding='utf-8'))==before
else: write('package-before.json',before)
if not (OUT/'author-check.json').exists():
    env=os.environ.copy();env['PYTHONDONTWRITEBYTECODE']='1';env['PYTHONUTF8']='1'
    with (OUT/'author-check.stdout.log').open('w',encoding='utf-8') as log:
        r=subprocess.run([sys.executable,'-B','-X','utf8',str(PKG/'source/enc_check.py'),str(PKG),str(ROOT),'--report',str(OUT/'author-check.json')],cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0),timeout=240)
    write('author-process.json',{'exitCode':r.returncode,'gpu':False,'windows':False})
    print('author exit',r.returncode,flush=True)
assert snapshot()==before
print('206 files / 205 hashes verified; author report preserved',flush=True)
sys.path.insert(0,str(PKG/'source'))
import enc_model as M
checks=[]
def check(name,actual,good,required,owner='Claude'):
    checks.append(dict(name=name,passed=bool(good),input=json.loads(json.dumps(s)),observed=actual,required=required,owner=owner))
s=M.state('C1');o=M.comp_dock(s)
check('unknown components remain empty',o,o['sensor'] is None,'No normal fallback')
s=M.state('A5',enc={'snapshot':{'track':None}});o=M.target(s)
check('null track hidden',o,o is None,'No target geometry')
s=M.state('B1',enc={'snapshot':{'threat':None}});o=M.page(s)
check('unknown encounter no executable ordinary navigation',o,not o['primary'][2] and o['group'] is None,'Suppress ordinary navigation')
s=M.state('B4',save={'flight':True});s['enc']['holds'].update(holdReason='save_failed',retryCommandId='travel');o=M.intent_dock(s)
check('save failure no defending caption',o,not o['executing'],'Held, not executing')
s=M.state('C1');s['enc']['components']={'propulsion':'normal','cooling':'failed'};s['events']=[{'id':{'epoch':'E1','sequence':100},'kind':'component','args':{'component':'cooling','state':'failed'},'time':20}]
o=M.consume(s);check('event uses payload not dictionary order',o,o['journal']==['冷却失效'],'Exactly 冷却失效')
s['events'][0]['args']={};o=M.consume(s);check('missing payload safe',o,not o['journal'],'No invented entry or exception')
for hold in ('pause','terminal','save_failed','read_only'):
    s=M.state('R2');s['enc']['snapshot']['active']=False;s['enc']['result']['ended']=True;s['enc']['holds']['holdReason']=hold
    if hold=='pause': s['paused']=True
    if hold=='terminal': s['view']='terminal';s['terminal']=True
    if hold=='save_failed': s['save']['flight']=True
    if hold=='read_only': s['save']['readOnly']=True
    s['events']=[{'id':{'epoch':'E1','sequence':100},'kind':'ended','args':{'outcome':'escaped'},'time':20}]
    o=M.consume(s);check('ended checkpoint still held: '+hold,o,not o['journal'] and not o['toasts'],'Consume watermark, no presentation even when active=false')
s=M.state('A5');s['enc']['snapshot']['epoch']='E2';s['watermark']={'E2':10};s['events']=[{'id':{'epoch':'E1','sequence':100},'kind':'ended','args':{'outcome':'escaped'},'time':20}]
o=M.consume(s);check('foreign epoch cannot end current encounter',o,not o['journal'] and not o['toasts'],'Reject foreign epoch rather than replay a past encounter')
s=M.state('A5');s['enc']['fx']={'targetFired':[{'eventId':{'epoch':'E1','sequence':100}}]};o=M.consume(s)
check('missing spatial FX payload is skipped',o,not o['fx'],'Require sourceActorId/effectId/position and direction/normal before a new cue')
s=M.state('B4',save={'flight':True,'engineer':True,'exit':True});o=M.derive_holds(s)
check('failure retry matches runtime context priority',o,o['retryCommandId']=='quit','MAIN242 Context chooses exit > engineer > flight; no invented C retry')
# A behind-camera target exactly on the safe-field centre is a valid direction ambiguity.
s=M.state('A5');s['enc']['target'].update(screen='behind',behind=True,projectedCentre={'x':950,'y':400});tg=M.target(s)
try:
    o=M.place_target(tg,[416,96,1484,704]);error=None
except Exception as exc: o=None;error=type(exc).__name__+': '+str(exc)
check('zero projected direction does not crash',{'result':o,'error':error},error is None and (not o or 'offscreen_arrow' not in o),'Hide the direction marker when direction cannot be determined')
checks[-1]['placementInput']={'target':tg,'field':[416,96,1484,704]}
assert snapshot()==before
write('independent-review.json',{'task':'MAIN244','scope':'CPU author reference model, not installed/runtime/GPU','packageSha':EXPECTED,'fileCount':len(before),'hashEntries':len(listed),'checks':checks,'passed':all(x['passed'] for x in checks),'packageUnchanged':True,'gpuVerified':False,'installed':False})
print(json.dumps({'checks':len(checks),'failures':[c['name'] for c in checks if not c['passed']]},ensure_ascii=False),flush=True)
