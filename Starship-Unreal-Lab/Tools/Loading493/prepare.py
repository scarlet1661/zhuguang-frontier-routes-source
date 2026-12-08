"""P15 identity and independent transform checks; immutable author package."""
import json,sys,math,copy
from pathlib import Path
import numpy as np
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2]; E=L/'Automation/Evidence/Loading493'
A=L.parent/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1/candidate-p15-loading-lighting'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
DIGEST='2fa7247e313828b96605add7a81c1eb32cfbab7fb50f98c71037f1f313d0da32'
def run():
    assert sha(A/'SHA256SUMS.txt')==DIGEST
    lines=(A/'SHA256SUMS.txt').read_text('utf-8-sig').splitlines()
    entries={n.removeprefix('*'):h for h,n in (s.split(maxsplit=1) for s in lines)}
    assert set(entries)|{'SHA256SUMS.txt'}=={p.relative_to(A).as_posix() for p in A.rglob('*') if p.is_file()}
    assert all(not Path(n).is_absolute() and '..' not in Path(n).parts and sha(A/n)==h for n,h in entries.items())
    m=read(A/'manifest.json'); assert sha(L.parent/m['contract']['path'])==m['contract']['sha256']
    b=read(A/'data/bindings.json'); target=L/'Content/Vessels/C03/bindings.json'
    assert sha(target)==b['target']['sha256']; before=read(target)
    assert [x['id'] for x in before['scene']['lights']]==b['existingLights']
    old=next(x for x in before['scene']['lights'] if x['id']=='aisle_2')
    measurements=[];assets={}
    for v in b['append']:
        assert set(v)==set(old) and v['id'] in ('loading_lift','loading_aisle')
        for k in ('preset','type','sourceIntensity','rangeCm','coneDegrees','color'):assert v[k]==old[k]
        pos=np.array(v['position']); d=np.array(v['direction']); M=np.array(v['fixture']['matrix']);R=M[:3,:3]
        assert np.max(abs(R.T@R-np.eye(3)))<2e-6 and abs(np.linalg.det(R)-1)<2e-6
        local=R.T@(pos-M[:3,3]);assert np.max(abs(local-[0,0,3.95]))<.001
        goal=np.array([-770,-335,-22] if v['id']=='loading_lift' else [-450,-300,-30]);look=goal-pos;look/=np.linalg.norm(look)
        angle=math.degrees(math.acos(np.clip(np.dot(look,d/np.linalg.norm(d)),-1,1)))
        assert angle<.01 and abs(np.linalg.norm(d)-1)<1e-5
        for name in ('mesh','housing','lens'):
            asset=L/('Content/'+v['fixture'][name].removeprefix('/Game/')+'.uasset')
            assert asset.is_file(); assets[str(asset)]=sha(asset)
        measurements.append(dict(id=v['id'],localLightPosition=local.tolist(),targetAngleErrorDegrees=angle,determinant=float(np.linalg.det(R))))
    assert len(b['append'])==2
    proposed=copy.deepcopy(before);proposed['scene']['lights']+=b['append']
    clone=copy.deepcopy(proposed);clone['scene']['lights']=clone['scene']['lights'][:-2];assert clone==before
    E.mkdir(parents=True,exist_ok=True)
    write(E/'bindings-candidate.json',proposed)
    author=read(A/'reports/check-p15.json');assert author['passed']==author['total']==14
    receipt=dict(task='MAIN493',passed=True,package=str(A),sha256sums=DIGEST,fileCount=len(entries)+1,
        sourceBinding=str(target),sourceBindingSHA256=sha(target),candidateBindingSHA256=sha(E/'bindings-candidate.json'),
        appendedOnly=True,existingLightsUnchanged=True,transforms=measurements,assets=assets,
        authorGeometryReused=dict(path=str(A/'reports/check-p15.json'),sha256=sha(A/'reports/check-p15.json'),checks=14),
        gpuVerified=False,installed=False,personalSaveAccessed=False)
    write(E/'cpu.json',receipt)
    print(json.dumps({k:receipt[k] for k in ('passed','fileCount','transforms')},ensure_ascii=False))
if __name__=='__main__':run()
