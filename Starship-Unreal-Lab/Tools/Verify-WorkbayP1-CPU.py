"""MAIN210: fixed read-only DETAIL03 P1 mesh checks. No Blender/Unreal/GPU."""
from pathlib import Path
import collections,hashlib,importlib.util,json,sys
import numpy as np
from PIL import Image
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[1]
ART=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-FUT-DETAIL-03-workbay-cargo-equipment-v1/staging-p1'
OUT=LAB/'Automation/Evidence/WorkbayP1-20261028';OUT.mkdir(exist_ok=True)
def read(p):return json.loads(p.read_text('utf-8-sig'))
def sha(p):return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
def write(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2),'utf-8')
receipt=read(LAB/'Automation/Evidence/MineTrade-20261028/claude-p1-receipt.json')
assert sha(ART/'SHA256SUMS.txt')==receipt['manifestSha256']
for p,h in receipt['payload'].items():assert sha(ART/p)==h,p
cp=LAB/'Docs/ArtContracts/ART-FUT-DETAIL-03-workbay-cargo-equipment.json'
assert sha(cp)=='7bf669cd129a207faf97acb2992b5d5b157878b4a2d383516ff8ca5a1d2d8e3d'
c=read(cp);m=read(ART/'manifest.json');parts={p['id']:p for p in c['referenceParts']};ids=c['groups']['P1_port_service_cabinet']
for p,h in c['sourceHashes'].items():assert sha(LAB/p)==h,p
for pid in ids:
    r=parts[pid];assert sha(LAB/('Content/'+r['nativeAsset'].removeprefix('/Game/')+'.uasset'))==r['nativeSha256']
# This parser was read in full; it only decodes struct/zlib FBX buffers.
spec=importlib.util.spec_from_file_location('workbay_raw',ART/'source/fbx_raw.py');raw=importlib.util.module_from_spec(spec);spec.loader.exec_module(raw)
checks=[];metrics=[];geometry={};totals=[0,0,0]
def ck(name,ok,detail=None):checks.append(dict(name=name,pass_=bool(ok),detail=detail))
ck('exact 21 parts with three unique LODs',len(m['mapping'])==63 and {(r['partId'],r['lod']) for r in m['mapping']}=={(p,l) for p in ids for l in range(3)})
ck('single opaque one sided material declaration',m['material']['slot']=='MI_D03_WorkbayA' and m['material']['slotsPerPart']==1 and not m['material']['twoSided'] and m['material']['blendMode']=='opaque')
for r in m['mapping']:
    pid=r['partId'];lod=r['lod'];p=parts[pid];path=ART/r['fbx'];name=path.stem
    top=raw.parse_fbx(path);objects=raw.find(top,'Objects')[0][2]
    models=raw.find(objects,'Model');ck(name+' only one mesh without collision/light/animation',len(models)==1 and models[0][1][2]==b'Mesh' and not any(n[0] in ('AnimationStack','AnimationLayer','NodeAttribute') for n in objects))
    mesh=raw.model_mesh(path,name);v=np.asarray(mesh['vertices']);t=np.asarray(mesh['polygons']);assert t.ndim==2 and t.shape[1]==3
    ck(name+' declared finite triangles',len(t)==r['triangles'] and np.isfinite(v).all() and t.min()>=0 and t.max()<len(v))
    world=v*np.array([100,-100,100])+np.array(p['origin']);tri=world[t];geometry[(pid,lod)]=tri
    cross=np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]]);length=np.linalg.norm(cross,axis=1);area=length*5000
    outside=max(0,float((np.array(p['boundsMin'])-world.min(0)).max()),float((world.max(0)-p['boundsMax']).max()))
    ck(name+' original envelope',outside<=.05,outside)
    ck(name+' no degenerate triangles',float(area.min())>=.0001,float(area.min()))
    keys={};w=np.array([keys.setdefault(tuple(x),len(keys)) for x in v]);wt=w[t];edges=collections.Counter();directed=collections.Counter()
    for a,b,d in wt:
        for x,y in ((a,b),(b,d),(d,a)):edges[tuple(sorted((int(x),int(y))))]+=1;directed[(int(x),int(y))]+=1
    bad=sum(n!=2 for n in edges.values());orientation=sum(n!=1 for n in directed.values())
    ck(name+' closed consistently wound shell',bad==0 and orientation==0,dict(badEdges=bad,duplicateDirectedEdges=orientation))
    normals=np.array(next(iter(mesh['normals'].values()))).reshape(-1,3,3);unit=cross/length[:,None]
    dots=np.sum(normals*unit[:,None,:],axis=2)
    ck(name+' finite unit forward normals',np.isfinite(normals).all() and np.max(np.abs(np.linalg.norm(normals,axis=2)-1))<1e-4 and dots.min()>-1e-4,float(dots.min()))
    ck(name+' retained identity origin and pivot',r['sourceId']==p['sourceId'] and np.allclose(r['originUeCm'],p['origin'],atol=1e-6) and np.allclose(mesh['lcl'].get('Lcl Translation',[0,0,0]),[0,0,0],atol=1e-6) and np.allclose(mesh['lcl'].get('Lcl Rotation',[0,0,0]),[0,0,180],atol=1e-6) and np.allclose(mesh['lcl'].get('Lcl Scaling',[1,1,1]),[1,1,1],atol=1e-6))
    ck(name+' one intended material slot',mesh['materials']==['MI_D03_WorkbayA'])
    uv=np.array(mesh['uvs']['UVMap']).reshape(-1,3,2);a=uv[:,1]-uv[:,0];b=uv[:,2]-uv[:,0];uvarea=np.abs(a[:,0]*b[:,1]-a[:,1]*b[:,0])/2
    ck(name+' finite bounded texture UV',np.isfinite(uv).all() and uv.min()>=0 and uv.max()<=1)
    ck(name+' LOD0 texture coverage',lod>0 or np.all(uvarea>1e-12),int((uvarea<=1e-12).sum()))
    totals[lod]+=len(t);metrics.append(dict(part=pid,lod=lod,triangles=len(t),outsideCm=outside,minAreaCm2=float(area.min()),uvLayers=list(mesh['uvs'])))
