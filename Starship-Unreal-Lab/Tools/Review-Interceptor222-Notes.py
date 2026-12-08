"""Fixed read-only MAIN221 documentation supplement review; no engine/GPU."""
from pathlib import Path
import importlib,json,hashlib
import numpy as np
V=importlib.import_module('Verify-Interceptor221')
P=V.ART.parent/'staging-p1-notes'
EXPECTED='7aeb0f226c8752909a59b977b2fc993963d94d9cf432c9c71702aed5fd7e706d'

def main():
    V.guard();assert V.sha(P/'SHA256SUMS.txt')==EXPECTED
    files={}
    for line in (P/'SHA256SUMS.txt').read_text('utf-8-sig').splitlines():
        h,r=line.split(maxsplit=1);r=r.lstrip('*')
        assert (P/r).resolve().is_relative_to(P.resolve()) and r not in files
        assert V.sha(P/r)==h;files[r]=h
    assert len(files)==5 and set(files)|{'SHA256SUMS.txt'}=={q.relative_to(P).as_posix() for q in P.rglob('*') if q.is_file()}
    rows=[s.rsplit('\t',1) for s in (P/'FILELIST.txt').read_text('utf-8-sig').splitlines()]
    assert len(rows)==4 and {r for r,n in rows}==set(files)-{'FILELIST.txt'}
    assert all((P/r).stat().st_size==int(n) for r,n in rows)
    a,meshes=V.geom();notes=V.read(P/'interface-notes.json');c=notes['corrections'];checks=[]
    def ck(name,b):checks.append(dict(name=name,passed=bool(b)))
    ck('exact engineering receipt',V.sha(V.LAB/'Docs/ArtContracts/ART-GP-007-P1-main221-engineering.json')==notes['engineeringReceipt']['sha256'])
    for key,m in meshes.items():
        r=c[0]['measuredNodes'][key]
        for field,prop,default in [('LclTranslation','Lcl Translation',[0,0,0]),('LclRotationDeg','Lcl Rotation',[0,0,0]),('LclScaling','Lcl Scaling',[1,1,1])]:
            ck(key+' '+field,np.allclose(r[field],m['lcl'].get(prop,default),rtol=0,atol=1e-5))
        ck(key+' units',r['UnitScaleFactor']==m['global']['UnitScaleFactor'][0]==1)
        for name,prefix in [('up','Up'),('front','Front'),('coord','Coord')]:
            ck(key+' '+name+' axis',r['axes'][name]==[m['global'][prefix+'Axis'][0],m['global'][prefix+'AxisSign'][0]])
        s=a['components'][key];t=np.array(s['localTransform']['translationCm']);parent=s.get('attachedTo');e=c[1]['components'][key]
        ck(key+' root translation',parent==e['attachedTo'] and np.allclose(t,e['assemblyRootTranslationCm'],rtol=0,atol=1e-6))
        ck(key+' parent-local conversion',e['parentLocalTranslationCm'] is None if parent is None else np.allclose(t-a['components'][parent]['localTransform']['translationCm'],e['parentLocalTranslationCm'],rtol=0,atol=1e-6))
    markers=V.read(V.ART/'markers.json')['markers']
    for key,r in c[2]['thrustMarkers'].items():
        m=markers[key];ck(key+' exhaust / force',np.allclose(r['exhaustDirection(forward)'],m['forward']) and np.allclose(r['thrustForceDirection'],-np.array(m['forward'])))
        ck(key+' position',np.allclose(r['positionCm'],m['positionCm']))
    boxes=V.read(V.ART/'collision-proposal.json')['boxes'];extents=[]
    signs=np.array([[x,y,z] for x in (-1,1) for y in (-1,1) for z in (-1,1)])
    for b in boxes:
        axes=np.array([b['axes'][k] for k in ('x','y','z')]).T
        verts=(signs*np.array(b['halfExtentCm']))@axes.T+b['centreCm']
        extents.append((b,verts.min(0),verts.max(0)))
    w=next((lo,hi) for b,lo,hi in extents if b['id']=='weapon_body');q=c[3]['notCoveredInOpenProposal']
    lowest=min(lo[2] for b,lo,hi in extents);receipt=V.read(V.LAB/'Docs/ArtContracts/ART-GP-007-P1-main221-engineering.json')
    measured={'doorsAt90LowestZCm':receipt['mechanism']['openLowestZCm'],'weaponBodyBoxMinZCm':w[0][2],'lowestBoxBottomZCm':lowest,'doorDepthBelowBoxesCm':lowest-receipt['mechanism']['openLowestZCm'],'deployedMuzzleXCm':markers['muzzle_l']['deployedCandidateCm'][0],'weaponBodyBoxMaxXCm':w[1][0],'barrelLengthOutsideBoxCm':markers['muzzle_l']['deployedCandidateCm'][0]-w[1][0]}
    for key,value in measured.items():ck('collision scope '+key,abs(q[key]-value)<.001)
    ck('author flags preserved',notes['flags']['prototypeOnly'] and not any(notes['flags'][k] for k in ['finalGameplayDimensions','unrealVerified','gpuVerified','installed']))
    V.guard();assert all(V.sha(P/r)==h for r,h in files.items()) and V.sha(P/'SHA256SUMS.txt')==EXPECTED
    result=dict(task='MAIN222',passed=all(c['passed'] for c in checks),notesSha256=EXPECTED,sourceManifestSha256=V.MANIFEST,files=files,checks=checks,measuredCollisionCm=measured,repairItems=[],gpuExecuted=False,installed=False,productionUnchanged=True,personalSaveAccessed=False,toolCorrection='FBX default identity translation/scaling may be omitted; initial inspection KeyError was a reader assumption, not an author defect.')
    V.write(V.OUT/'notes-review.json',result)
    print(json.dumps(dict(passed=result['passed'],checks=len(checks),failed=[c for c in checks if not c['passed']]),ensure_ascii=False))
    assert result['passed']

if __name__=='__main__':main()
