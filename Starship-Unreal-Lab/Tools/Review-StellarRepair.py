"""MAIN171 read-only CPU review of the delivered r4 and haven engineering slice.

Never imports author scripts, launches Blender, renders or writes source assets.
Keeps the original continuous, fixed-orientation geometry-review limitations.
"""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
from pathlib import Path
import sys,json,hashlib
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
import stellar_geometry as geo
LAB=Path(__file__).resolve().parents[1];ROOT=LAB.parent
ART=ROOT/'Starship-Interior/artifacts'
R4=ART/'stellar-concepts-main165-r4';R3=ART/'stellar-concepts-main165-r3'
NEAR=ART/'gameplay-art/ART-GP-006A-haven/staging'
OUT=LAB/'Automation/Evidence/ApproachFeedback-20261026/stellar-repair-review.json'
assert OUT.parent.is_dir() and not OUT.exists(), 'Preserve previous evidence'
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def safe(root,name):
    p=(root/name).resolve();assert p.is_relative_to(root.resolve()),name
    return p
def hashes(root):
    result={}
    for line in (root/'SHA256SUMS.txt').read_text(encoding='utf-8-sig').splitlines():
        if not line.strip():continue
        h,n=line.split(maxsplit=1);n=n.lstrip('*').strip()
        assert n not in result and sha(safe(root,n)).lower()==h.lower(),n
        result[n]=h.lower()
    return result
def groups(path):
    vertices=[];faces={};name=''
    for line in path.open(encoding='utf-8-sig'):
        w=line.split()
        if not w:continue
        if w[0]=='o':name=w[1]
        elif w[0]=='v':vertices.append([float(x) for x in w[1:4]])
        elif w[0]=='f':
            ids=[int(x.split('/')[0])-1 for x in w[1:]]
            assert len(ids)==3 and min(ids)>=0
            faces.setdefault(name,[]).append(ids)
    v=np.asarray(vertices,float);assert np.isfinite(v).all()
    return {k:v[np.asarray(f,int)] for k,f in faces.items()}
def planes(row,tri):
    pts=np.asarray(row['pointsSiteM'],float)
    # Review OBJ rounds positions to four decimals; use the declared convex
    # points for its planes after verifying correspondence (not inflated planes).
    raw=tri.reshape(-1,3);dist=np.linalg.norm(raw[:,None,:]-pts[None,:,:],axis=2);idx=dist.argmin(1)
    assert float(dist[np.arange(len(raw)),idx].max())<.0002,'Proxy OBJ/point mismatch '+row['id']
    tri=pts[idx].reshape(-1,3,3)
    n=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);length=np.linalg.norm(n,axis=1)
    good=length>1e-10;n=n[good]/length[good,None];face=tri[good,0]
    n*=np.where(np.sum((face-pts.mean(0))*n,axis=1)<0,-1,1)[:,None]
    d=np.sum(face*n,axis=1)
    support=np.max(pts@n.T,axis=0)
    # Point-cloud convex proposals are authoritative. Rounded triangular faces
    # can be slightly non-planar; report residuals, don't certify exact hulls.
    error=float(np.max(support-d))
    return n,support,error
def surface_review(tri,place):
    hull=place['hullBlenderM'];path=place['automaticDeparturePolylineBlenderM']
    return dict(triangles=len(tri),degenerates=int(np.count_nonzero(np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)<1e-10)),
        staticHits=[len(geo.triangle_sweep(tri,v['min'],v['max'])[0]) for v in place['newSolidExclusionVolumesBlenderM']],
        sweepHits=[len(geo.triangle_sweep(tri,hull['min'],hull['max'],a,b)[0]) for a,b in zip(path,path[1:])])
def proxies_review(rows,pgroups,place):
    result=surface_review(np.concatenate(list(pgroups.values())),place);box_static=[];box_sweep=[];contained=[];cache={};residuals=[]
    hull=place['hullBlenderM'];path=place['automaticDeparturePolylineBlenderM']
    assert len({r['id'] for r in rows})==len(rows)
    for r in rows:
        assert r['units']=='m' and r['id'] in pgroups
        if r['shape']=='box':
            for i,v in enumerate(place['newSolidExclusionVolumesBlenderM']):
                if geo.obb_sweep(r,v['min'],v['max']) is not None:box_static.append([r['id'],i])
            for i,(a,b) in enumerate(zip(path,path[1:])):
                if geo.obb_sweep(r,hull['min'],hull['max'],a,b) is not None:box_sweep.append([r['id'],i])
        elif r['shape']=='convex':
            n,d,error=planes(r,pgroups[r['id']]);cache[r['id']]=(n,d)
            residuals.append(dict(id=r['id'],planeResidualMetres=error))
            # A fully enclosed protected box has no boundary-triangle crossing.
            centers=[(np.asarray(v['min'])+v['max'])/2 for v in place['newSolidExclusionVolumesBlenderM']]
            centers += [(np.asarray(hull['min'])+hull['max'])/2+np.asarray(a) for a in path]
            for i,c in enumerate(centers):
                if np.all(c@n.T<=d+1e-7):contained.append([r['id'],i])
        else:assert r['shape']=='triangleSurface'
    result.update(count=len(rows),boxStatic=box_static,boxSweep=box_sweep,convexContainment=contained,convexPlaneResiduals=residuals)
    return result,cache
