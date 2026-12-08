"""Readonly independent P1-A geometry/native-plan review. Frozen inputs never written."""
from pathlib import Path
import sys,json,hashlib,importlib.util,collections
sys.dont_write_bytecode=True
import numpy as np
LAB=Path(__file__).resolve().parents[1];ROOT=LAB.parent
PKG=ROOT/'Starship-Interior/artifacts/gameplay-art/ART-GP-010-K01-defense-grey-v1/staging-p1-material'
OUT=LAB/'Automation/Evidence/Turret250-20261030'
sp=importlib.util.spec_from_file_location('m248',LAB/'Tools/Review-Turret248.py');M=importlib.util.module_from_spec(sp);sp.loader.exec_module(M)
J=M.J;sha=M.sha
def W(n,v):(OUT/n).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n','utf-8')
def tri_counter(v,t):return collections.Counter(tuple(sorted(tuple(round(float(x),4) for x in p) for p in tri)) for tri in v[t])
def main():
    frozen=J(OUT/'package-before.json');assert len(frozen)==75 and all(sha(PKG/p)==h for p,h in frozen.items())
    checks=[];rows=[]
    def ck(n,b,d=None):checks.append(dict(name=n,passed=bool(b),detail=d))
    for part in J(PKG/'data/parts-lod.json')['parts']:
        old=M.F.component(ROOT/part['p0Fbx']);ov=old['vertices']*[1,-1,1];ot=tri_counter(ov,old['triangles'])
        for lod,file in part['files'].items():
            f=PKG/file;m=M.F.component(f);v=m['vertices']*[1,-1,1];t=m['triangles'];tc=tri_counter(v,t);added=tc-ot;removed=ot-tc
            expected_change=part['part']=='yaw' and lod=='LOD0'
            if expected_change:
                # P0 rest box is x 60..72, y +-17, z 6.5..15.3 in yaw-local cm.
                points=np.array([p for tri in list(added)+list(removed) for p in tri]);lo=np.array([60,-17,6.5]);hi=np.array([72,17,15.3])
                ck(file+' only inward rest chamfer',len(t)-len(old['triangles'])==32 and len(removed)==12 and np.all(points>=lo-.0001) and np.all(points<=hi+.0001),dict(removedTriangles=sum(removed.values()),addedTriangles=sum(added.values()),changedBounds=[points.min(0).tolist(),points.max(0).tolist()]))
            else:ck(file+' P0 geometry exact',tc==ot)
            ck(file+' unit and axis',m['global']['UnitScaleFactor']==[1.0] and np.allclose(m['lcl']['Lcl Rotation'],[0,0,180]))
            ck(file+' material roles',set(m['triMaterial'])<=set(['armour','structure','machined','recess']))
            rows.append(dict(id=part['part'],lod=int(lod[-1]),file=f.name,name=f.stem,sha256=sha(f),bounds=[v.min(0).tolist(),v.max(0).tolist()],triangles=len(t),usedMaterials=sorted(set(m['triMaterial']))))
    interfaces=J(PKG/'data/interfaces-p1.json')
    for i,case in enumerate(interfaces['oracle']['cases']):
        j=case['joints'];r,t=M.hierarchy(j['yawDeg'],j['armDeg'],j['carrierPitchDeg'])['barrels'];origin=np.array(M.SITES[case['site']]['originUeCm'])
        for name,ex in case['muzzles'].items():
            loc=interfaces['G2']['muzzleSockets'][name]['ue'];err=max(np.max(np.abs(r@loc+t+origin-ex['positionCm'])),np.max(np.abs(r[:,0]-ex['directionUE'])))
            ck('oracle '+str(i)+'/'+name,float(err)<.001,float(err))
    bindings=J(PKG/'data/material-binding.json')
    for s in bindings['slots']:ck('existing material '+s['slot'],sha(ROOT/s['sourceFile'])==s['sourceHash'])
    W('native-plan.json',dict(task='MAIN250',meshes=rows,assembly=J(PKG/'data/assembly-p1.json'),sites=M.SITES,interfaces=interfaces,bindings=bindings,decals=J(PKG/'data/hazard-decals.json')))
    W('independent.json',dict(passed=all(x['passed'] for x in checks),checks=checks,scope='CPU raw FBX triangles and independent hierarchy; GPU not run'))
    assert all(sha(PKG/p)==h for p,h in frozen.items())
    print(json.dumps(dict(checks=len(checks),failed=[x for x in checks if not x['passed']]),ensure_ascii=False))
if __name__=='__main__':main()
