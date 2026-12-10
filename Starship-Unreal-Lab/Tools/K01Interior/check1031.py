"""Independent evidence checks for the private 1031 cabin."""
from pathlib import Path
import json,hashlib,struct
import numpy as np
LAB=Path(__file__).resolve().parents[2]
ROOT=LAB/'Automation/Evidence/K01Interior1031'
def read(file):return json.loads(file.read_bytes())
def sha(file):return hashlib.file_digest(file.open('rb'),'sha256').hexdigest()
def evidence(take,want,count):
    path=ROOT/take/"haven/1080"
    capture=read(path/"phase-108.json")
    shot=read(path/"player-camera.json")
    m=read(path/'mounted.json')
    assert m['before']==m['after'] and m['observed']==m['requested']==want
    assert capture['actualPackagedClient'] and capture['passed'] and read(path/"verified.json")['passed']
    assert not any(capture[k] for k in ['personalSaveAccessed','osInput','nativeWindow'])
    assert sha(path/"phase-108.json")==shot["rawSHA256"]
    assert shot['clientSHA256']==read(ROOT/'client/build.json')['sha256']
    r=capture['presentationMetrics']
    assert r['modules']==58 and not r['missing']
    samples=r['samples']
    assert len(samples)==len(shot['screenshots'])==count
    return samples,dict(capture=shot["rawSHA256"],modules=want,client=shot['clientSHA256'],images=count)
def envelope():
    # Verify simultaneous overlap on all axes before alleging intersections.
    raw=(ROOT.parent/'K01Interior1030/C02/K01-helm.glb').read_bytes()
    length=struct.unpack_from('<I',raw,12)[0]
    gl=json.loads(raw[20:20+length])
    def xyz(prim):
        acc=gl['accessors'][prim['attributes']['POSITION']]
        buf=gl['bufferViews'][acc['bufferView']]
        return np.frombuffer(raw,dtype='<f4',count=3*acc['count'],offset=28+length+buf['byteOffset']+acc.get('byteOffset',0)).reshape(-1,3)[:,0]*100
    bays=[m for m in gl['meshes'] if 'bay' in m['name'] and '_row_' in m['name']]
    assert len(bays)==12
    packaging=[m for m in read(LAB/'SourceData/runtime-cargo-bindings.json')['models'] if '_secured/' in m['sourcePath'] and abs(abs(m["origin"][0])-16)<.02]
    assert len(packaging)==30
    outer=max(max(abs(m["boundsMin"][0]),abs(m["boundsMax"][0])) for m in packaging)
    clear={}
    for m in bays:
        x=np.concatenate([xyz(p) for p in m['primitives']])
        center=-580 if 'bay3' in m['name'] else -380
        clear[m['name']]=round(float(np.min(abs(x-center)))-26.25-outer,4)
    assert min(clear.values())>.32,clear
    return clear
if __name__=='__main__':
    result={}
    result['strapSeparationXLowerBoundCm']=envelope()
    p,result["partial"]=evidence("partial-M02R2-H03R2-C02",dict(M02R2=15,H03R2=15,C02=26),9)
    groups=[v['cargoVisibleGroups'] for v in p]
    assert groups==[0,1,2,1,2,2,3,2,3] and all('货舱 %d / 24 U'%i in q['cargo'] for i,q in enumerate(p))
    result['partial']['groups']=groups
    s,result['fit']=evidence("fit3-M02R2-H05-C02",dict(M02R2=15,H05=19,C02=26),40)
    after={q['view']:q for q in s}
    before=read(ROOT.parent/'K01Interior1030/fit2-M02R2-H03R2-C02/haven/1080/phase-108.json')['presentationMetrics']['samples']
    for q in before:
        assert all(q[k]==after[q['view']][k] for k in ['eye','rotation','fov','seated']),q['view']
    for view,n in [('mess-seat',8),('meal-empty',0),('meal-loaded',18),('unloaded-port',0)]:
        assert '货舱 %d / 24 U'%n in after[view]['cargo'],view
    assert [q['cargoVisibleGroups'] for q in s[-6:]]==[0,0,8,8,0,0]
    assert not read(ROOT/'H05/contacts.json') and not read(ROOT/'H05/selection.json')['openSections']
    zone=ROOT/'H05'
    changes=read(zone/'changes.json')
    assert changes["modelSHA256"]==sha(zone/changes["model"])
    assert sha(zone/'K01-helm.glb')==read(zone/'cooked.json')['glb']
    result['added']=changes['parts']-changes['retained']
    result['comparedViews']=len(before)
    result['maxBoundsErrorCm']=max(r['boundsErrorCm'] for r in read(zone/'cooked.json')['audit'])
    trim,result['revised']=evidence("trim-M02R2-H05R2-C02",dict(M02R2=15,H05R2=19,C02=26),11)
    for v in trim:
        if v["view"] in after:assert all(v[k]==after[v["view"]][k] for k in ["eye","rotation","fov","seated"])
    t={v["view"]:v for v in trim}
    for view,n in [('mess-seat',8),('meal-empty',0),('meal-loaded',18),('unloaded-port',0)]:
        assert '货舱 %d / 24 U'%n in t[view]['cargo'],view
    zone=ROOT/'H05R2'
    selection=read(zone/'selection.json')
    assert not read(zone/'contacts.json') and not selection['openSections']
    changes=read(zone/'changes.json')
    assert changes["modelSHA256"]==sha(zone/changes["model"])==selection["model"]
    assert sha(zone/'K01-helm.glb')==read(zone/'cooked.json')['glb']
    result['revised'].update(added=changes['parts']-changes['retained'],model=selection['model'],faces=selection['triangles'])
    result['revised']['maxBoundsErrorCm']=max(r['boundsErrorCm'] for r in read(zone/'cooked.json')['audit'])
    result['revised']['boardClearanceCm']=round(min(q['boundsMin'][0] for q in changes['changes'] if q['zone']=='Basin roll mat')-(-53.),3)
    assert result['revised']['boardClearanceCm']>1.95
    (ROOT/'acceptance.json').write_text(json.dumps(result,indent=2))
    print(result)