ck('declared per LOD totals and suite budgets',totals==[8932,5732,1900] and all(totals[i]<c['budgets'][key] for i,key in enumerate(('lod0Triangles','lod1Triangles','lod2Triangles'))),totals)
for path,usage in m['textures'].items():
    with Image.open(ART/path) as im:
        im.load();ck(path+' full 2K image',im.size==(2048,2048) and im.mode in ('RGB','RGBA'));pix=np.asarray(im)
        ck(path+' nonempty channels',pix.ndim==3 and np.isfinite(pix).all() and bool(np.ptp(pix[:,:,:3])>0))
# Inclusive segment/triangle distances from source label centres and grid.
# Compare against original surface, not an assumed universal clearance.
def hit(start,end,tr):
    a=tr[:,0];e1=tr[:,1]-a;e2=tr[:,2]-a;d=end-start;pv=np.cross(d,e2);det=np.sum(e1*pv,axis=1);valid=np.abs(det)>1e-12
    inv=np.divide(1.,det,out=np.zeros_like(det),where=valid);s=start-a;q=np.cross(s,e1);u=np.sum(s*pv,axis=1)*inv;v=np.sum(d*q,axis=1)*inv;tt=np.sum(e2*q,axis=1)*inv
    mask=valid&(u>=-1e-9)&(v>=-1e-9)&(u+v<=1+1e-9)&(tt>=0)&(tt<=1)
    return float(tt[mask].min()*np.linalg.norm(d)) if mask.any() else None
old=[]
for pid in ids:
    p=parts[pid];mesh=raw.model_mesh(LAB/'SourceData/FBX'/p['fbx'],pid);v=np.array(mesh['vertices'])*[100,-100,100]+p['origin'];old.extend(v[np.array(mesh['polygons'])])
old=np.array(old);label_results=[]
for label in c['protectedSourceLabels']:
    if label['id'] not in ('text_part_01579','text_part_01581','text_part_01597','text_part_01599'):continue
    lo=np.array(label['boundsMin']);hi=np.array(label['boundsMax']);centre=(lo+hi)/2
    # P1 front faces the central passage: cast from 30 cm towards -Y.
    rows=[]
    for lod in range(3):
        tr=np.concatenate([geometry[(pid,lod)] for pid in ids]);miss=0;delta=0.;rays=0
        for x in np.linspace(lo[0],hi[0],7):
            for z in np.linspace(lo[2],hi[2],7):
                target=np.array([x,centre[1],z]);start=target+[0,30,0];end=target-[0,30,0];before=hit(start,end,old);after=hit(start,end,tr);rays+=1
                if before is None or after is None:miss+=1
                else:delta=max(delta,abs(before-after))
        rows.append(dict(lod=lod,rays=rays,missing=miss,maxDeltaCm=delta));ck(label['id']+' backing surface LOD'+str(lod),miss==0 and delta<=.05,rows[-1])
    label_results.append(dict(label=label['id'],lods=rows))
ck('all four protected label backings tested',len(label_results)==4)
for p,h in receipt['payload'].items():assert sha(ART/p)==h,p
passed=all(x['pass_'] for x in checks)
write(OUT/'cpu-review.json',dict(task='MAIN210',passed=passed,checks=checks,metrics=metrics,totals=totals,labels=label_results,receipt='../../MineTrade-20261028/claude-p1-receipt.json',gpuVerified=False,nativeImportVerified=False,installed=False,
    limitations=['No native render buffers, material graph or GPU/temporal LOD validation.','Support contacts/coplanar pairs are not independently recomputed in this slice; author evidence remains pending.']))
print(json.dumps(dict(passed=passed,checks=len(checks),failed=[x for x in checks if not x['pass_']],triangles=totals),ensure_ascii=False))
sys.exit(0 if passed else 1)
