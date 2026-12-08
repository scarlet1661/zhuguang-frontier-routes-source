"""Install the accepted source composition and exact imported assets, with rollback."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];T=Path(__file__).parent;E=L/'Automation/Evidence/Vessel464'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha,sources
S=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime'
n=read(E/'native-current.json');r=read(E/'review.json')
assert n['passed'] and n['hostRestored'] and r['nativeIncrementPassed']
assert sources()==n['productionSourceHashes'],'Source changed after native acceptance; inspect before integration'
changes={}
for name,h in r['sourceHashes'].items():
 p=T/name;assert sha(p)==h
 target=S/p.relative_to(T/'candidate')
 if not target.exists() or sha(target)!=h:changes[target]=p
a=read(E/'ordinary-assets.json')
for row in [*a['meshes'],a['bindings']]:
 p=Path(row['source']);assert sha(p)==row['sha256']
 q=L/row['target'];assert q.is_relative_to(L/'Content')
 assert not q.exists() or sha(q)==row['sha256'],'Existing asset differs: '+str(q)
 if not q.exists():changes[q]=p
assert not (E/'source-integration.json').exists(),'Integration already recorded'
rows=[]
for q,p in changes.items():
 old=q.read_bytes() if q.exists() else None
 backup=E/'production-before'/q.relative_to(L)
 if old is not None:backup.parent.mkdir(parents=True,exist_ok=True);backup.write_bytes(old)
 rows.append(dict(path=str(q),source=str(p),beforeSHA256=sha(q) if old is not None else None,
                  rollback=str(backup) if old is not None else None,afterSHA256=sha(p)))
write(E/'source-integration-plan.json',dict(task='MAIN464',files=rows))
for row in rows:
 q=Path(row['path']);assert (sha(q) if q.exists() else None)==row['beforeSHA256']
 q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(Path(row['source']).read_bytes())
 assert sha(q)==row['afterSHA256']
write(E/'source-integration.json',dict(task='MAIN464',sourceIntegrated=True,assetsStaged=True,files=rows,
 sourceHashes=sources(),desktopInstalled=False,editorBinaryUpdated=False,personalSaveAccessed=False))
print({'sourceAndAssetFiles':len(rows),'desktopInstalled':False})
