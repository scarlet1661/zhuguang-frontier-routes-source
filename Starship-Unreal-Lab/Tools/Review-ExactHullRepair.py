"""MAIN173 independent, read-only CPU audit. No author code, engine or renderer.

Audit declared faces without moving their planes. Interval-style determinant
filter falls back to exact binary rational arithmetic at numerical boundaries.
Whole-triangle coverage is scoped to each delivered mesh, with declared
decoration bbox exclusions reported separately, never hidden as solid coverage.
"""
import os
os.environ['OPENBLAS_NUM_THREADS'] = '1'
from pathlib import Path
from fractions import Fraction
from collections import Counter, defaultdict
import ast, hashlib, itertools, json
import numpy as np
import stellar_geometry as geo

LAB = Path(__file__).resolve().parents[1]
ART = LAB.parent / 'Starship-Interior/artifacts'
PACK = ART / 'gameplay-art/ART-GP-006-hullfix-main171/staging'
BASE = ART / 'stellar-concepts-main165-r4'
OUT = LAB / 'Automation/Evidence/ExactHullRepair-20261026/exact-hull-review.json'
assert not OUT.exists(), 'Keep prior evidence'
# Reuse only our already-reviewed pure OBJ/hash/SAT helpers, not top-level jobs.
ns = dict(np=np, Path=Path, json=json, hashlib=hashlib, geo=geo)
tree = ast.parse((LAB/'Tools/Review-StellarRepair.py').read_text(encoding='utf-8'))
names = {'read','sha','safe','hashes','groups','surface_review','clear'}
exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in names], type_ignores=[]), '<own helpers>', 'exec'), ns)
read, sha, safe, hashes, groups, surface_review, clear = (ns[n] for n in ('read','sha','safe','hashes','groups','surface_review','clear'))

def exact_face_test(points, faces):
    p = np.asarray(points, float); f = np.asarray(faces)
    assert p.ndim == 2 and p.shape[1] == 3 and np.isfinite(p).all()
    assert np.issubdtype(f.dtype, np.integer) and f.ndim == 2 and f.shape[1] == 3
    assert f.min() >= 0 and f.max() < len(p)
    assert len(set(map(tuple, p))) == len(p)
    assert all(len(set(t)) == 3 for t in f)
    edges = Counter(); directed = Counter(); adjacency = defaultdict(set)
    for a,b,c in f:
        for u,v in ((a,b),(b,c),(c,a)):
            edges[tuple(sorted((int(u),int(v))))] += 1; directed[(int(u),int(v))] += 1
            adjacency[int(u)].add(int(v));adjacency[int(v)].add(int(u))
    active = set(map(int, f.ravel())); seen = set(); todo = [next(iter(active))]
    while todo:
        v = todo.pop()
        if v not in seen: seen.add(v);todo.extend(adjacency[v]-seen)
    topology = (seen == active and all(v == 2 for v in edges.values()) and
                all(directed[(u,v)] == directed[(v,u)] == 1 for u,v in edges) and
                len(active)-len(edges)+len(f) == 2)
    t=p[f];normals=np.cross(t[:,1]-t[:,0], t[:,2]-t[:,0]);length=np.linalg.norm(normals,axis=1)
    assert np.all(length>0), 'Degenerate face'
    n=normals/length[:,None];d=np.sum(n*t[:,0],axis=1)
    residual=float(np.max(p@n.T-d));outside=0;fallback=0;max_det=0.0
    rational=None
    for ids in f:
        a,b,c=p[ids];u=b-a;v=c-a;w=p-a
        det=w@np.cross(u,v)
        permanent=(abs(u[1]*v[2])+abs(u[2]*v[1]))*abs(w[:,0])+(abs(u[2]*v[0])+abs(u[0]*v[2]))*abs(w[:,1])+(abs(u[0]*v[1])+abs(u[1]*v[0]))*abs(w[:,2])
        bound=64*np.finfo(float).eps*permanent
        mask=np.ones(len(p),bool);mask[ids]=False
        outside+=int(np.count_nonzero((det>bound)&mask));max_det=max(max_det,float(det.max()))
        uncertain=np.flatnonzero((abs(det)<=bound)&mask)
        if len(uncertain):
            if rational is None:rational=[[Fraction(float(x)) for x in pt] for pt in p]
            ra,rb,rc=(rational[int(i)] for i in ids)
            ru=[rb[k]-ra[k] for k in range(3)];rv=[rc[k]-ra[k] for k in range(3)]
            rn=[ru[1]*rv[2]-ru[2]*rv[1],ru[2]*rv[0]-ru[0]*rv[2],ru[0]*rv[1]-ru[1]*rv[0]]
            for i in uncertain:
                exact=sum(rn[k]*(rational[int(i)][k]-ra[k]) for k in range(3))
                outside+=int(exact>0);fallback+=1
    center=p.mean(0);signed_volume=float(np.sum(np.einsum('ij,ij->i',t[:,0]-center,np.cross(t[:,1]-center,t[:,2]-center)))/6)
    heights=length/np.maximum.reduce([np.linalg.norm(t[:,1]-t[:,0],axis=1),np.linalg.norm(t[:,2]-t[:,1],axis=1),np.linalg.norm(t[:,0]-t[:,2],axis=1)])
    result=dict(points=len(p),vertices=len(active),faces=len(f),closedOrientedConnectedEuler2=topology,
                signedVolumeM3=signed_volume,planeResidualM=residual,exactOutsideFacePointPairs=outside,
                rationalFallbackPairs=fallback,minFaceHeightM=float(heights.min()),passed=bool(topology and signed_volume>0 and outside==0))
    return result,(n,d),active

