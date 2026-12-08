"""Close MAIN174 CPU acceptance using native output and unchanged delivery IDs.
No engine, player saves, art writes or publishing. All failures stay on disk.
"""
from pathlib import Path
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
import json,hashlib,collections
import numpy as np
import stellar_geometry as geo
LAB=Path(__file__).resolve().parents[1];E=LAB/'Automation/Evidence/NativeCollision-20261026'
ART=LAB.parent/'Starship-Interior/artifacts/gameplay-art'
CLOSE=ART/'ART-GP-006-main173-closeout/staging'
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
def write(p,d):
    assert not p.exists(),p
    p.write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8')
def check_inventory(root):
    result={}
    for line in (root/'SHA256SUMS.txt').read_text().splitlines():
        h,s=line.split('  ',1);p=(root/s).resolve();assert p.is_relative_to(root.resolve()) and sha(p)==h
        assert s not in result;result[s]=h
    actual={p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file()}
    assert actual==set(result)|{'SHA256SUMS.txt'}
    return result
install=read(CLOSE/'install-set.json');inventory=check_inventory(CLOSE);unchanged=[];roots=[]
for member in install['members']:
    root=CLOSE/member['path'];roots.append(root);check_inventory(root)
    assert sha(root/'manifest.json')==member['manifestSha256']
    assert sha(root/'SHA256SUMS.txt')==member['sha256sumsSha256']
    m=read(root/'manifest.json');assert m['deliveryId']==member['deliveryId']
    previous=LAB.parent/'Starship-Interior'/member['supersedes']['path']
    assert sha(previous/'manifest.json')==member['supersedes']['manifestSha256']
    for pattern in ('fbx/*.fbx','obj/*.obj','data/collision_proposals.*'):
        for p in root.glob(pattern):
            rel=p.relative_to(root);assert sha(p)==sha(previous/rel);unchanged.append(str(p.relative_to(CLOSE)))
    for dep in m.get('companionSlices',[]):
        if dep['role']=='installDependency':
            target=(root/dep['path']).resolve();assert target==roots[0].resolve()
            assert sha(target/'manifest.json')==dep['manifestSha256'] and read(target/'manifest.json')['deliveryId']==dep['deliveryId']
for r in install['evidence']:assert sha(CLOSE/r['file'])==r['sha256']
reports=[]
for p in sorted(E.glob('*/native-collision-result.json')):
    d=read(p)
    if d['passed'] and 'A-r4/B-r3' in d.get('scope',''):reports.append((p,d))
assert reports,'Matching native acceptance not complete'
path,native=reports[-1];formal=[h for h in native['hulls'] if h.get('formalHavenSlice')]
assert len(formal)==57 and all(h['passed1mmGeometryTolerance'] for h in formal)
assert all(s['normalizationPassed'] for s in native['socketAfter']['sockets'])
assert all(h['construction']=='defaultBodySetupCook' for h in native['hulls'])
contract=read(LAB/'SourceData/StellarEnvironment168/contract.json');place=next(p for p in contract['places'] if p['id']=='haven')
assert all(sha(LAB/p)==h for p,h in contract['sourceHashes'].items())
volumes=place['newSolidExclusionVolumesBlenderM'];hull=place['hullBlenderM'];route=place['automaticDeparturePolylineBlenderM']
clearance=[]
for h in formal:
    verts=np.asarray(h['cookedVerticesLocalCm']);f=np.asarray(h['cookedTriangles'],int)
    assert f.ndim==2 and f.shape[1]==3 and f.min()>=0 and f.max()<len(verts)
    edges=collections.Counter(tuple(sorted((int(a),int(b)))) for t in f for a,b in zip(t,np.roll(t,-1)))
    assert all(n==2 for n in edges.values()),h['id']
    tri=((verts+np.asarray(h['originUeCm']))/100)[f][:,:,[1,0,2]]
    hits=[]
    for i,v in enumerate(volumes):
        ids=geo.triangle_sweep(tri,v['min'],v['max'])[0]
        if len(ids):hits.append(['static',i,len(ids)])
    for i,(a,b) in enumerate(zip(route,route[1:])):
        ids=geo.triangle_sweep(tri,hull['min'],hull['max'],a,b)[0]
        if len(ids):hits.append(['sweep',i,len(ids)])
    centers=[(np.array(v['min'])+v['max'])/2 for v in volumes]+[(np.array(hull['min'])+hull['max'])/2+np.array(x) for x in route]
    normals=np.asarray([p['normal'] for p in h['cookedPlanesLocalCm']]);points=np.asarray([p['point'] for p in h['cookedPlanesLocalCm']]);ds=np.einsum('ij,ij->i',normals,points)
    for i,c in enumerate(centers):
        local=c[[1,0,2]]*100-np.asarray(h['originUeCm'])
        if np.all(normals@local<=ds+1e-6):hits.append(['containsProtectedCenter',i])
    assert not hits,(h['id'],hits)
    clearance.append(dict(id=h['id'],nativeTriangles=len(tri),closed=True,hits=hits))
