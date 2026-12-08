"""Independent old/new LOD0 contact comparison against the unchanged source assembly."""
import functools,importlib.util,time
import numpy as np
from prepare import L,E,P,read,sha,write

def module(name,path):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
raw=module('raw_contact596',P/'source/fbx_raw.py');raw.parse_fbx=functools.lru_cache(maxsize=5)(raw.parse_fbx)
geo=module('geo_contact596',P/'source/d03_geom.py')
C=read(E/'cpu.json');manifest=read(L/'SourceData/import-manifest.json');allparts={p['id']:p for p in manifest['parts'] if p['kind']=='visual'}
z=np.load(E/'expected.npz');cached={};current={};pairs=set();results=[];failures=[]
installed={}
for folder,receipt in [('Workbay589','cpu.json'),('Workbay591','current-compatibility.json'),('Pump592','cpu.json'),('Workbay594','cpu.json')]:
    root=L/'Automation/Evidence'/folder;info=read(root/receipt);prior=np.load(root/'expected.npz')
    ids=info['activeParts'] if folder=='Workbay591' else info['groups']['main']['parts'] if folder=='Pump592' else list(info['parts'])
    for pid in ids:
        assert pid not in installed
        installed[pid]=prior[pid+'_0_p']+allparts[pid]['origin']
def vt(tr):
    v,ix=np.unique(tr.reshape(-1,3),axis=0,return_inverse=True);return v,ix.reshape(-1,3)
for pid,p in C['parts'].items():
    cached[pid]=vt(z[pid+'_old_p']+p['origin']);current[pid]=vt(z[pid+'_0_p']+p['origin'])
    lo=np.array(p['boundsMin']);hi=np.array(p['boundsMax'])
    for qid,q in allparts.items():
        if qid==pid:continue
        if np.all(np.array(q['boundsMin'])<=hi+1.5) and np.all(np.array(q['boundsMax'])>=lo-1.5):pairs.add(tuple(sorted((pid,qid))))
def original(pid):
    if pid not in cached:
        if pid in installed:
            cached[pid]=vt(installed[pid]);return cached[pid]
        p=allparts[pid];m=raw.model_mesh(L/'SourceData/FBX'/p['fbx'],pid)
        v=np.array(m['vertices'])*[100,-100,100]+p['origin'];polys=m['polygons']
        t=np.array([[poly[0],poly[i],poly[i+1]] for poly in polys for i in range(1,len(poly)-1)])
        cached[pid]=(v,t)
    return cached[pid]
for index,(a,b) in enumerate(sorted(pairs)):
    av,at=original(a);bv,bt=original(b);na,nta=current.get(a,(av,at));nb,ntb=current.get(b,(bv,bt))
    old=geo.relation(av,at,bv,bt);new=geo.relation(na,nta,nb,ntb)
    issue=None
    if geo.cls(old)=='contact' and geo.cls(new)!='contact' and (new is None or new['minDistCm']>.05):issue='lost-original-contact'
    if geo.cls(old)!='contact' and geo.cls(new)=='contact':issue='new-contact-or-intersection'
    row=dict(a=a,b=b,before=old,after=new,issue=issue);results.append(row)
    if issue:failures.append(row)
    if index%25==0:print(f'Contact delta {index+1}/{len(pairs)}, flagged {len(failures)}',flush=True)
write(E/'contacts.json',dict(passed=not failures,scope='LOD0 contacts at all source assembly neighbors within 1.5 cm; MAIN589/591/592/594 installed geometry substituted before old/new comparison',pairs=results,flagged=failures,currentGeometryUsed=sorted({a for pair in pairs for a in pair if a in installed}),originalManifestSHA=sha(L/'SourceData/import-manifest.json'),lowerLODContact='Author frozen evidence retained; native three-LOD geometry checked separately',installed=False))
print('Contact comparison complete:',len(results),'pairs;',len(failures),'flags')