def coverage(tri, ids, byid, cache, tolerance):
    # A triangle is certified only if all vertices are inside the SAME convex.
    hit=np.zeros(len(tri),bool)
    for key in ids:
        r=byid[key];idx=np.flatnonzero(~hit)
        if r['shape']=='triangleSurface':
            # Relay dish plates use the exact visible triangle surface, not a
            # convex envelope. Do not mistake every triangleSurface for terrain.
            proposed=cache[key]
            # Visible r4 OBJ is rounded to 4 decimal places; repair proxy is
            # full precision. Same indexed triangles must agree within that
            # declared rendering quantization, not an enlarged hull.
            assert proposed.shape==tri.shape and np.max(abs(proposed-tri))<=tolerance,key
            return np.ones(len(tri),bool)
        for start in range(0,len(idx),500):
            subset=idx[start:start+500];p=tri[subset].reshape(-1,3)
            if r['shape']=='box':
                basis,half=geo.obb_basis(r);inside=np.all(np.abs((p-r['centre'])@basis.T)<=half+tolerance,axis=1)
            elif r['shape']=='convex':
                n,d=cache[key];inside=np.all(p@n.T<=d+tolerance,axis=1)
            else:raise AssertionError('Terrain separately verified by unchanged identity')
            hit[subset]=inside.reshape(-1,3).all(1)
        if hit.all():break
    return hit

def proxy_review(rows, pg, old, place):
    cache={};conv=[];boxes=[];contain=[];obb_hits=[];old_by={r['id']:r for r in old}
    assert len(set(r['id'] for r in rows))==len(rows) and set(old_by)==set(r['id'] for r in rows)
    hull=place['hullBlenderM'];path=place['automaticDeparturePolylineBlenderM']
    volumes=place['newSolidExclusionVolumesBlenderM']
    centers=[(np.array(v['min'])+v['max'])/2 for v in volumes]+[(np.array(hull['min'])+hull['max'])/2+np.array(x) for x in path]
    for r in rows:
        prev=old_by[r['id']];assert r['shape']==prev['shape'] and r['partIds']==prev['partIds'] and r['units']=='m'
        if r['shape']=='triangleSurface':
            assert r==prev,'Triangle surface unexpectedly changed'
            if r['id'] in pg:cache[r['id']]=pg[r['id']]
            continue
        assert r['id'] in pg
        if r['shape']=='convex':
            result,nd,active=exact_face_test(r['pointsSiteM'],r['hullFaces']);cache[r['id']]=nd
            result.update(id=r['id'],objExactlyMatchesJson=bool(np.array_equal(pg[r['id']],np.asarray(r['pointsSiteM'])[r['hullFaces']])),vertexIndexSetMatches=(active==set(r['hullVertexIndices'])))
            result['passed'] &= result['objExactlyMatchesJson'] and result['vertexIndexSetMatches'];conv.append(result)
            n,d=nd
            contain += [[r['id'],i] for i,c in enumerate(centers) if np.all(c@n.T<=d+1e-9)]
        else:
            assert r['shape']=='box';basis,half=geo.obb_basis(r)
            delta=max(float(np.max(abs(np.asarray(r[k])-prev[k]))) for k in ('centre','half','axisX','axisZ'))
            corners=np.asarray(list(itertools.product((-1,1),repeat=3)))*half@basis+np.asarray(r['centre'])
            vertices=np.unique(pg[r['id']].reshape(-1,3),axis=0)
            error=float(np.max(np.min(np.linalg.norm(vertices[:,None,:]-corners[None,:,:],axis=2),axis=1)))
            boxes.append(dict(id=r['id'],baselineMaxParameterDelta=delta,objCornerErrorM=error,vertices=len(vertices),triangles=len(pg[r['id']]),passed=bool(delta<=1e-4 and error<1e-10 and len(vertices)==8 and len(pg[r['id']])==12)))
            obb_hits += [[r['id'],'static',i] for i,v in enumerate(volumes) if geo.obb_sweep(r,v['min'],v['max']) is not None]
            obb_hits += [[r['id'],'sweep',i] for i,(a,b) in enumerate(zip(path,path[1:])) if geo.obb_sweep(r,hull['min'],hull['max'],a,b) is not None]
    sat=surface_review(np.concatenate(list(pg.values())),place)
    return dict(convex=conv,boxes=boxes,meshSAT=sat,obbHits=obb_hits,containedProtectedCenters=contain,
                passed=all(x['passed'] for x in conv+boxes) and clear(sat) and not obb_hits and not contain),cache

