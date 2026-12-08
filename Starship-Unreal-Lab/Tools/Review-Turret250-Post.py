"""Independent native geometry/section validation and bounded read-only GPU gate."""
from pathlib import Path
import sys,json,importlib.util,collections,time,math
sys.dont_write_bytecode=True
import numpy as np
LAB=Path(__file__).resolve().parents[1];sys.path.insert(0,str(LAB/'Tools'));OUT=LAB/'Automation/Evidence/Turret250-20261030'
def load(name,path):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
M=load('r250',LAB/'Tools/Review-Turret250.py')
def gate():
    G=load('g250',LAB/'Tools/Verify-ShippingRuntime.py');r=dict(task='MAIN250',state='checking',gpuLaunched=False,threshold=15,requiredLowSeconds=20,samples=[]);reader=G.GpuLoad();low=None;start=time.monotonic()
    try:
        for _ in range(25):
            snap=G.processes();players=G.player_activity(snap)
            if players:r.update(state='deferred-player-active',players=players);break
            if 'consent.exe' in snap.values():r.update(state='deferred-authorization-active');break
            time.sleep(1);sample=reader.sample();r['samples'].append(sample);now=time.monotonic()
            if sample['externalBusyPercent']<=15:
                if low is None:low=now
                if now-low>=20:r['state']='ready';break
            else:low=None
        if r['state']=='checking':r['state']='deferred-no-sustained-idle'
    finally:reader.close();M.W('gpu-gate.json',r)
    print(json.dumps(dict(state=r['state'],samples=len(r['samples']),minBusy=min((x['externalBusyPercent'] for x in r['samples']),default=None),maxBusy=max((x['externalBusyPercent'] for x in r['samples']),default=None))),flush=True)
def buffers():
    ptr=M.J(OUT/'native-run.json');assert ptr['state']=='completed';ev=Path(ptr['evidence']);checks=[];bindings={s['slot']:s['asset'] for s in M.J(M.PKG/'data/material-binding.json')['slots']}
    for spec in M.J(OUT/'native-plan.json')['meshes']:
        src=M.M.F.component(M.PKG/'fbx'/spec['file']);sv=src['vertices']*[1,-1,1]
        key=lambda tri:tuple(sorted(tuple(np.round(sv[i],3)) for i in tri))
        expected=collections.Counter((key(tri),bindings[mat]) for tri,mat in zip(src['triangles'],src['triMaterial']))
        for phase in ('create','reload'):
            data=M.J(ev/(phase+'-'+spec['name']+'-render.json'));v=np.array(data['verticesCm']);t=np.array(data['triangles']).reshape(-1,3);n=np.array(data['normals']);d=np.linalg.norm(v[:,None]-sv[None],axis=2);ids=d.argmin(1);maxerr=float(d.min(1).max());actual=collections.Counter();offset=0
            for section in data['sections']:
                material=section['material'].split('.')[0]
                for tri in t[offset:offset+section['triangles']]:actual[(key(ids[tri]),material)]+=1
                offset+=section['triangles']
            cross=np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]]);cross/=np.linalg.norm(cross,axis=1)[:,None];n/=np.linalg.norm(n,axis=1)[:,None];dot=-np.sum(cross*n[t].mean(1),axis=1)
            checks.append(dict(file=spec['file'],phase=phase,maxVertexErrorCm=maxerr,trianglesAndFaceMaterialsExact=actual==expected,minOutwardNormalDot=float(dot.min()),passed=maxerr<.001 and actual==expected and float(dot.min())>.9))
    M.W('native-buffer-review.json',dict(passed=all(x['passed'] for x in checks),checks=checks));print(json.dumps(dict(checks=len(checks),failures=[x for x in checks if not x['passed']]),ensure_ascii=False))
if __name__=='__main__':
    if sys.argv[1:]==['gate']:gate()
    elif sys.argv[1:]==['buffers']:buffers()
    else:raise ValueError('fixed actions only')
