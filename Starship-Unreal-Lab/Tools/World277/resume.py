"""Resume only interrupted read-only checks; never rebuild or overwrite trial meshes."""
from pathlib import Path
import sys,json,subprocess,os,time,ctypes
from owned import Owned
import trial as T
R,W,sha=T.R,T.W,T.sha
E=T.OUT/'20261031-232329-155a01cf';WORK=E/'trial'

def run(args,label,expected):
 env=os.environ.copy();env['PYTHONDONTWRITEBYTECODE']='1'
 with (E/(label+'.log')).open('wb') as f:
  p=subprocess.Popen(args,cwd=T.LAB,env=env,stdin=subprocess.DEVNULL,stdout=f,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS)
  owned=Owned(p.pid);start=time.monotonic();samples=0
  print(label,p.pid,flush=True)
  try:
   while p.poll() is None:
    assert time.monotonic()-start<900
    ps=T.G.processes();owned.discover(T.G._last_process_metadata)
    for pid,(h,birth) in owned.active().items():assert T.G.normal_token(h) and T.G.windows(pid)==0 and not T.G.endpoints(pid)
    T.G.require_no_authorization(ps,E/(label+'-authorization.json'),p.pid);samples+=1;time.sleep(.5)
  except BaseException:owned.stop();p.wait();raise
  finally:owned.close()
 W(E/(label+'-safety.json'),dict(exitCode=p.returncode,samples=samples,normalToken=True,windows=0,endpoints=0,pidCreationIdentity=True))
 assert p.returncode==expected,(label,p.returncode)

def main():
 assert T.G.normal_token(T.G.kernel.GetCurrentProcess());ctypes.windll.kernel32.SetErrorMode(0x8003)
 old=R(E/'inputs-before.json');before=T.snapshot();changes={k for k in before.keys()|old.keys() if before.get(k)!=old.get(k)}
 # Claude concurrently added analysis/docs; the generator, checker and frozen
 # inputs used to produce these meshes must remain identical to the launch.
 assert all(k.startswith('source-p1terrain\\analysis-') or k in ('source-p1terrain\\TRIAL-RESULTS.md','source-p1terrain\\w03p1_ramp_fade.py') for k in changes),changes
 W(E/'concurrent-author-changes.json',dict(paths=sorted(changes),frozenPackagesChanged=False,trialGeneratorOrCheckerChanged=False))
 production=T.B.snapshot();meshes={str(p):sha(p) for p in (WORK/'fbx').glob('*.fbx')};assert len(meshes)==24
 s=dict(task='MAIN277',evidence=str(E),state='resuming-read-only-checks',pid=os.getpid(),passed=False,gpu=False,installed=False,personalSaveAccessed=False)
 W(T.OUT/'run.json',s)
 try:
  for lod in range(3):
   assert all(c['ok'] for c in R(WORK/f'reports/lodcheck-proposed-LOD{lod}.json')['checks'] if c.get('enforced',True))
  run([sys.executable,'-B','-X','utf8',str(T.KIT/'w03p1_compare_runs.py'),str(WORK),str(T.ART/'trial-p1-terrain/run-09')],'compare-resumed',0)
  for mut in ('none','border','height','pitface'):
   report=WORK/'reports'/('trialcheck.json' if mut=='none' else 'trialcheck-neg-'+mut+'.json')
   assert not report.exists()
   run([sys.executable,'-B','-X','utf8',str(T.KIT/'w03p1_trialcheck.py'),'--fbx',str(WORK/'fbx'),'--prep',str(T.ART/'prep-p1'),'--p0',str(T.ART/'staging-p0'),'--root',str(T.LAB.parent),'--report',str(report),'--mutate',mut],'extra-'+mut,1)
   failed=[c['check'] for c in R(report)['checks'] if c.get('enforced',True) and not c['ok']]
   wanted={'none':'heightVsLod0','border':'borderIdentity','height':'heightVsLod0','pitface':'pitFaceAngle'}[mut]
   assert wanted in failed,(mut,failed)
  s.update(passed=True,state='completed-with-known-far-error',terrainAccepted=False)
 except BaseException as ex:s.update(state='failed-resumed',error=str(ex));raise
 finally:
  s.update(pid=None,inputsUnchanged=T.snapshot()==before,productionUnchanged=T.B.snapshot()==production,trialMeshesUnchanged=all(sha(Path(p))==h for p,h in meshes.items()),concurrentAuthorChangesRecorded=True)
  W(E/'resume-status.json',s);W(T.OUT/'run.json',s)
 print(json.dumps(s,ensure_ascii=False),flush=True)
if __name__=='__main__':main()