report=dict(task='MAIN-173',delivery='da2340a',sets=[],identity={},limitations=[
    'CPU only; no Unreal cooked convex, collision queries/performance, rotation/mechanism sweep or GPU certification.',
    'Fixed-orientation continuous AABB sweeps plus static exclusion volumes and convex containment.',
    'Slice triangle exclusions use existing manifest decoration bounds; these are disclosed, not independent semantic proof of element ownership.',
    'Visible art hashes unchanged; this repair does not fix or verify FBX socket facing.'])
allhashes=hashes(PACK);fl=read(PACK/'FILELIST.json')['files']
assert len({x['file'] for x in fl})==len(fl)
unchanged_copies=0
for x in fl:
    f=safe(PACK,x['file']);assert sha(f)==x['sha256'] and f.stat().st_size==x['bytes']
    prefix='copied unchanged from '
    if x['status'].startswith(prefix):assert sha(safe(ART,x['status'][len(prefix):]))==x['sha256'];unchanged_copies+=1
u=read(PACK/'r4-concept/unchanged.json')
for name,vals in u['replacedHere'].items():
    assert sha(safe(BASE,name))==vals['baselineSha256'] and sha(safe(PACK/'r4-concept',name))==vals['newSha256']
unchanged=u['unchangedStillValid']
for name, expected in unchanged.items():
    assert sha(safe(BASE,name))==expected
report['identity']=dict(shaFiles=len(allhashes),fileListEntries=len(fl),unchangedCopies=unchanged_copies,r4Replaced=len(u['replacedHere']),r4Unchanged=len(unchanged))
contract=read(LAB/'SourceData/StellarEnvironment168/contract.json')
assert contract['revision']==2 and all(sha(LAB/p)==h for p,h in contract['sourceHashes'].items())
report['contractSha256']=sha(LAB/'SourceData/StellarEnvironment168/contract.json')
report['controls']=geo.controls()
# Tetrahedron orientation/reversal/interior protrusion controls must distinguish failures.
tet=[[0,0,0],[1,0,0],[0,1,0],[0,0,1]];faces=[[0,2,1],[0,1,3],[0,3,2],[1,2,3]]
assert exact_face_test(tet,faces)[0]['passed']
assert not exact_face_test(tet,[list(reversed(f)) for f in faces])[0]['passed']
assert not exact_face_test(tet+[[1,1,1]],faces)[0]['passed']
for prefix,site,meshname in [('haven_city','haven','haven_city_mesh.obj'),('relay','relay','relay_mesh.obj'),('meadow','meadow','meadow_mesh.obj'),('mine','mine_surface','mine_structures.obj')]:
    place=next(x for x in contract['places'] if x['id']==site);root=PACK/'r4-concept/data'
    rows=read(root/f'proxies_{prefix}.json');pg=groups(root/f'{prefix}_proxies.obj');old=read(BASE/'data'/f'proxies_{prefix}.json')
    result,cache=proxy_review(rows,pg,old,place);byid={r['id']:r for r in rows};mesh=groups(BASE/'data'/meshname)
    part_results=[]
    for p in read(root/f'{prefix}_collision-map.json')['parts']:
        if p['collisionRole']=='surface':continue
        assert p['id'] in mesh
        if p['collisionRole']=='decoration':assert p.get('noCollisionReason') and not p['collisionIds'];continue
        assert p['collisionRole']=='solid' and all(p['id'] in byid[c]['partIds'] for c in p['collisionIds'])
        hit=coverage(mesh[p['id']],p['collisionIds'],byid,cache,1e-4)
        part_results.append(dict(id=p['id'],triangles=len(hit),uncovered=int((~hit).sum())))
    result.update(label=prefix,coverage=part_results,coverageToleranceM=1e-4)
    result['passed'] &= all(x['uncovered']==0 for x in part_results)
    report['sets'].append(result);print(prefix,result['passed'],flush=True)