def coverage(parts,mesh,rows,pgroups,cache):
    lookup={r['id']:r for r in rows};result=[]
    assert {p['id'] for p in parts}==set(mesh),'Every OBJ group needs collision intent'
    for p in parts:
        if p['collisionRole']=='decoration':
            assert p.get('noCollisionReason') and not p['collisionIds'],p['id']
            continue
        assert p['collisionRole'] in ('solid','surface') and p['collisionIds'],p['id']
        tri=mesh[p['id']]
        pts=np.concatenate([tri.reshape(-1,3),tri.mean(1),(tri[:,0]+tri[:,1])/2,(tri[:,1]+tri[:,2])/2,(tri[:,2]+tri[:,0])/2])
        inside=np.zeros(len(pts),bool)
        for key in p['collisionIds']:
            r=lookup[key];assert p['id'] in r['partIds'],(p['id'],key)
            if r['shape']=='box':
                basis,half=geo.obb_basis(r);inside|=np.all(np.abs((pts-r['centre'])@basis.T)<=half+.002,axis=1)
            elif r['shape']=='convex':
                n,d=cache[key]
                for start in range(0,len(pts),10000):inside[start:start+10000]|=np.all(pts[start:start+10000]@n.T<=d+.002,axis=1)
            else:
                # Surface proposal must contain the same triangles, not merely a matching bbox.
                q=pgroups[key];assert len(q)==len(tri) and np.max(np.abs(q-tri))<.002
                inside[:]=True
        result.append(dict(id=p['id'],samples=len(pts),outside=int((~inside).sum())))
    return result
def clear(r):return not any(r['staticHits']+r['sweepHits']) and not r.get('boxStatic') and not r.get('boxSweep') and not r.get('convexContainment')

filehashes={label:hashes(root) for label,root in [('r3',R3),('r4',R4),('haven',NEAR)]}
contract_path=LAB/'SourceData/StellarEnvironment168/contract.json';contract=read(contract_path)
assert contract['revision']==2 and all(sha(LAB/p)==h for p,h in contract['sourceHashes'].items())
report=dict(task='MAIN-171',delivery='b756035',fileCounts={k:len(v) for k,v in filehashes.items()},fileHashes=filehashes,controls=geo.controls(),contractSha256=sha(contract_path),sites=[])
negative=[]
for prefix,site in [('haven_city','haven'),('relay','relay'),('meadow','meadow')]:
    place=next(p for p in contract['places'] if p['id']==site);box=place['protectedOriginalAssemblyBlenderM']
    for r in read(R3/'data'/f'proxies_{prefix}.json'):
        if geo.obb_sweep(r,box['min'],box['max']) is not None:negative.append(site+'/'+r['name'])
