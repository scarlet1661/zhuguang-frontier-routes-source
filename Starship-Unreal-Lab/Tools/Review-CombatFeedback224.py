"""Independent CPU review of frozen GP008. Never runs generators or writes author assets."""
from pathlib import Path
import hashlib,json,importlib,importlib.util,collections
import numpy as np
from PIL import Image
LAB=Path(__file__).resolve().parents[1];A=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-GP-008-combat-feedback-v1/staging-p1'
O=LAB/'Automation/Evidence/CombatFeedback224-20261029';O.mkdir(exist_ok=True)
read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
write=lambda p,d:p.write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8')
def main():
    assert sha(A/'SHA256SUMS.txt')=='c01ee58e1985b21209e477facfcba7f197cbe6adc713740be84e94e8c98d8b99'
    files={}
    for line in (A/'SHA256SUMS.txt').read_text('utf-8-sig').splitlines():
        h,r=line.split(maxsplit=1);r=r.lstrip('*');p=(A/r).resolve();assert p.is_relative_to(A.resolve()) and r not in files and sha(p)==h;files[r]=h
    assert len(files)==36 and {p.relative_to(A).as_posix() for p in A.rglob('*') if p.is_file()}==set(files)|{'SHA256SUMS.txt'}
    rows=[s.rsplit('\t',1) for s in (A/'FILELIST.txt').read_text('utf-8-sig').splitlines()]
    assert len(rows)==35 and {r for r,n in rows}==set(files)-{'FILELIST.txt'} and all((A/r).stat().st_size==int(n) for r,n in rows)
    e=read(A/'effects.json');checks=[];textures=[]
    def ck(n,b,d=None):checks.append(dict(name=n,passed=bool(b),detail=d))
    ck('five agreed effect IDs',set(e['effects'])=={'muzzle','tracer','metal_hit','fault_spark','thrust'})
    ck('default disabled no gameplay mutation',e['runtime']['defaultEnabled'] is False and e['runtime']['collision'] is False and e['runtime']['noLights'] and e['runtime']['noSound'])
    for key,s in e['effects'].items():
        tiers={}
        ck(key+' metadata pivot and scale',len(s['pivotNormalized'])==2 and all(0<x<1 for x in s['pivotNormalized']) and s['nominalLengthCm']>0 and s['nominalWidthCm']>0)
        for tier in ['standard','low']:
            p=A/s['files'][tier];im=Image.open(p);a=np.asarray(im);h,w=a.shape[:2];tiers[tier]=a.astype(float)
            ck(key+' '+tier+' PNG RGBA8 sizes',im.mode=='RGBA' and p.read_bytes()[24:26]==bytes([8,6]) and [w,h]==s['size'][tier])
            ck(key+' '+tier+' neutral RGB',bool((a[:,:,0]==a[:,:,1]).all() and (a[:,:,1]==a[:,:,2]).all()))
            nr,nc=(4,4) if s['kind']=='flipbook' else (1,1);frames=[];borders=[]
            for y in range(nr):
                for x in range(nc):
                    tile=a[y*h//nr:(y+1)*h//nr,x*w//nc:(x+1)*w//nc];al=tile[:,:,3];frames.append(tile.astype(float));borders.append(int(max(al[:4].max(),al[-4:].max(),al[:,:4].max(),al[:,-4:].max())))
            ck(key+' '+tier+' transparent four pixel borders',max(borders)==0,borders)
            al=a[:,:,3];ck(key+' '+tier+' soft alpha and RGB expansion',bool((al>0).any() and ((al>0)&(al<255)).any() and a[:,:,:3][al==0].min()>0))
            if s['kind']=='flipbook':
                ck(key+' '+tier+' layout and duration',s['rows']==4 and s['columns']==4 and s['frames']==16 and abs(s['fps']*s['durationSeconds']-16)<.001)
                pm=np.stack([f[:,:,:3]*(f[:,:,3:4]/255) for f in frames]);steps=np.abs(np.diff(pm,axis=0)).mean(axis=(1,2,3));wrap=float(np.abs(pm[-1]-pm[0]).mean())
                if key=='thrust':ck(tier+' periodic seam within ordinary frame variation',s['loop'] and wrap<=float(steps.max())*1.1,dict(wrap=wrap,maxStep=float(steps.max())))
                else:ck(key+' '+tier+' one shot finishes transparent',not s['loop'] and frames[-1][:,:,3].sum()<=max(f[:,:,3].sum() for f in frames)*.03)
            textures.append(dict(id=key,tier=tier,file=s['files'][tier],sha256=sha(p),size=[w,h]))
        a=tiers['standard'];b=tiers['low'];pm=a[:,:,:3]*a[:,:,3:4]/255;H,W=a.shape[:2];expected=pm.reshape(H//2,2,W//2,2,3).mean((1,3));low=b[:,:,:3]*b[:,:,3:4]/255
        error=float(np.abs(expected-low).mean());ck(key+' low tier premultiplied reconstruction',error<2,dict(meanErrorByte=error))
    V=importlib.import_module('Verify-Interceptor221');spec=importlib.util.spec_from_file_location('checked_fbx',V.ART/'source/g007_fbx.py');raw=importlib.util.module_from_spec(spec);spec.loader.exec_module(raw)
    p=A/'fbx/SM_GP008_ThrustCone.fbx';m=raw.component(p);v=m['vertices'];t=m['triangles'];tri=v[t];normal=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);centre=tri.mean(1);centre[:,0]=0
    top,_=raw.parse_fbx(p);objects=raw.find(top,'Objects')[0][2];geo=raw.find(objects,'Geometry')[0];layer=raw.find(geo[2],'LayerElementUV')[0][2];uv=np.array(raw.find(layer,'UV')[0][1][0]).reshape(-1,2)
    ck('cone actual FBX geometry units and no animation',len(t)==96 and len(m['materials'])==1 and m['global']['UnitScaleFactor']==[1.] and not any(o[0].startswith('Animation') for o in objects))
    ck('cone UV stays within one cell',bool(np.isfinite(uv).all() and uv.min()>=0 and uv.max()<=1),dict(min=uv.min(0).tolist(),max=uv.max(0).tolist()))
    ck('cone outward nondegenerate surfaces',bool((np.linalg.norm(normal,axis=1)>1e-5).all() and ((normal*centre).sum(1)>0).all()))
    ck('cone origin and extent cm',abs(v[:,0].min())<.0001 and abs(v[:,0].max()-240)<.001,dict(min=v.min(0).tolist(),max=v.max(0).tolist()))
    result=dict(task='MAIN224',passed=all(c['passed'] for c in checks),checks=checks,files=files,textures=textures,effects=e,
                manifestSha256=sha(A/'SHA256SUMS.txt'),unrealVerified=False,gpuVerified=False,installed=False,authorCodeExecuted=False)
    write(O/'cpu-review.json',result);assert all(sha(A/r)==h for r,h in files.items())
    print(json.dumps(dict(passed=result['passed'],checks=len(checks),failed=[c for c in checks if not c['passed']]),ensure_ascii=False))
if __name__=='__main__':main()