bad=[h for h in native['hulls'] if not h['passed1mmGeometryTolerance']]
assert len(bad)==4 and all('/r4-concept/' in h['id'] for h in bad)
failures=[dict(id=h['id'],maxRayErrorCm=max(r['errorCm'] for r in h['axisRays']),supportErrorCm=h['supportErrorCm']) for h in bad]
metrics={k:dict(total=sum(h[k] for h in formal),maximum=max(h[k] for h in formal)) for k in ('cookMilliseconds','queryMilliseconds')}
metrics['queryCount']=sum(h['queryCount'] for h in formal)
metrics['maxAxisRayErrorCm']=max(r['errorCm'] for h in formal for r in h['axisRays'])
# Compare production code/assets against the already accepted MAIN171 package snapshot.
plan=read(LAB/'Automation/Evidence/runtime-package-plan.json');host=Path(plan['host'])
sourceFiles=list((LAB/'Plugins/WayfarerRuntime/Source').rglob('*'));sourceFiles=[p for p in sourceFiles if p.is_file()]
content=[p for p in (LAB/'Content').rglob('*') if p.is_file() and p.suffix in ('.uasset','.umap')]
assert len(content)==plan['assetCount']==5867
for p in sourceFiles+content:assert sha(p)==sha(host/p.relative_to(LAB)),p
candidate=read(LAB/'Automation/Evidence/runtime-candidate.json')
assert sha(LAB/'Plugins/WayfarerRuntime/Binaries/Win64/UnrealEditor-WayfarerRuntime.dll').lower()==candidate['dllHash'].lower()
report=dict(task='MAIN174',formalCpuPassed=True,latestDelivery='1554328 / ART-GP-006-main173-closeout',
    inventoryEntries=len(inventory),actualFiles=len(inventory)+1,unchangedGeometryAndCollisionFiles=unchanged,
    installSetSha256=sha(CLOSE/'install-set.json'),dependencyVerified=True,rawFbxEvidence='socket-source-review.json',
    combinedEvidence='assembly-review.json',nativeEvidence=str(path.relative_to(E)),formalConvexes=57,
    nativeClearance=clearance,metrics=metrics,all181NativePassed=False,conceptProxyFailures=failures,
    socketPolicy='FBX socket node remains authority; known legacy UE importer frame is corrected locally by nativeRotation * rotation(localY,pi). Derived manifest direction is a cross-check only. Native positions preserved.',
    productionUnchanged=dict(runtimeSources=len(sourceFiles),contentFiles=len(content),dll=True),
    installed=False,desktopChanged=False,gpuUsed=False,personalSaveAccessed=False,unityChanged=False,claudeSourceWritten=False,
    rejectedExperiment=dict(evidence='20261026-162948-7bb6759f',reason='Triangulated coplanar faces cause incorrect PhiWithNormal closest-face distance. Direct declared-face constructor rejected, removed from final tool; no engine/runtime installation.'),
    remaining=['Targeted import and materials/text binding in candidate project','Native full-vessel rotation and mechanism movement in combined scene','Shipping/PIE text depth, readability, seams and LOD GPU acceptance'],
    notes=['Native clearance uses continuous fixed-orientation AABB translation plus containment; not arbitrary rotation.',
           'Native ray/cook timings are small isolated-query measurements, not whole-game frame-time acceptance.',
           'Four concept-only ray errors remain real; 1mm tolerance unchanged. Do not install these concepts or ask Claude to change visible silhouettes to hide cooker errors.'])
write(E/'review.json',report)
print(json.dumps({k:report[k] for k in ('formalCpuPassed','inventoryEntries','formalConvexes','metrics','productionUnchanged','all181NativePassed')},ensure_ascii=False))
