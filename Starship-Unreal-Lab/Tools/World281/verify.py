"""Read-only acceptance of f6fdcd0 candidate, reusing MAIN280 geometry."""
import os,sys,json,hashlib,subprocess,time,runpy,ctypes
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(LAB/'Tools/World280'))
from trial import ART,B,G,R,W,sha
from owned import Owned
OUT=LAB/'Automation/Evidence/MiningPackage281-20261101'
PKG=ART/'candidate-p1-terrain-r2';KIT=ART/'source-p1terrain-r2'
WORK=Path(R(LAB/'Automation/Evidence/MiningTrial280-20261101/run.json')['evidence'])/'trial'
SHA='15645308bf5681717b2bcbd5cd575b2a95f1418b4edbe46f2bcb8fe76aa18916'

def snapshot():
    return {str(p):sha(p) for d in (PKG,KIT,ART/'staging-p0',ART/'prep-p1',ART/'staging-p1-material-sample',WORK,ART/'trial-p1-terrain/run-09') for p in d.rglob('*') if p.is_file()}

def worker():
    from readonly import install
    install()
    original=subprocess.Popen
    def quiet(*a,**k):
        k['creationflags']=k.get('creationflags',0)|subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS
        return original(*a,**k)
    subprocess.Popen=quiet
    sys.argv=[str(KIT/'w03p1_candidate_rerun.py'),'--package',str(PKG),'--work',str(WORK),'--reuse','--reference',str(ART/'trial-p1-terrain/run-09'),'--report',str(OUT/'author-rerun.json')]
    runpy.run_path(sys.argv[0],run_name='__main__')

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    assert not (OUT/'status.json').exists(),'Existing run must be inspected, not overwritten'
    assert sha(PKG/'SHA256SUMS')==SHA
    entries=[line.split('  ',1) for line in (PKG/'SHA256SUMS').read_text('utf-8').splitlines() if line.strip()]
    actual={p.relative_to(PKG).as_posix() for p in PKG.rglob('*') if p.is_file()}
    expected={name for digest,name in entries}|{'SHA256SUMS'}
    assert len(entries)==81 and actual==expected
    assert all(sha(PKG/name)==digest for digest,name in entries)
    W(OUT/'package-inventory.json',dict(sha256sums=SHA,hashedFiles=len(entries),totalFiles=len(actual),missing=[],extra=[],bad=[],deliveryCountCorrection='81 hashed payload files + SHA256SUMS = 82 total; initial literal 81-total preflight stopped before any child execution. Package contents are complete.'))
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    production=B.snapshot();inputs=snapshot();W(OUT/'inputs-before.json',inputs);W(OUT/'production-before.json',production)
    state=dict(task='MAIN281',passed=False,pid=None,reusedWork=str(WORK),gpu=False,installed=False)
    p=None;owned=None;env=os.environ.copy();env.update(PYTHONDONTWRITEBYTECODE='1',PYTHONPATH=str(LAB/'Tools/World280'),WAYFARER_TRIAL280='MAIN280')
    try:
        assert G.normal_token(G.kernel.GetCurrentProcess());G.require_no_authorization(G.processes(),OUT/'authorization.json')
        with (OUT/'author-rerun.log').open('wb') as log:
            p=subprocess.Popen([sys.executable,'-B','-X','utf8',str(Path(__file__).resolve()),'worker'],env=env,stdout=log,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS)
            owned=Owned(p.pid);state['pid']=p.pid;W(OUT/'status.json',state);start=time.monotonic();print('Read-only candidate checks',p.pid,flush=True)
            while p.poll() is None:
                assert time.monotonic()-start<600
                ps=G.processes();owned.discover(G._last_process_metadata)
                for pid,(handle,birth) in owned.active().items():assert G.normal_token(handle) and G.windows(pid)==0 and not G.endpoints(pid)
                G.require_no_authorization(ps,OUT/'authorization.json',p.pid);time.sleep(.5)
            assert p.returncode==0,p.returncode
        result=R(OUT/'author-rerun.json');assert len(result['steps'])==7 and all(x['ok'] for x in result['steps'])
        state.update(passed=True,normalToken=True,windows=0,endpoints=0,personalSaveAccessed=False)
    except BaseException as ex:state['error']=str(ex);raise
    finally:
        if p and p.poll() is None:
            if owned:owned.stop()
            p.wait()
        if owned:owned.close()
        after=snapshot();changed={k:[inputs.get(k),after.get(k)] for k in set(inputs)|set(after) if inputs.get(k)!=after.get(k)}
        state.update(pid=None,inputsUnchanged=not changed,productionUnchanged=B.snapshot()==production)
        W(OUT/'input-changes.json',changed);W(OUT/'status.json',state)
    assert state['inputsUnchanged'] and state['productionUnchanged'];print('Seven author steps passed; all protected inputs unchanged',flush=True)

if __name__=='__main__':worker() if len(sys.argv)>1 and sys.argv[1]=='worker' else main()
