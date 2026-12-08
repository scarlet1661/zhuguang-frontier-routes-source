"""MAIN184 supplemental zero-exit subprocess negative cases, no art writes."""
from pathlib import Path
import ctypes,json,os,subprocess,sys,uuid
LAB=Path(__file__).resolve().parents[1];E=LAB/'Automation/Evidence/QingheR5-20261026'
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
assert not ctypes.windll.shell32.IsUserAnAdmin();ctypes.windll.kernel32.SetErrorMode(0x8003)
review=read(E/'source-review.json');base=Path(review['run']);run=E/('driver-edges-'+uuid.uuid4().hex[:8]);run.mkdir()
fixture=run/'stats_fixture.py';fixture.write_text('''import argparse,json,pathlib
p=argparse.ArgumentParser();p.add_argument('--case');p.add_argument('--out');p.add_argument('--stats');p.add_argument('--cap-gb');a=p.parse_args()
if a.case=='uncapped':pathlib.Path(a.stats).write_text(json.dumps({'memory':{'capApplied':False,'processPeak':{}}}))
if a.case=='later':pathlib.Path(a.out,'later-started.txt').write_text('started')
''',encoding='utf-8')
results=[]
for name in ('missing','uncapped'):
    case=run/name;case.mkdir();out=case/'out';record=case/'record.json';plan=case/'plan.json'
    steps=[dict(name=n,script=str(fixture),args=['--case',n],capGB=2,expect=[]) for n in (name,'later')]
    plan.write_text(json.dumps(dict(steps=steps)),encoding='utf-8')
    args=[sys.executable,'-B',str(base/'no_window.py'),str(base/'scripts/run_textures_sequential.py'),'--plan',str(plan),'--out',str(out),'--record',str(record)]
    with (case/'stdout.log').open('wb') as f:
        proc=subprocess.Popen(args,stdout=f,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW,shell=False)
        try:code=proc.wait(timeout=20)
        except BaseException:proc.kill();proc.wait();raise
    r=read(record);ok=code==4 and r['exitCode']==4 and r['steps'][0]['state']=='failed' and r['steps'][1]['state']=='notStarted' and 'pid' not in r['steps'][1] and not (out/'later-started.txt').exists()
    results.append(dict(name=name,passed=ok,record=str(record),failure=r['steps'][0].get('failure')))
res=dict(passed=all(r['passed'] for r in results),checks=results,scope='synthetic child stats only; no generator change')
(E/'driver-edge-review.json').write_text(json.dumps(res,indent=2),encoding='utf-8');print(json.dumps(res));sys.exit(0 if res['passed'] else 1)
