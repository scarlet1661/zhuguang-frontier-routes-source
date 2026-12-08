"""Submit the existing budgeted Blender wrapper once; return the next independent task immediately."""
import argparse, re, shutil, subprocess, sys, tempfile, time, json, uuid
from pathlib import Path
sys.dont_write_bytecode=True
from builds import LAB, write, load

JOBS=LAB/'Automation/ArtJobs'
ART=(LAB.parent/'Starship-Interior/artifacts/gameplay-art').resolve()
WRAPPER=ART.parent/'freight-art-v132/run_bl.ps1'

def snapshot(job):
    item=load(job/'job.json');progress=Path(item['progressDir'])
    # A producer may atomically replace a partial file while it is being listed.
    latest=0.
    for p in progress.glob(item['pattern']):
        try:latest=max(latest,p.stat().st_mtime) if p.is_file() else latest
        except FileNotFoundError:pass
    age=max(0,int(time.time()-max(item['submitted'],latest)))
    if (job/'exit.json').exists():
        code=load(job/'exit.json')['exitCode'];state='completed' if code==0 else 'failed'
    else:state='inspect-once' if age>=900 else 'submitted'
    return dict(job=job.name,state=state,secondsSinceOutput=age,nextIndependentTask=item['next'],
                nextAction='Review result' if state=='completed' else 'Inspect job log once; do not restart' if state in ('inspect-once','failed') else 'Start the independent task now',
                receipt=str(job/'job.json'))

def submit(jobs,identity,cmd,out,pattern,next_task):
    # Caller must retain the same ID on resume. A second call never launches a duplicate.
    if not re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9_-]{0,70}',identity):raise ValueError('invalid job ID')
    if not next_task.strip() or not pattern or any(x in pattern for x in ('/','\\','..')):raise ValueError('need a next task and a filename glob')
    job=jobs/identity;jobs.mkdir(parents=True,exist_ok=True)
    spec=dict(command=cmd,progressDir=str(out),pattern=pattern,next=next_task)
    # Publish a fully written ticket atomically; simultaneous submits must not
    # read a half-created directory or start two workers after a race.
    ticket=jobs/('.ticket-'+uuid.uuid4().hex);ticket.mkdir()
    try:
        write(ticket/'job.json',dict(spec,submitted=time.time()))
        try:ticket.rename(job)
        except FileExistsError:
            old=load(job/'job.json')
            if any(old[k]!=v for k,v in spec.items()):raise ValueError('ID already belongs to a different job')
            return snapshot(job)
    finally:
        if ticket.exists():(ticket/'job.json').unlink(missing_ok=True);ticket.rmdir()
    try:
        with (job/'worker.log').open('xb') as log:
            worker=subprocess.Popen([sys.executable,'-B',str(Path(__file__).resolve()),'_worker',str(job)],
                stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
        write(job/'worker.json',dict(pid=worker.pid))
    except OSError as e:
        write(job/'exit.json',dict(exitCode=-1,error=str(e)));raise
    return snapshot(job)

def worker(job):
    cmd=load(job/'job.json')['command']
    try:code=subprocess.run(cmd,stdin=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW).returncode
    except OSError as e:
        write(job/'exit.json',dict(exitCode=-1,error=str(e)));return 1
    write(job/'exit.json',dict(exitCode=code,finished=time.time()));return int(code!=0)

def check():
    with tempfile.TemporaryDirectory(prefix='wayfarer-art-job-check-') as tmp:
        d=Path(tmp);out=d/'work';out.mkdir()
        cmd=[sys.executable,'-c','import time;time.sleep(1.5);print("sample ready")']
        args=(d/'jobs','same',cmd,out,'*.png','review interface')
        first=submit(*args);job=d/'jobs/same';pid=load(job/'worker.json')['pid']
        assert not (job/'exit.json').exists() and first['state']=='submitted'
        submit(*args);assert load(job/'worker.json')['pid']==pid
        q=load(job/'job.json');q['submitted']-=910;write(job/'job.json',q)
        assert snapshot(job)['state']=='inspect-once'
        (out/'sample.png').write_bytes(b'progress');assert snapshot(job)['state']=='submitted'
        until=time.monotonic()+8
        while not (job/'exit.json').exists() and time.monotonic()<until:time.sleep(.06)
        assert snapshot(job)['state']=='completed' and 'sample ready' in (job/'worker.log').read_text()
        bad=submit(d/'jobs','bad',[sys.executable,'-c','raise SystemExit(7)'],out,'*.png','review interface')
        until=time.monotonic()+8
        while not (d/'jobs/bad/exit.json').exists() and time.monotonic()<until:time.sleep(.06)
        assert snapshot(d/'jobs/bad')['state']=='failed' and load(d/'jobs/bad/exit.json')['exitCode']==7
        print('PASS immediate handoff, duplicate suppression, stalled output, new output, completion, failure')

def main():
    if sys.argv[1:2]==['_worker']:return worker(Path(sys.argv[2]))
    if sys.argv[1:]==['check']:check();return 0
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='action',required=True)
    s=sub.add_parser('submit');s.add_argument('id');s.add_argument('--script',type=Path,required=True);s.add_argument('--blend',type=Path)
    s.add_argument('--args',default='');s.add_argument('--progress-dir',type=Path,required=True);s.add_argument('--pattern',required=True);s.add_argument('--next',required=True)
    sub.add_parser('status').add_argument('id')
    a=p.parse_args()
    if a.action=='status':
        if (JOBS/a.id).resolve().parent!=JOBS.resolve():raise ValueError('invalid job')
        result=snapshot(JOBS/a.id)
    else:
        script=a.script.resolve(strict=True);out=a.progress_dir.resolve(strict=True)
        if not script.is_relative_to(ART) or script.suffix!='.py':raise ValueError('expected gameplay art source script')
        scope=ART/script.relative_to(ART).parts[0]
        if not out.is_dir() or not out.is_relative_to(scope) or not any(t.startswith('work') for t in out.relative_to(scope).parts) or any(t.startswith(('staging','candidate')) for t in out.relative_to(scope).parts):raise ValueError('expected non-frozen author work directory')
        cmd=[shutil.which('pwsh') or 'pwsh','-NoLogo','-NoProfile','-NonInteractive','-File',str(WRAPPER),'-Script',str(script),'-Log',str(JOBS/a.id/'blender.log')]
        if a.blend:cmd+=['-Blend',str(a.blend.resolve(strict=True))]
        if a.args:cmd+=['-ScriptArgs',a.args]
        result=submit(JOBS,a.id,cmd,out,a.pattern,a.next)
    print(json.dumps(result,ensure_ascii=False));return 0
if __name__=='__main__':raise SystemExit(main())
