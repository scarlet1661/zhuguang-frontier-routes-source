"""Independent delta review for the frozen 398-face R2 texture candidate."""
import hashlib
import importlib.util
import json
from pathlib import Path
import numpy as np
from PIL import Image

LAB=Path(__file__).resolve().parents[2]
ART=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-K01-01-exterior-refinement-v1'
PKG=ART/'candidate-top-aft-r2'
OUT=LAB/'Automation/Evidence/Exterior423/cpu.json'
IDENTITY='449f5cae3d76b77e69c36e5e4a3b9bfa2471840696a733824fd27e8e6497fa10'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def require(ok,why):
    if not ok:raise RuntimeError(why)
def load(name,path):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def main():
    require(not OUT.exists(),'Prior complete evidence retained')
    require(sha(PKG/'SHA256SUMS.txt')==IDENTITY,'Frozen identity changed')
    listed={}
    for line in (PKG/'SHA256SUMS.txt').read_text('utf-8-sig').splitlines():
        h,n=line.split(maxsplit=1);n=n.lstrip('*');p=(PKG/n).resolve()
        require(p.is_relative_to(PKG.resolve()) and p.is_file() and n not in listed,'Unsafe/duplicate path')
        require(sha(p)==h,'File hash: '+n);listed[n]=h
    actual={p.relative_to(PKG).as_posix() for p in PKG.rglob('*') if p.is_file()}
    require(actual==set(listed)|{'SHA256SUMS.txt'},'Inventory mismatch')
    contract=LAB/'Docs/ArtContracts/ART-K01-01-top-aft-r2-main422.json'
    require(sha(contract)=='b0256fbc9d06541226d2082e45feaf8f1036bd841d481e64c66c5393f4796abd','Contract changed')
    con=json.loads(contract.read_bytes());base=Path(con['base']['path']);candidate=PKG/'fbx/part_02484.fbx'
    require(sha(base)==con['base']['sha256'],'Installed base changed')
    old=load('delta422',LAB/'Tools/Exterior422/cpu.py')
    f=load('fbx423',ART/'candidate-port-section-p0/source/k1_fbx.py')
    bt,ct=f.parse_fbx(base),f.parse_fbx(candidate)
    bp,cp=old.properties(bt),old.properties(ct)
    require(not (bp.keys()-cp.keys()),'FBX record removed')
    added=cp.keys()-bp.keys()
    require(all(k.startswith(('Objects[0]/Material[5]/','Connections[0]/C[7]/')) for k in added),'Unexpected new FBX records')
    require(cp['Connections[0]/C[7]/p0']==b'OO' and cp['Connections[0]/C[7]/p1']==cp['Objects[0]/Material[5]/p0'] and cp['Connections[0]/C[7]/p2']==cp['Objects[0]/Model[0]/p0'],'New material connection')
    changed=sorted(k for k in bp if not np.array_equal(bp[k],cp[k]))
    prefix='Objects[0]/Geometry[0]/'
    allowed={prefix+x for x in ('LayerElementMaterial[0]/Materials[0]/p0','LayerElementUV[0]/UV[0]/p0','LayerElementUV[0]/UVIndex[0]/p0')}|{'Definitions[0]/Count[0]/p0','Definitions[0]/ObjectType[3]/Count[0]/p0'}
    require(set(changed)==allowed,'Unexpected base change: '+repr(changed))
    b=f.batch_models(base,top=bt)['part_02484'];c=f.batch_models(candidate,top=ct)['part_02484']
    require(c['slots']==b['slots']+['mat_k01topaft_r2'] and len(f.triangles(c))==6979,'Slots/topology')
    selected=np.array(con['selection']['baseTriangleIds'],dtype=int)
    require(len(selected)==len(set(selected))==398,'Selection')
    require(np.array_equal(np.flatnonzero(b['mat']!=c['mat']),selected),'Selection escaped')
    require(np.all(b['mat'][selected]==1) and np.all(c['mat'][selected]==5),'New assignment')
    mask=np.zeros(len(c['corners']),dtype=bool)
    for i in selected:mask[c['starts'][i]:c['starts'][i]+c['sizes'][i]]=True
    require(list(b['UV'])==list(c['UV']) and len(c['UV'])==2,'UV channels')
    for i,k in enumerate(c['UV']):
        keep=~mask if i==0 else np.ones(len(mask),dtype=bool)
        require(np.array_equal(b['UV'][k][keep],c['UV'][k][keep]),'Protected UV changed')
        require(np.isfinite(c['UV'][k]).all(),'Nonfinite UV')
    uv=c['UV'][next(iter(c['UV']))][mask]
    require(np.all(uv>=0) and np.all(uv<=1),'Candidate UV outside atlas')
    binding=json.loads((PKG/'data/binding.json').read_bytes());mi=binding['newMaterialInstance']
    require(mi['parent']=='/Game/Exterior408/Materials/M_K01_Surface' and mi['scalars']=={'MetallicScale':1.0,'RoughnessScale':1.0},'Material interface')
    require(not any(mi[k] for k in ('normalMap','emissive','opacity')),'Unapproved shader input')
    tex={}
    for key,srgb in [('BC',True),('ORM',False)]:
        p=PKG/f'textures/T_K01TopAftR2_{key}.png';im=Image.open(p)
        require(im.size==(1024,1024) and im.mode in ('RGB','RGBA'),'Texture format')
        a=np.array(im);require(a.shape[2]==3 or np.all(a[:,:,3]==255),'Unexpected opacity')
        if key=='ORM':require(np.max(a[:,:,2])==0 and np.min(a[:,:,1])>0,'ORM metal/roughness range')
        tex[key]={'sha256':sha(p),'size':list(im.size),'mode':im.mode,'srgb':srgb,'min':a.reshape(-1,a.shape[2]).min(axis=0).tolist(),'max':a.reshape(-1,a.shape[2]).max(axis=0).tolist()}
    require({p.name for p in (PKG/'textures').iterdir() if p.is_file()}=={'T_K01TopAftR2_BC.png','T_K01TopAftR2_ORM.png'},'Extra texture')
    report=dict(task='MAIN423',cpuDeltaPassed=True,manifestSha256=IDENTITY,fileCount=len(actual),candidateSha256=sha(candidate),baseSha256=sha(base),contractSha256=sha(contract),changedRecords=changed,addedRecords=['sixth material','material connection'],selectedTriangles=398,triangles=6979,slots=c['slots'],counts=np.bincount(c['mat']).tolist(),protectedUv0Corners=int((~mask).sum()),textures=tex,reusedEvidence=['MAIN422 unchanged geometry/native dependencies','MAIN421 accepted right-only base'],limitations=['Native texture/mesh import and visual benefit pending','Author CPU render is not actual game lighting','No whole-ship normals or gameplay changes'],unrealVerified=False,gpuVerified=False,installed=False)
    OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n','utf-8')
    print(json.dumps(report,ensure_ascii=False))
if __name__=='__main__':main()
