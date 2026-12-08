"""Independent consumed-file, geometry and selected-corner checks; no rendering."""
import importlib.util
import json
import numpy as np
from PIL import Image
import material_adapter as a
def run():
    inventory=a.r.inventory(a.PACKAGE,a.DIGEST)
    contract=a.r.read(a.LAB/'Docs/ArtContracts/ART-K01-01-starboard-hull-main416.json')
    reader=a.PACKAGE.parent/'candidate-port-section-p0/source/k1_fbx.py'
    l=importlib.util.spec_from_file_location('fbx',reader);f=importlib.util.module_from_spec(l);l.loader.exec_module(f)
    base=a.Path(contract['baseFbx']['path']);a.require(a.sha(base)==contract['baseFbx']['sha256'],'Base changed')
    current=a.source_file('fbx/part_02484.fbx');btop=f.parse_fbx(base);ctop=f.parse_fbx(current)
    b=next(iter(f.batch_models(base,top=btop).values()));c=next(iter(f.batch_models(current,top=ctop).values()))
    for k in ['V','corners','starts','sizes','N']:a.require(np.array_equal(b[k],c[k]),'Geometry changed: '+k)
    a.require(b['lcl']==c['lcl'],'Node transform changed')
    a.require(c['slots']==contract['slots'] and len(f.triangles(c))==6979,'Slots/count')
    a.require(f.global_settings(btop)==f.global_settings(ctop),'FBX unit/axis changed')
    def arrays(top):
        geo=f.find(f.find(top,'Objects')[0][2],'Geometry')[0]
        result={}
        def walk(n,p):
            for j,x in enumerate(n[1]):
                if isinstance(x,np.ndarray):result[p+('/p'+str(j))]=x
            for i,k in enumerate(n[2]):walk(k,p+'/'+k[0]+':'+str(i))
        walk(geo,'Geometry');return result
    ba,ca=arrays(btop),arrays(ctop)
    a.require(ba.keys()==ca.keys(),'Geometry array schema changed')
    unchanged=[]
    for k,v in ba.items():
        if '/LayerElementMaterial:' in k or ('/LayerElementUV:' in k and '/UV' in k):continue
        a.require(np.array_equal(v,ca[k]),'Non-UV geometry array changed: '+k);unchanged.append(k)
    fm=a.r.read(a.source_file('data/face-map.json'))['faces'];src=np.array([r[0] for r in fm]);tri=np.array([r[1] for r in fm])
    a.require(len(set(src))==598 and set(src)==set(contract['sourceScope']['sourceFaceIds']),'Source selection')
    a.require(len(set(tri))==598,'Duplicate mapped triangle')
    original=a.LAB/'SourceData/FBX/batch_013.fbx';o=f.batch_models(original,wanted={'part_02484'})['part_02484']
    a.require(np.array_equal(o['V'][o['corners'][f.triangles(o)[src]]],b['V'][b['corners'][f.triangles(b)[tri]]]),'Source to candidate face mapping incorrect')
    changed=np.flatnonzero(b['mat']!=c['mat']);a.require(set(changed)==set(tri) and np.all(c['mat'][tri]==4),'Material change escaped selection')
    selected=np.zeros(len(c['corners']),dtype=bool)
    for i in tri:selected[c['starts'][i]:c['starts'][i]+c['sizes'][i]]=True
    a.require(list(b['UV'])==list(c['UV']) and len(c['UV'])==2,'UV channels')
    for i,key in enumerate(c['UV']):
        mask=~selected if i==0 else np.ones(len(selected),dtype=bool)
        a.require(np.array_equal(b['UV'][key][mask],c['UV'][key][mask]),'Protected UV changed')
        a.require(np.isfinite(c['UV'][key]).all(),'Nonfinite UV')
    tex={}
    for k,n in a.specification()['textures'].items():
        with Image.open(a.source_file(n)) as im:
            im.load();a.require(im.mode=='RGB' and im.size==(1024,1024),'Texture format');tex[k]=dict(size=list(im.size),mode=im.mode)
    consumed={str(a.Path(p)):h for p,h in inventory.items()}
    consumed.update({str(p):a.sha(p) for p in [reader,base,original,a.LAB/'Docs/ArtContracts/ART-K01-01-starboard-hull-main416.json']})
    for row in contract['reuse']:
        p=a.LAB.parent/row['path'];a.require(a.sha(p)==row['sha256'],'Frozen reuse changed');consumed[str(p)]=row['sha256']
    a.OUT.mkdir(parents=True,exist_ok=True);dest=a.OUT/'cpu.json';a.require(not dest.exists(),'Prior receipt retained')
    report=dict(passed=True,candidateManifestSha256=a.DIGEST,files=len(inventory),triangles=6979,selectedFaces=598,
                protectedCorners=int((~selected).sum()),unchangedArrays=unchanged,textures=tex,consumed=consumed,
                reusedNativeFiles=a.dependencies(),gpuVerified=False,installed=False)
    dest.write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf-8');print(json.dumps({k:v for k,v in report.items() if k not in ['consumed','reusedNativeFiles']},ensure_ascii=False))
if __name__=='__main__':run()
