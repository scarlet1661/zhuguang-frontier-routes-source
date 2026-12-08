"""Read-only admission of the two berth foundations, including the measured datum."""
import hashlib,json,sys
from pathlib import Path
import numpy as np
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Surface577/supports'
sys.path[:0]=[str(L/'Tools'),str(L/'Tools/Rock568')]
from Mine563.review import unpack,freeze,expected_native
from Foundation574.admit import box_contacts
read=lambda p:json.loads(p.read_bytes())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):
    p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(d,ensure_ascii=False,indent=2)+'\n').encode())

def main():
    P=Path(sys.argv[1]).resolve();identity=sys.argv[2];O=E/P.name
    assert not (O/'cpu.json').exists()
    count=freeze(P,identity);asm=read(P/'assembly.json');rows=asm['rows']
    assert len(rows)==2 and {r['id'] for r in rows}=={'belt_mine/pad577/baseN','belt_mine/pad577/baseS'}
    assert sha(L.parent/asm['contract']['path'])==asm['contract']['sha256']
    correction=read(L/'Docs/ArtContracts/ART-WORLD-14-pad-supports-main577-floor.json')
    bottom=correction['actual']['padBottomCm'];target=correction['correctedBearingTopCm']
    protected=read(L/'Automation/Evidence/Environment571/protection.json')['originalKeepClearCm']
    parts=[];proof=[]
    for row in rows:
        f=P/row['fbx'];assert sha(f)==row['fbxSha256'];a=unpack(f);ts=a['tris']
        assert len(ts)==row['triangles'] and a['names']==['MI_W11_MineFrame']
        assert row['scale']==1 and np.array_equal([row[k] for k in ('xAxisUe','yAxisUe','zAxisUe')],np.eye(3))
        site=ts[:,:,[1,0,2]]+np.array(row['locationUeCm']);lo=site.min((0,1));hi=site.max((0,1))
        assert np.isfinite(a['uv']).all() and np.isfinite(a['normals']).all()
        assert np.linalg.norm(np.cross(ts[:,1]-ts[:,0],ts[:,2]-ts[:,0]),axis=1).min()>1e-7
        assert lo[0]>=-6500 and hi[0]<=6500 and lo[2]>=-650 and hi[2]<=-214.9
        assert np.min(np.abs(site[:,:,1]))>=4700 and np.max(np.abs(site[:,:,1]))<=5900
        checks=[]
        for key,box in protected.items():
            hits=box_contacts(site,np.array(box['min']),np.array(box['max']))
            assert not len(hits),(row['id'],key,len(hits));checks.append(key)
        witness=[]
        for w in row['axisWitnesses']:
            raw=np.array(w['rawFbxCm']);actual=raw[[1,0,2]]+row['locationUeCm']
            assert np.abs(actual-w['siteUeCm']).max()<.002
            assert np.min(np.linalg.norm(ts.reshape(-1,3)-raw,axis=1))<.002
            witness.append(w['extremeOfPieceLocalUe'])
        # The six actual top contact corners cannot extend beyond the amended pad underside.
        overlap=float(hi[2]-bottom);datum_ok=bool(abs(hi[2]-target)<.002 and 0<=overlap<=.1)
        native,nt=expected_native(a);expected=O/(row['mesh']+'.npz')
        expected.parent.mkdir(parents=True,exist_ok=True);np.savez_compressed(expected,**native)
        parts.append(dict(name=row['mesh'],source=str(f),sourceSHA=sha(f),candidate=row['suggestedAsset'],
            baseline='/Game/World428/Foundation574/Meshes/SM_W14_MotherRock',slots=a['names'],materials=[row['material']],
            triangles=len(ts),fullPrecisionUV=True,nativeMin=nt.min((0,1)).tolist(),nativeMax=nt.max((0,1)).tolist(),
            expectedFile=str(expected),expectedSHA=sha(expected)))
        proof.append(dict(id=row['id'],triangles=len(ts),bounds=[lo.tolist(),hi.tolist()],protectedClear=checks,
            axisWitnesses=witness,bearingOverlapCm=overlap,datumPassed=datum_ok))
    assert sum(p['triangles'] for p in parts)<=2000
    passed=all(p['datumPassed'] for p in proof)
    result=dict(passed=passed,identityPassed=True,package=str(P),packageSha256sums=identity,files=count,pieces=proof,
        scope='Independent hash/raw FBX/slots/transform/axis witnesses and triangle-AABB protection. Contact datum from actual ordinary r4. Author exact neighbour/self-contact report retained separately; not claimed independently recomputed.',
        contactReport=dict(path=str(P/'reports/build-report.json'),sha256=sha(P/'reports/build-report.json')),
        installed=False,unrealVerified=False,gpuVerified=False)
    write(O/'cpu.json',result)
    if passed:
        # Revision must preserve everything except the explicitly corrected cap ring.
        old=P.parent/'candidate-pad-supports-p0';diff=[]
        for row in rows:
            a,b=unpack(old/row['fbx']),unpack(P/row['fbx']);d=b['tris']-a['tris'];moved=np.linalg.norm(d,axis=2)>1e-8
            assert np.all(np.abs(d[:,:,:2])<1e-8)
            assert np.allclose(d[:,:,2][moved],target-(-214.95),atol=1e-6)
            assert np.all(a['tris'][:,:,2][moved]+row['locationUeCm'][2]>-230)
            assert a['names']==b['names'] and np.array_equal(a['indices'],b['indices'])
            diff.append(dict(id=row['id'],movedCorners=int(moved.sum()),rockContactUnchanged=True))
        write(E/'main-review.json',dict(passed=True,packages=[dict(package=str(P),SHA256SUMS=identity,files=count)],parts=parts,
            textures=[],materialInstances={},sharedDependencies=[rows[0]['material']],geometryReport=dict(path=str(O/'cpu.json'),sha256=sha(O/'cpu.json')),revisionDiff=diff))
        p=L/'Content/World428/Data/assembly.json';table=read(p);assert not {r['id'] for r in rows}&{r['id'] for r in table['pieces']}
        for row in rows:
            q={k:row[k] for k in ('id','locationUeCm','xAxisUe','yAxisUe','zAxisUe','scale')}
            q.update(site='belt_mine',asset=row['suggestedAsset'],forcedLod=1);table['pieces'].append(q)
        table['instances']=len(table['pieces']);write(E/'assembly-candidate.json',table);write(E/'assembly-source.json',dict(path=str(p),sha256=sha(p)))
    print(json.dumps(dict(passed=passed,files=count,parts=proof),ensure_ascii=False))
if __name__=='__main__':main()
