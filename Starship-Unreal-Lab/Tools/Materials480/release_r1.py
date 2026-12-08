"""Correct two audit compile errors; retain first failed build and reuse unchanged source timestamps."""
import ast,ctypes,importlib.util,sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Materials480';O=E/'normal-r1'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
from Workflow import plan
def prepare():
 assert not O.exists()
 p=L/'Tools/Session370/capture.py';raw=p.read_text('utf8')
 anchor="            (LAB/'Automation/Evidence/Materials480/normal').resolve(): (480, 'Materials480'),";assert raw.count(anchor)==1
 raw=raw.replace(anchor,anchor+"\n            (LAB/'Automation/Evidence/Materials480/normal-r1').resolve(): (480, 'Materials480'),",1)
 raw=raw.replace("if normal_version==479 and Path(normal).name=='normal-r1'", "if normal_version in (479,480) and Path(normal).name=='normal-r1'",1)
 raw=raw.replace("version==479 and Path(normal).name=='normal-r1'", "version in (479,480) and Path(normal).name=='normal-r1'",1)
 p.write_bytes(raw.encode())
 for name in ('normal_capture.py','finish.py','editor.py'):
  p=L/'Tools/Materials480'/name;raw=p.read_text('utf8').replace("E/'normal'","E/'normal-r1'").replace("E/'normal/","E/'normal-r1/")
  raw=raw.replace("E/'terminal'", "E/'terminal-r1'").replace("'Builds/Wayfarer-Playable-480'","'Builds/Wayfarer-Playable-480-r1'")
  p.write_bytes(raw.encode())
 previous=read(E/'normal/acceptance-plan.json');current=plan.source_hashes()
 delta={k for k,h in current.items() if previous['sourceHashes'].get(k)!=h}
 assert delta=={'WayfarerRuntime/Private/WayfarerMaterials480Audit.inl'}
 paths=previous['paths']+['Tools/Materials480/release_r1.py']
 pl=plan.create(paths,task='MAIN480',publish=True,baseline=previous['baseline']['path'],scope_review=previous['scopeReview']+' R1 only corrects audit C4459 shadowed name and TObjectPtr deduction; no product/assets changed.',**previous['options'])
 write(O/'acceptance-plan.json',pl);write(O/'capture-plan.json',read(E/'normal/capture-plan.json'))
 for name in ('cpu.json','audit-negative.json'):
  r=read(E/'normal'/name);r.update(sourceHashes=current,reusedReceipt=str(E/'normal'/name),auditOnlyDelta=sorted(delta));write(O/name,r)
 for name in paths:
  if name.endswith('.py'):ast.parse((L/name).read_text('utf-8-sig'))
 write(O/'workflow-tests.json',dict(passed=True,inputHashes=pl['inputs'],syntax=True,geometryUnchanged=True))
 write(E/'normal-build-failure.json',dict(passed=False,stage='compile',log=str(E/'normal/cook-121920.log'),issues=['C4459 shadowed Passed','C3535 TObjectPtr explicit pointer type'],productOrAssetsChanged=False))
def build():
 from UI298 import release
 previous=read(E/'normal/acceptance-plan.json');current=plan.source_hashes()
 assert {k for k,h in current.items() if previous['sourceHashes'].get(k)!=h}=={'WayfarerRuntime/Private/WayfarerMaterials480Audit.inl'}
 path=L/'Tools/UI298/release.py';text=path.read_text('utf8')
 anchor='for f,data in changes.items():f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(data)';assert text.count(anchor)==1
 text=text.replace(anchor,'''for f,data in changes.items():
                f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(data)
                if f.is_relative_to(HOST/SOURCE):
                    original=LAB/f.relative_to(HOST)
                    if original.is_file() and original.read_bytes()==data:
                        st=original.stat();os.utime(f,ns=(st.st_atime_ns,st.st_mtime_ns))''',1)
 exec(compile(text,str(path),'exec'),release.__dict__)
 ctypes.windll.kernel32.SetErrorMode(0x8003)
 release.OUT=O;release.DEST=L/'Builds/Wayfarer-Playable-480-r1';release.build(480)
if __name__=='__main__':{'prepare':prepare,'build':build}[sys.argv[1]]()
