"""CPU-only isolated review of the late MAIN185 tool r2 delivery; never edit author files."""
import os
os.environ.update(OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', MKL_NUM_THREADS='1', PYTHONIOENCODING='utf-8')
import ctypes
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import uuid
from datetime import datetime
sys.dont_write_bytecode=True
ctypes.windll.kernel32.SetErrorMode(0x8003)
assert not ctypes.windll.shell32.IsUserAnAdmin(), 'No elevated execution'
LAB=Path(__file__).resolve().parents[1]
ART=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-GP-006D-qinghe-terrain-material'
SOURCE=ART/'staging-r5-tool-fix-r2'
E=LAB/'Automation/Evidence/ConceptReview186-20261026'
RUN=E/('tool-r2-'+uuid.uuid4().hex[:8])
RUN.mkdir(parents=True,exist_ok=False)

def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def write(p,j):p.write_text(json.dumps(j,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def inventory(p):
    entries={}
    for row in (p/'SHA256SUMS.txt').read_text(encoding='utf-8-sig').splitlines():
        h,n=row.split(maxsplit=1);n=n.lstrip('*');f=(p/n).resolve()
        assert f.is_relative_to(p.resolve()) and n not in entries
        assert sha(f)==h,n
        entries[n]=h
    actual={f.relative_to(p).as_posix() for f in p.rglob('*') if f.is_file()}
    assert actual==set(entries)|{'SHA256SUMS.txt'}
    fl=read(p/'FILELIST.json')
    assert fl['count']==len(fl['files'])==len(entries)-1
    assert {x['file'] for x in fl['files']}==set(entries)-{'FILELIST.json'}
    for f in fl['files']:
        assert entries[f['file']]==f['sha256'] and (p/f['file']).stat().st_size==f['bytes']
    entries['SHA256SUMS.txt']=sha(p/'SHA256SUMS.txt')
    return entries

launch=dict(shell=False,stdin=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW,
            env=dict(os.environ),cwd=str(RUN))
def run(args,stem):
    with (RUN/(stem+'.stdout.log')).open('wb') as so,(RUN/(stem+'.stderr.log')).open('wb') as se:
        p=subprocess.run([sys.executable,'-B','-u',*map(str,args)],stdout=so,stderr=se,timeout=180,**launch)
    return p.returncode

before=inventory(SOURCE)
snapshot=RUN/'snapshot'
shutil.copytree(SOURCE,snapshot)
assert inventory(snapshot)==before==inventory(SOURCE)
manifest=read(snapshot/'manifest.json')
assert sha(ART/manifest['baseline']['staging']/'SHA256SUMS.txt')==manifest['baseline']['sha256sumsSha256']
rd=manifest['r5Dependencies']
for d in [rd['r5'],*rd['r5DependsOn (as pinned by r5)']]:
    assert sha(ART/d['staging']/'SHA256SUMS.txt')==d['sha256sumsSha256']
scripts=snapshot/'source/scripts'
assert sha(scripts/'gen_terrain_textures.py')==sha(ART/'staging-r5/source/scripts/gen_terrain_textures.py')
print('Snapshot and generator identity verified: '+str(RUN),flush=True)
author_exit=run([scripts/'test_batch_failstop.py',RUN/'author',RUN/'author-result.json'],'author')
author=read(RUN/'author-result.json')
print('Author suite exit '+str(author_exit)+' passed='+str(author['passed']),flush=True)
# Independent driver assertions using Codex's unchanged earlier probes, not the author's replay checks.
old=LAB/'Automation/Evidence/TransitR3-20261026/tool-fix-d5a0817d'
probe_dir=RUN/'probes';probe_dir.mkdir()
shutil.copy2(old/'scripts/probe.py',probe_dir/'probe.py')
shutil.copy2(scripts/'run_textures_sequential.py',probe_dir/'run_textures_sequential.py')
contracts={'missing':(4,'stats_missing'),'cap-false':(4,'cap_not_applied'),'broken':(4,'stats_unreadable'),
 'empty-peak':(4,'stats_malformed'),'bad-peak':(4,'stats_malformed'),'out-is-file':(5,'out_path_invalid'),
 'prepare-error':(6,'driver_error'),'raw-status':(9,'child_nonzero_exit')}
cases=[]
for name,(expected,category) in contracts.items():
    d=RUN/name;d.mkdir();plan=read(old/name/'plan.json');write(d/'plan.json',plan)
    out=d/'out';record=d/'record.json';file_before=None
    if name=='out-is-file':out.write_bytes(b'file');file_before=sha(out)
    code=run([probe_dir/'run_textures_sequential.py','--plan',d/'plan.json','--out',out,'--record',record],name)
    rec=read(record) if record.is_file() else {}
    planned=plan['steps'];steps=rec.get('steps',[])
    stopped=rec.get('failedStepIndex')
    expected_not_started=[s['name'] for s in planned[(stopped+1) if isinstance(stopped,int) else 0:]]
    actual_not_started=[s['name'] for s in steps if s.get('state')=='notStarted']
    checks=dict(exitCode=code==expected, reportExit=rec.get('driverExitCode')==code,
        category=rec.get('failureCategory')==category, completeStepCount=len(steps)==len(planned),
        allExpectedNotStarted=actual_not_started==expected_not_started,
        notStartedHasNoPid=all(s.get('pid') is None for s in steps if s.get('state')=='notStarted'),
        laterMarkerAbsent=not (out/'later.started').exists())
    if file_before:checks['existingOutputFileUntouched']=out.is_file() and sha(out)==file_before
    if name=='raw-status':
        f=next((s for s in steps if s.get('state')=='failed'),{})
        checks.update(rawDecimal=f.get('childExitCode')==0xC0000005,rawHex=f.get('childExitCodeHex')=='0xC0000005',
            reasonHasStatus='0xC0000005' in (f.get('exceptionReason') or ''),
            noInventedMemoryCause='memory' not in (f.get('exceptionReason') or '').lower())
    cases.append(dict(case=name,expectedExit=expected,actualExit=code,checks=checks,passed=all(checks.values()),record=str(record.relative_to(RUN))))
    print('Independent '+name+': '+str(cases[-1]['passed']),flush=True)
assert inventory(SOURCE)==before==inventory(snapshot)
result=dict(task='MAIN186',time=datetime.now().astimezone().isoformat(),source=str(SOURCE),run=str(RUN.relative_to(LAB)),
    sha256Sums=before['SHA256SUMS.txt'],shaEntries=len(before)-1,actualFiles=len(before),
    authorExit=author_exit,authorPassed=author['passed'],authorCases=len(author['cases']),
    authorReceipt='author-result.json',independentCases=cases,sourceUnchanged=True,generatorR5Identical=True,
    gpuUsed=False,engineRun=False,sourceArtWritten=False,desktopChanged=False,personalSaveAccessed=False,unityAccessed=False,
    passed=author_exit==0 and author['passed'] and all(c['passed'] for c in cases),activeBackgroundTasks=[])
write(RUN/'review.json',result)
write(E/'tool-r2-review.json',result)
print(json.dumps(dict(passed=result['passed'],authorCases=result['authorCases'],independentPassed=sum(c['passed'] for c in cases),sha256Sums=result['sha256Sums'],run=str(RUN)),ensure_ascii=True),flush=True)
raise SystemExit(0 if result['passed'] else 1)
