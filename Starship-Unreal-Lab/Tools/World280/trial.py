"""MAIN280, unmodified author's CPU trial in a fresh evidence directory."""
from pathlib import Path
import os,sys,json,ctypes,datetime,importlib.util,subprocess,time,uuid,runpy
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'World277'))
from owned import Owned
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(LAB/'Tools'))
ART=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-WORLD-03-mining-surroundings-v1'
KIT=ART/'source-p1terrain-r2';OUT=LAB/'Automation/Evidence/MiningTrial280-20261101'
def mod(n,p):
    s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
B=mod('base277',LAB/'Tools/Verify-EngineerRuntime.py');G=mod('guard277',LAB/'Tools/Verify-ShippingRuntime.py')
R,W,sha=B.read,B.write,B.sha
def snapshot():
    return {str(p.relative_to(ART)):sha(p) for folder in ('source-p1terrain-r2','source-p1terrain','trial-p1-terrain/run-15','trial-p1-terrain/run-09','staging-p0','prep-p1','staging-p1-material-sample') for p in (ART/folder).rglob('*') if p.is_file()}
def worker():
    assert os.environ.get('WAYFARER_TRIAL280')=='MAIN280'
    from readonly import install
    install()
    p=Path(sys.argv[2]).resolve();assert p.is_relative_to(OUT.resolve()) and p.name=='trial'
    # The original driver is read-only. Ensure even its console subprocesses
    # have CREATE_NO_WINDOW; the existing Blender launcher does the same.
    original=subprocess.Popen
    def background(*a,**k):
        cmd=list(a[0])
        if '-Script' in cmd:
            i=cmd.index('-Script')+1
            assert Path(cmd[i]).resolve()==KIT/'w03p1_terrain.py'
            os.environ['WAYFARER_BLENDER_SCRIPT280']=cmd[i]
            cmd[i]=str(Path(__file__).parent/'blender_worker.py')
            a=(cmd,*a[1:])
        k['creationflags']=k.get('creationflags',0)|subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS
        return original(*a,**k)
    subprocess.Popen=background
    sys.argv=[str(KIT/'w03p1_trial_run.py'),'--work',str(p)]
    runpy.run_path(sys.argv[0],run_name='__main__')
def main():
    assert len(sys.argv)==1 and G.normal_token(G.kernel.GetCurrentProcess())
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    e=OUT/(datetime.datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:8]);e.mkdir(parents=True)
    before=snapshot();W(e/'inputs-before.json',before);production=B.snapshot();W(e/'production-before.json',production)
    # A prior attempt stopped on a system authorization process of unconfirmed
    # origin. Both executable manifests are asInvoker and have no RUNASADMIN
    # override; require a quiet observation interval before retrying.
    from verify_player_package import manifest
    for name in ('C:/Program Files/Blender Foundation/Blender 5.2/blender.exe','C:/Users/A/.cache/codex-runtimes/codex-primary-runtime/dependencies/native/powershell/pwsh.exe'):manifest(Path(name))
    for _ in range(10):G.require_no_authorization(G.processes(),e/'authorization-preflight.json');time.sleep(1)
    status=dict(task='MAIN280',evidence=str(e),state='prepared',pid=None,passed=False,gpu=False,installed=False,personalSaveAccessed=False)
    def record():W(e/'status.json',status);W(OUT/'run.json',status)
    env=os.environ.copy();env.update(WAYFARER_TRIAL280='MAIN280',PYTHONDONTWRITEBYTECODE='1',PYTHONPATH=str(Path(__file__).parent))
    def run(args,name,expected):
        with (e/(name+'.log')).open('wb') as log:
            p=subprocess.Popen(args,cwd=LAB,env=env,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS)
            status.update(pid=p.pid,state=name);record();print(name,p.pid,str(e),flush=True);owned=Owned(p.pid);start=time.monotonic();samples=0
            try:
                while p.poll() is None:
                    assert time.monotonic()-start<1800,'Trial timeout'
                    ps=G.processes();rows=G._last_process_metadata
                    owned.discover(rows)
                    for pid,(handle,birth) in owned.active().items():
                        assert G.normal_token(handle) and G.windows(pid)==0 and not G.endpoints(pid),(pid,ps.get(pid))
                    G.require_no_authorization(ps,e/'authorization.json',p.pid);samples+=1;time.sleep(.5)
            except BaseException:
                owned.stop()
                p.wait();raise
            finally:owned.close()
        W(e/(name+'-safety.json'),dict(normalToken=True,windows=0,endpoints=0,samples=samples,observedPids=owned.history,exitCode=p.returncode))
        status.update(pid=None);record();assert p.returncode==expected,(name,p.returncode,expected)
    try:
        run([sys.executable,'-B','-X','utf8',__file__,'--worker',str(e/'trial')],'author-trial',0)
        summary=R(e/'trial/reports/trial-summary.json')
        failures=[s['step'] for s in summary['steps'] if not s['ok']]
        assert failures==[],failures
        for s in summary['steps']:
            if s['step']=='checks':assert all(v['exit']==0 and v['passed']==13 for v in s['detail'].values())
            if s['step']=='extra':assert s['detail']['failed']==[]
        run([sys.executable,'-B','-X','utf8',str(KIT/'w03p1_compare_runs.py'),str(e/'trial'),str(ART/'trial-p1-terrain/run-15')],'compare',0)
        status.update(passed=True,state='cpu-completed',terrainAccepted=False)
    except BaseException as ex:status.update(state='failed',error=str(ex));raise
    finally:
        after=snapshot();changes={k:dict(before=before.get(k),after=after.get(k)) for k in before.keys()|after.keys() if before.get(k)!=after.get(k)}
        W(e/'input-changes.json',changes)
        status.update(pid=None,inputsUnchanged=not changes,productionUnchanged=B.snapshot()==production);record()
    print(json.dumps(status,ensure_ascii=False),flush=True)
if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1]=='--worker':worker()
    else:main()
