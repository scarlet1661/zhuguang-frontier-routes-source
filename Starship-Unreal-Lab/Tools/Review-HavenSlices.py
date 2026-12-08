"""MAIN172: independent raw-FBX/OBJ and collision preflight, no renderer/importer.
Only reviewed Codex function definitions are reused; author scripts never run.
"""
from pathlib import Path
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
import ast,struct,zlib,array,json,hashlib,math,sys
import numpy as np
LAB=Path(__file__).resolve().parents[1];ROOT=LAB.parent;E=LAB/'Automation/Evidence'
OUT=E/'NavigationAcceptance-20261026/haven-slices-review.json'
assert OUT.parent.is_dir() and not OUT.exists()
sys.path.insert(0,str(LAB/'Tools'));import stellar_geometry as geo
cross=lambda a,b,c:(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
reused={}
def reuse(path,names):
    src=path.read_text(encoding='utf-8-sig');reused[str(path.relative_to(LAB))]=hashlib.sha256(path.read_bytes()).hexdigest()
    nodes=[n for n in ast.parse(src).body if isinstance(n,ast.FunctionDef) and n.name in names]
    assert {n.name for n in nodes}==names
    exec(compile(ast.Module(body=nodes,type_ignores=[]),str(path),'exec'),globals())
reuse(E/'AgricultureLoop-20261025/review_art.py',{'parse_fbx','children','propmap'})
reuse(E/'SurfaceRoutes-20261025/review_port_fix.py',{'mesh'})
reuse(E/'AgricultureLoop-20261025/check_arrow_overlap.py',{'area','intersection'})
reuse(E/'SurfaceRoutes-20261025/check_port_assembly.py',{'horizontal_overlaps'})
reuse(LAB/'Tools/Review-StellarRepair.py',{'read','sha','safe','hashes','groups','planes','surface_review','proxies_review','clear'})

def nearest_error(a,b):
    worst=0.
    for start in range(0,len(a),256):
        dist=np.linalg.norm(a[start:start+256,None,:]-b[None,:,:],axis=2)
        worst=max(worst,float(dist.min(1).max()))
    return worst
def canonical_triangles(t):
    return sorted(tuple(sorted(tuple(round(float(x),4) for x in v) for v in face)) for face in t)
def matched_topology(a,b):
    # Tolerance-based vertex correspondence avoids rounding-bucket artefacts.
    # Preserve the actual triangle vertex identities, independent of winding.
    av,ai=np.unique(a.reshape(-1,3),axis=0,return_inverse=True)
    bv,bi=np.unique(b.reshape(-1,3),axis=0,return_inverse=True)
    indices=[]
    for start in range(0,len(av),256):
        dist=np.linalg.norm(av[start:start+256,None,:]-bv[None,:,:],axis=2)
        ix=dist.argmin(1);assert np.all(dist[np.arange(len(ix)),ix]<.0001)
        indices.extend(ix.tolist())
    mapped=np.asarray(indices,int)[ai].reshape(-1,3);other=bi.reshape(-1,3)
    return sorted(tuple(sorted(x)) for x in mapped)==sorted(tuple(sorted(x)) for x in other)
def raw_fbx(root,p,lod):
    f=safe(root,lod['fbxFile']);obj=safe(root,lod['reviewObjFile'])
    assert sha(f)==lod['fbxSha256'] and sha(obj)==lod['reviewObjSha256']
    nodes=parse_fbx(f);o,g,verts,faces=mesh(f)
    settings=propmap(next(n for n in nodes if n['name']=='GlobalSettings'))
    models=children(o,'Model');models_mesh=[x for x in models if x['props'][2]=='Mesh'];assert len(models_mesh)==1
    props=propmap(models_mesh[0]);assert settings['UnitScaleFactor']==[100.0] and np.allclose(props['Lcl Rotation'],[0,0,180],atol=1e-6)
    for name,default in [('Lcl Translation',[0,0,0]),('Lcl Scaling',[1,1,1]),('GeometricTranslation',[0,0,0]),('GeometricRotation',[0,0,0]),('GeometricScaling',[1,1,1])]:assert np.allclose(props.get(name,default),default),name
    assert not any(x['props'][1].startswith(('UCX_','UBX_','UCP_','USP_')) for x in models)
    allmat={x['props'][0]:x['props'][1].split('\0')[0] for x in children(o,'Material')}
    connections=children(next(n for n in nodes if n['name']=='Connections'),'C')
    slots=[allmat[x['props'][1]] for x in connections if x['props'][0]=='OO' and x['props'][1] in allmat and x['props'][2]==models_mesh[0]['props'][0]]
    assert slots==lod['materialSlots']==p['materialSlots'],(p['id'],'material slot order')
    assert children(g,'LayerElementUV') and children(g,'LayerElementNormal')
    for layer in children(g,'LayerElementMaterial'):
        indices=children(layer,'Materials')[0]['props'][0]
        assert min(indices)>=0 and max(indices)<len(slots)
    # Explicit exporter convention: raw -> local UE m=(x,-y,z), then pivot;
    # site Blender m=(UE.y,UE.x,UE.z). Do not invoke an engine or float32 importer.
    pivot=np.asarray(p['pivotUeCm'],float)/100
    raw=np.asarray(verts,float);ue=raw*np.array([1,-1,1])+pivot;site=ue[:,[1,0,2]]
    tri=np.asarray(faces,float)*np.array([1,-1,1])+pivot;tri=tri[:,:,[1,0,2]]
    ov,ot=geo.load_obj(obj)
    error=max(nearest_error(site,ov),nearest_error(ov,site))
    assert error<.0001 and len(tri)==len(ot)==lod['triangleCount'],(p['id'],error)
    assert np.allclose([site.min(0),site.max(0)],lod['boundsSiteM'],atol=.0001)
    determinant=np.linalg.det(np.asarray(p['sourceToSiteMatrix'])[:3,:3]);assert abs(determinant-1)<1e-9
    deg=int(np.count_nonzero(np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)<1e-10))
    # File formats can fan triangulate quads differently. Compare triangle
    # multisets only as diagnostic; vertex agreement alone is not topology proof.
    exact=canonical_triangles(tri)==canonical_triangles(ot)
    topology=matched_topology(tri,ot)
    sockets=[]
    for name,expected in p.get('sockets',{}).items():
        model=next(x for x in models if x['props'][1].split('\0')[0]==name)
        mp=propmap(model);t=np.asarray(mp.get('Lcl Translation',[0,0,0]),float)
        # UnitScaleFactor=100: these values are metres, before engine import.
        sockets.append(dict(id=name,rawTranslation=t.tolist(),rawRotation=mp.get('Lcl Rotation',[0,0,0]),declared=expected))
    return dict(id=p['id'],lod=lod['lod'],triangles=len(tri),fbxObjMaxVertexErrorM=error,triangleMultisetMatchesAt1e4=exact,triangleTopologyMatches=topology,degenerates=deg,materialSlots=slots,sockets=sockets),tri

