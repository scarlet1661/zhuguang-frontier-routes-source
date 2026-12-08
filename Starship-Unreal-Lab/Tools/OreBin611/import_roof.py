"""Create, reopen and compare the bin under its new private asset path."""
import itertools
import os
import sys
from pathlib import Path
import numpy as np

L=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(L/'Tools/Surface577'))
from diagnose import read,sha,write,module
from_root=L/'Tools'
sys.path.insert(0,str(from_root))
from Workflow.resource_budget import reserve

E=L/'Automation/Evidence/OreBin611'
H=L/'Automation/Work/Release382Assets'
out=E/'native'
r=read(E/'admission.json')
target=Path('Content/World428/OreBin611/Meshes/SM_W04_Mine_OreBin.uasset')
assert r['passed'] and sha(Path(r['fbx']))==r['sha256']
for material in r['materials']:
    rel=Path('Content')/(material.removeprefix('/Game/')+'.uasset')
    assert sha(H/rel)==sha(L/rel)
assert not (L/target).exists() and not (L/'Automation/stop-shipping-acceptance').exists()
guard=module('ore611guard',L/'Tools/World279/native.py')
guard.idle(H)
phases=('reopen',) if sys.argv[1:]==['--reopen'] else ('create','reopen')
if 'create' in phases:assert not (H/target).exists()
out.mkdir(exist_ok=True)
for phase in phases:
    assert not (out/(phase+'.json')).exists()
    env=dict(os.environ,WF611_LAB=str(L),WF611_PHASE=phase,WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
    args=[str(guard.base.ENGINE/'Binaries/Win64/UnrealEditor-Cmd.exe'),str(H/'HostProject.uproject'),
          '-run=pythonscript','-script='+str(Path(__file__).with_name('native.py')),*guard.FLAGS]
    with reserve('texture',timeout=60):code=guard.hidden(args,H,env,phase,out)
    assert code==0 and read(out/(phase+'.json'))['passed'],(phase,code)

expected=np.load(E/'native-expected.npz')
tri=expected['triangles'];centres=tri.mean(1)
used=set();pe=ue=0.;nd=1.
for section in read(out/'reopen.json')['sections']:
    rows=np.flatnonzero(expected['slots']==section['slot'])
    uv,norm,verts=(np.array(section[k]) for k in ['uv','normals','vertices'])
    for actual in np.array(section['indices']).reshape(-1,3):
        xyz=verts[actual]
        near=rows[np.max(np.abs(centres[rows]-xyz.mean(0)),axis=1)<.002]
        matches=[(i,list(order)) for i in near if i not in used for order in itertools.permutations(range(3))
                 if np.max(np.abs(tri[i,list(order)]-xyz))<.002]
        assert len(matches)==1,(section['slot'],xyz)
        i,order=matches[0];used.add(i)
        pe=max(pe,float(np.max(np.abs(tri[i,order]-xyz))))
        ue=max(ue,float(np.max(np.abs(expected['uv'][i,order]-uv[actual]))))
        a,b=norm[actual],expected['normals'][i,order]
        nd=min(nd,float(np.min((a*b).sum(1)/(np.linalg.norm(a,axis=1)*np.linalg.norm(b,axis=1)))))
assert len(used)==r['new'] and ue<.001 and nd>.999
assert all(sha(Path(r[k]['path']))==r[k]['sha256'] for k in ('oldVisual','oldQuery'))
write(out/'verified.json',dict(passed=True,reopened=True,triangles=len(used),positionErrorCm=pe,
    maxUvDifference=ue,normalMinimumDot=nd,asset=target.as_posix(),sha256=sha(H/target),installed=False,gpuVerified=False))
print('Verified native reopen:',len(used),'triangles, position/UV/normal:',pe,ue,nd)