for label,newname,oldname in [('006A','ART-GP-006A-haven-r2','ART-GP-006A-haven'),('006B','ART-GP-006B-haven-ring-r2','ART-GP-006B-haven-ring')]:
    root=PACK/newname;baseline=ART/'gameplay-art'/oldname/'staging';m=read(root/'manifest.json');oldm=read(baseline/'manifest.json')
    hashes(root);assert m['supersedes']['manifestSha256']==sha(baseline/'manifest.json')
    assert m['coordinateContractSha256']==report['contractSha256'] and m['materials']==oldm['materials']
    cp=m['collisionProposals'];assert sha(root/cp['file'])==cp['sha256'] and sha(root/cp['obj'])==cp['objSha256']
    rows=read(root/cp['file']);old=read(baseline/oldm['collisionProposals']['file']);pg=groups(root/cp['obj'])
    result,cache=proxy_review(rows,pg,old,next(x for x in contract['places'] if x['id']=='haven'));byid={r['id']:r for r in rows}
    part_results=[];fbx=0
    assert len(rows)==cp['count'] and len(m['parts'])==len(oldm['parts'])
    for p,prev in zip(m['parts'],oldm['parts']):
        assert p['id']==prev['id']
        for key in ('pivotSiteM','pivotUeCm','materialSlots','sockets'):
            assert p.get(key)==prev.get(key),(p['id'],key)
        assert len(p['elements'])==len(prev['elements'])
        for a,b in zip(p['elements'],prev['elements']):
            assert {k:v for k,v in a.items() if k!='coverage'}=={k:v for k,v in b.items() if k!='coverage'},(p['id'],a['id'])
        ids=sorted({c for e in p['elements'] if e['collisionRole']=='solid' for c in e['collisionIds']})
        decor=[e for e in p['elements'] if e['collisionRole']=='decoration']
        assert all(e.get('noCollisionReason') and not e['collisionIds'] for e in decor)
        for lod,priorlod in zip(p['lods'],prev['lods']):
            for key,hkey in [('fbxFile','fbxSha256'),('reviewObjFile','reviewObjSha256')]:
                assert sha(root/lod[key])==lod[hkey]==sha(baseline/priorlod[key])
            fbx+=1;_,tri=geo.load_obj(root/lod['reviewObjFile']);hit=coverage(tri,ids,byid,cache,2e-6)
            excluded=np.zeros(len(tri),bool)
            for e in decor:
                low,high=np.asarray(e['boundsSiteM']);excluded |= np.all((tri>=low-.002)&(tri<=high+.002),axis=(1,2))
            part_results.append(dict(id=p['id'],lod=lod['lod'],triangles=len(tri),coveredAllVerticesBySingleProxy=int(hit.sum()),declaredDecorationBBoxExclusions=int(excluded.sum()),uncoveredSolidTriangles=int((~hit&~excluded).sum())))
    result.update(label=label,coverage=part_results,coverageToleranceM=2e-6,fbxUnchanged=fbx,companionReferences=m.get('companionSlices'),socketContractUnchanged=True)
    result['passed'] &= all(x['uncoveredSolidTriangles']==0 for x in part_results)
    report['sets'].append(result);print(label,result['passed'],flush=True)
negative=[]
for prefix,site in [('haven_city','haven'),('relay','relay'),('meadow','meadow')]:
    place=next(x for x in contract['places'] if x['id']==site);b=place['protectedOriginalAssemblyBlenderM']
    negative += [site+'/'+r['name'] for r in read(ART/'stellar-concepts-main165-r3/data'/f'proxies_{prefix}.json') if geo.obb_sweep(r,b['min'],b['max']) is not None]
assert sorted(negative)==sorted(['relay/service_trusses','relay/hangar_link','relay/berth_sign','meadow/hangar_link','meadow/berth_sign'])
report['negativeR3']=negative
assert all(sha(safe(PACK,n))==h for n,h in allhashes.items()), 'Delivery changed while auditing'
report['dataChecksPassed']=all(x['passed'] for x in report['sets'])
report['readyToInstall']=False
OUT.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(dict(passed=report['dataChecksPassed'],shaFiles=len(allhashes),convexCount=sum(len(x['convex']) for x in report['sets']),maxPlaneResidualM=max(c['planeResidualM'] for s in report['sets'] for c in s['convex'])),ensure_ascii=False),flush=True)