roots={k:ROOT/'Starship-Interior/artifacts/gameplay-art'/name/'staging' for k,name in [('A','ART-GP-006A-haven'),('B','ART-GP-006B-haven-ring')]}
fingerprints={k:hashes(root) for k,root in roots.items()}
contract_path=LAB/'SourceData/StellarEnvironment168/contract.json';contract=read(contract_path)
assert contract['revision']==2 and all(sha(LAB/p)==h for p,h in contract['sourceHashes'].items())
place=next(p for p in contract['places'] if p['id']=='haven')
report=dict(task='MAIN-172',delivery='528afd5',files={k:len(v) for k,v in fingerprints.items()},fileHashes=fingerprints,controls=geo.controls(),reusedCodexModules=reused,parts=[],slices={})
geometry={}
for key,root in roots.items():
    m=read(root/'manifest.json');assert m['coordinateContractSha256']==sha(contract_path) and m['productionHandoffSha256']==sha(LAB/'SourceData/StellarEnvironment168/production-handoff.json')
    if key=='B':assert m['companionSlices'][0]['manifestSha256']==sha(roots['A']/'manifest.json')
    cp=m['collisionProposals'];rows=read(safe(root,cp['file']));pg=groups(safe(root,cp['obj']));pr,_=proxies_review(rows,pg,place)
    assert len(rows)==cp['count'] and sha(safe(root,cp['file']))==cp['sha256']
    lookup={r['id']:r for r in rows};used=set()
    for p in m['parts']:
        assert p['renderCollision']=='NoCollision (no UCX, no auto convex)'
        assert np.allclose(np.asarray(p['pivotSiteM'])[[1,0,2]]*100,p['pivotUeCm'])
        assert np.allclose(np.asarray(p['sourceToSiteMatrix'])[:3,3],p['pivotSiteM'])
        for e in p['elements']:
            assert set(e['collisionIds'])<=set(lookup)
            if e['collisionRole']=='decoration':assert e.get('noCollisionReason') and not e['collisionIds']
            else:assert e['collisionRole']=='solid' and e['collisionIds']
            used.update(e['collisionIds'])
        for lod in p['lods']:
            info,tri=raw_fbx(root,p,lod);info['slice']=key;info['clearance']=surface_review(tri,place)
            report['parts'].append(info);geometry[(p['id'],lod['lod'])]=tri
    assert used==set(lookup)
    report['slices'][key]=dict(parts=len(m['parts']),proxies=pr)
    print('raw FBX slice',key,'checked',flush=True)