assert sorted(negative)==sorted(['relay/service_trusses','relay/hangar_link','relay/berth_sign','meadow/hangar_link','meadow/berth_sign'])
report['negativeControlR3']=negative
for prefix,site,meshname in [('haven_city','haven','haven_city_mesh.obj'),('relay','relay','relay_mesh.obj'),('meadow','meadow','meadow_mesh.obj'),('agri','agri_surface','agri_structures.obj'),('mine','mine_surface','mine_structures.obj')]:
    place=next(p for p in contract['places'] if p['id']==site);mesh=groups(R4/'data'/meshname);proxies=read(R4/'data'/f'proxies_{prefix}.json');pgroups=groups(R4/'data'/f'{prefix}_proxies.obj')
    surface=R4/'data'/f'{prefix}_surface.obj'
    terrain=groups(surface) if surface.exists() else {}
    for r in proxies:
        if r['shape']=='triangleSurface' and r['id'] not in pgroups:pgroups[r['id']]=terrain[r['id']]
    pr,cache=proxies_review(proxies,pgroups,place)
    mapping=read(R4/'data'/f'{prefix}_collision-map.json')
    # Terrain parts have a separate OBJ; verify their exact geometry separately.
    parts=[p for p in mapping['parts'] if p['id'] in mesh]
    row=dict(site=site,mesh=surface_review(np.concatenate(list(mesh.values())),place),proxies=pr,coverage=coverage(parts,mesh,proxies,pgroups,cache))
    if surface.exists():
        row['terrain']=surface_review(np.concatenate(list(terrain.values())),place)
        surfaceparts=[p for p in mapping['parts'] if p['collisionRole']=='surface']
        assert len(parts)+len(surfaceparts)==len(mapping['parts'])
        mapped=set();surfacechecks=[];lookup={r['id']:r for r in proxies}
        for p in surfaceparts:
            for key in p['collisionIds']:
                assert key in terrain and key not in mapped and lookup[key]['shape']=='triangleSurface' and p['id'] in lookup[key]['partIds']
                mapped.add(key)
                surfacechecks.append(dict(id=key,outside=0,strategy='same named visible terrain triangles',triangles=len(terrain[key])))
        assert mapped==set(terrain)
        row['surfaceCoverage']=surfacechecks
    else:assert len(parts)==len(mapping['parts'])
    row['passed']=clear(row['mesh']) and clear(pr) and all(p['outside']==0 for p in row['coverage']) and ('terrain' not in row or (clear(row['terrain']) and all(p['outside']==0 for p in row['surfaceCoverage'])))
    report['sites'].append(row);print(site,row['passed'],flush=True)

m=read(NEAR/'manifest.json');assert m['coordinateContractSha256']==sha(contract_path) and m['productionHandoffSha256']==sha(LAB/'SourceData/StellarEnvironment168/production-handoff.json')
place=next(p for p in contract['places'] if p['id']=='haven');cp=m['collisionProposals'];rows=read(safe(NEAR,cp['file']));pgroups=groups(safe(NEAR,cp['obj']))
pr,cache=proxies_review(rows,pgroups,place);near=dict(proxies=pr,parts=[],materialCount=len(m['materials']),sourceBlendHash=sha(safe(NEAR,m['sourceFiles'][0]['file'])))
assert len(rows)==cp['count'] and sha(safe(NEAR,cp['file']))==cp['sha256']
proxyids={r['id'] for r in rows};mapped=[]
for p in m['parts']:
    assert p['siteId']=='haven' and p['renderCollision']=='NoCollision (no UCX, no auto convex)'
    assert np.allclose(np.asarray(p['pivotSiteM'])[[1,0,2]]*100,p['pivotUeCm'])
    for e in p['elements']:
        assert set(e['collisionIds'])<=proxyids
        if e['collisionRole']=='decoration':assert e.get('noCollisionReason') and not e['collisionIds']
        else:assert e['collisionRole']=='solid' and e['collisionIds']
        mapped.extend(e['collisionIds'])
    for lod in p['lods']:
        f=safe(NEAR,lod['reviewObjFile']);assert sha(f)==lod['reviewObjSha256'] and sha(safe(NEAR,lod['fbxFile']))==lod['fbxSha256']
        v,t=geo.load_obj(f);r=surface_review(t,place)
        assert len(t)==lod['triangleCount'] and lod['materialSlots']==p['materialSlots'] and set(lod['materialSlots'])<=set(m['materials'])
        assert np.allclose([v.min(0),v.max(0)],lod['boundsSiteM'],atol=.001)
        r.update(id=p['id'],lod=lod['lod']);near['parts'].append(r)
assert set(mapped)==proxyids
near['passed']=clear(pr) and all(clear(r) and r['degenerates']==0 for r in near['parts'])
report['havenNear']=near
report['passed']=all(r['passed'] for r in report['sites']) and near['passed']
report['limitations']=['No renderer, source generation, Unreal import, engine collision response or user save access.',
 'Continuous fixed-orientation hull translation only; no yaw/pitch/roll or mechanism sweeps.',
 'r4 per-piece coverage samples vertices, centroids and edge midpoints; convex coverage uses supporting planes of rounded proxy face normals. Residuals are reported; this is not exact cooked hull or full surface containment proof.',
 'Haven FBX identity and OBJ geometry checked; independent FBX import, coplanar audit, fine per-element coverage and GPU/LOD remain pending.']
assert all(sha(safe(root,n))==h for label,root in [('r3',R3),('r4',R4),('haven',NEAR)] for n,h in filehashes[label].items()),'Delivery changed during review'
OUT.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(dict(passed=report['passed'],fileCounts=report['fileCounts'],havenMeshes=len(near['parts'])),ensure_ascii=False),flush=True)
