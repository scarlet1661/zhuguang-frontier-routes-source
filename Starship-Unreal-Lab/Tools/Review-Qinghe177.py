"""Read-only independent FBX/OBJ and adjacent near-terrain checks; CPU only."""
from pathlib import Path
import ast, array, struct, zlib, json, math, importlib.util, datetime, itertools
import numpy as np
LAB=Path(__file__).resolve().parents[1]
ROOT=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-GP-006C-qinghe'
PACK=ROOT/'staging-near';PREVIEW=ROOT/'previews-near'
OUT=LAB/'Automation/Evidence/MarkerPatch-20261026'
nodes=[n for n in ast.parse((LAB/'Automation/Evidence/AgricultureLoop-20261025/review_art.py').read_text(encoding='utf-8-sig')).body if isinstance(n,ast.FunctionDef) and n.name in {'parse_fbx','children','propmap'}]
exec(compile(ast.Module(body=nodes,type_ignores=[]),'reviewed_fbx_reader','exec'))
s=importlib.util.spec_from_file_location('integrity',LAB/'Tools/Verify-StellarCollision.py');h=importlib.util.module_from_spec(s);s.loader.exec_module(h)
def child(n,k):return children(n,k)[0]
def value(n,k):return child(n,k)['props'][0]
def attr(g,layer,key,indexkey,width,loops):
    a=child(g,layer);mapping=value(a,'MappingInformationType');reference=value(a,'ReferenceInformationType')
    data=np.array(value(a,key),dtype=float).reshape(-1,width)
    ids=np.arange(len(loops)) if mapping=='ByPolygonVertex' else loops if mapping in ('ByVertice','ByVertex') else None
    assert ids is not None,(layer,mapping)
    if reference=='IndexToDirect':ids=np.array(value(a,indexkey),dtype=int)[ids]
    else:assert reference=='Direct',(layer,reference)
    return data[ids]
def obj_geometry(path):
    v=[];f=[]
    for line in path.read_text(encoding='utf-8-sig').splitlines():
        a=line.split()
        if not a:continue
        if a[0]=='v':v.append(list(map(float,a[1:4])))
        elif a[0]=='f':
            ids=[int(x.split('/')[0])-1 for x in a[1:]]
            assert len(ids)==3;f.append(ids)
    return np.array(v),np.array(f)
def triangles_key(v,f):
    # Review OBJ may choose the other diagonal on an otherwise identical quad;
    # vertex identity and triangle count are checked separately in that case.
    return sorted(tuple(sorted(tuple(round(float(x),5) for x in p) for p in tri)) for tri in v[f])