# Check actual exported triangles, including cross-slice surfaces. Axis-aligned
# positive-area overlap >1 mm2 only; shared edges are excluded. Oblique faces and
# nearly coplanar surfaces still require the later detailed/GPU review.
overlaps={}
for lod in (0,1):
    tris=[]
    for name in sorted({key[0] for key in geometry}):
        t=geometry.get((name,lod),geometry[(name,0)])
        tris.extend((name,i,tuple(tuple(float(x) for x in v) for v in face)) for i,face in enumerate(t))
    axis_results={}
    for axis,perm in [('z',(0,1,2)),('y',(0,2,1)),('x',(1,2,0))]:
        permuted=[(n,i,tuple(tuple(v[k] for k in perm) for v in t)) for n,i,t in tris]
        hits,comparisons=horizontal_overlaps(permuted)
        axis_results[axis]=dict(comparisons=comparisons,pairs=hits)
    overlaps[str(lod)]=axis_results;print('coplanar LOD',lod,'pairs',sum(len(v['pairs']) for v in axis_results.values()),flush=True)
report['axisAlignedCoplanar']=overlaps
report['geometryPassed']=all(clear(p['clearance']) and p['degenerates']==0 for p in report['parts']) and all(clear(s['proxies']) for s in report['slices'].values())
report['triangleTopologyMatched']=all(p['triangleTopologyMatches'] for p in report['parts'])
report['coplanarPassed']=all(not a['pairs'] for r in overlaps.values() for a in r.values())
report['passed']=report['geometryPassed'] and report['coplanarPassed']
report['limitations']=['No engine import, asset installation, GPU, user input or save access.',
 'Exported FBX/OBJ vertices, slots, transforms, counts and conservative fixed-orientation clearance checked; raw socket transforms recorded, engine facing still pending.',
 'Coplanarity is axis-aligned, exact-plane and >1 mm2; no claim of oblique/near-plane flicker certification.',
 'Convex precision issue remains open; plane residual diagnostics do not certify an exact cooked convex hull.',
 'No rotating hull/mechanism sweep or detailed collision-intent/whole-surface coverage acceptance.']
assert all(sha(safe(roots[k],n))==h for k,items in fingerprints.items() for n,h in items.items()),'Delivery changed during review'
OUT.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(dict(passed=report['passed'],fbxCount=len(report['parts']),files=report['files']),ensure_ascii=False),flush=True)