def main():
    OUT.mkdir(exist_ok=True);report=OUT/'qinghe-source-review-r2.json';assert not report.exists()
    receipt=h.verify_package(PACK);preview=h.verify_package(PREVIEW);m=h.read(PACK/'manifest.json');r=h.read(PREVIEW/'renders.json')
    assert r['packManifestSha256']==h.sha(PACK/'manifest.json') and r['packSha256sumsSha256']==h.sha(PACK/'SHA256SUMS.txt')
    for p,k in [('coordinateContract','coordinateContractSha256'),('productionHandoff','productionHandoffSha256')]:assert h.sha(LAB.parent/m[p])==m[k]
    rows=[];terrain={};checks=[]
    def check(name,passed,**data):checks.append(dict(check=name,passed=bool(passed),**data))
    for part in m['parts']:
        for lod in part['lods']:
            path=PACK/lod['fbxFile'];assert h.sha(path)==lod['fbxSha256'];tree=parse_fbx(path);objects=next(n for n in tree if n['name']=='Objects');gs=children(objects,'Geometry');assert len(gs)==1;g=gs[0]
            v=np.array(value(g,'Vertices'),float).reshape(-1,3);idx=np.array(value(g,'PolygonVertexIndex'),int);loops=np.where(idx<0,-idx-1,idx);faces=[];face=[]
            for raw,i in zip(idx,loops):
                face.append(int(i))
                if raw<0:
                    for j in range(1,len(face)-1):faces.append([face[0],face[j],face[j+1]])
                    face=[]
            assert not face
            f=np.array(faces);site=v[:,[1,0,2]]*np.array([-1,1,1])+np.array(part['pivotSiteM']);ue=v*np.array([100,-100,100])
            cross=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]);area=np.linalg.norm(cross,axis=1)
            keys=triangles_key(v,f);duplicates=len(keys)-len(set(keys))
            mats=[n['props'][1].split('\x00')[0] for n in children(objects,'Material')]
            models=children(objects,'Model');globals=propmap(next(n for n in tree if n['name']=='GlobalSettings'))
            bounds=np.array([ue.min(0),ue.max(0)]);err=float(np.max(np.abs(bounds-np.array(lod['boundsLocalUeCm']))))
            normals=attr(g,'LayerElementNormal','Normals','NormalsIndex',3,loops);uv=attr(g,'LayerElementUV','UV','UVIndex',2,loops)
            op=PACK/lod['reviewObjFile'];assert h.sha(op)==lod['reviewObjSha256'];ov,of=obj_geometry(op)
            # Both exporters preserve vertex order. A rounded-string equality
            # spuriously differs on opposite sides of a decimal rounding boundary.
            objerr=float(np.abs(ov-site).max()) if ov.shape==site.shape else math.inf
            objok=len(of)==len(f) and objerr<=1e-5
            n=path.stem;check(n+' geometry',np.isfinite(v).all() and len(v)==lod['vertexCount'] and len(f)==lod['triangleCount'] and not (area<1e-10).any() and duplicates==0,degenerate=int((area<1e-10).sum()),duplicate=duplicates)
            check(n+' material/axis/pivot/bounds',mats==lod['materialSlots'] and err<.1 and globals['UnitScaleFactor']==[100.0] and all(propmap(x).get('Lcl Scaling',[1,1,1])==[1,1,1] for x in models),boundsErrorCm=err)
            check(n+' normals and UV finite',np.isfinite(normals).all() and np.isfinite(uv).all() and np.max(np.abs(np.linalg.norm(normals,axis=1)-1))<1e-4)
            check(n+' review OBJ vertex identity and triangles',objok,maxVertexErrorM=objerr)
            check(n+' no embedded auto collision',not any(x['props'][1].startswith(('UCX_','UBX_','UCP_','USP_')) for x in models))
            row=dict(id=n,vertices=len(v),triangles=len(f),boundsErrorCm=err,objIdentity=bool(objok));rows.append(row)
            if 'Terrain_' in n:
                colors=attr(g,'LayerElementColor','Colors','ColorIndex',4,loops)
                check(n+' terrain colours and XY UV/10',np.isfinite(colors).all() and colors.min()>=-1e-6 and colors.max()<=1.000001 and np.max(np.abs(uv-site[loops,:2]/10))<.0001)
                check(n+' flat pad r<260',np.max(np.abs(site[np.linalg.norm(site[:,:2],axis=1)<260,2]+2.12))<1e-5)
                # Average loop normals at boundary vertices, preserving the measured
                # difference rather than assuming positions imply shading continuity.
                ns=np.zeros_like(v);cs=np.zeros((len(v),4));us=np.zeros((len(v),2));counts=np.bincount(loops,minlength=len(v))
                np.add.at(ns,loops,normals);np.add.at(cs,loops,colors);np.add.at(us,loops,uv)
                ns/=np.maximum(np.linalg.norm(ns,axis=1),1e-12)[:,None];cs/=counts[:,None];us/=counts[:,None]
                terrain[n]=(site,ns,cs,us)
    seams=[]
    for (a,A),(b,B) in itertools.combinations(terrain.items(),2):
        ka={tuple(np.round(p[:2],5)):i for i,p in enumerate(A[0])};kb={tuple(np.round(p[:2],5)):i for i,p in enumerate(B[0])};shared=sorted(ka.keys()&kb.keys())
        if len(shared)<2:continue
        ia=[ka[k] for k in shared];ib=[kb[k] for k in shared];pos=float(np.abs(A[0][ia]-B[0][ib]).max());col=float(np.abs(A[2][ia]-B[2][ib]).max());uv=float(np.abs(A[3][ia]-B[3][ib]).max());ang=float(np.rad2deg(np.arccos(np.clip(np.sum(A[1][ia]*B[1][ib],axis=1),-1,1))).max())
        seams.append(dict(a=a,b=b,vertices=len(shared),maxPositionErrorM=pos,maxColorError=col,maxUvError=uv,maxNormalAngleDeg=ang))
        check(a+' / '+b+' shared edge positions colours UV',pos<.00001 and col<.00001 and uv<.00001)
    # Separate identification from subjective/engine rendering acceptance.
    final=dict(task='MAIN177',package=receipt,previews=preview,parts=len(m['parts']),fbxFiles=len(rows),checks=checks,meshes=rows,seams=seams,
        sourceChecksPassed=all(c['passed'] for c in checks),previewViews=len(r['views']),
        collisionCoverageVerified=False,nativeCollisionVerified=False,gpuVerified=False,installed=False,
        limits=['Only internal near-near seams measured; far package not reviewed.', 'No proof of whole face collision coverage from sample points or decoration AABBs.', 'Authored CPU previews are design evidence, not Unreal brightness/LOD acceptance.'])
    h.write(report,final);print(json.dumps(dict(passed=final['sourceChecksPassed'],checks=len(checks),failed=[x for x in checks if not x['passed']],seams=seams),ensure_ascii=False))
if __name__=='__main__':main()
