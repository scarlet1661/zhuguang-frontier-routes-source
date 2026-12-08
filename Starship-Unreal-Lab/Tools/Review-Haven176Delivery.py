"""Read-only raw FBX / identity review of the MAIN175 marker patch."""
from pathlib import Path
import ast,struct,zlib,array,json,hashlib,importlib.util
LAB=Path(__file__).resolve().parents[1];E=LAB/'Automation/Evidence'
ART=LAB.parent/'Starship-Interior/artifacts/gameplay-art'
BASE=ART/'ART-GP-006-main173-closeout/staging/ART-GP-006A-haven-r4'
PATCH=ART/'ART-GP-006-main175-marker-slot/staging'
OUT=E/'HavenIntegration-20261026/marker-source-review.json'
assert not OUT.exists()
source=E/'AgricultureLoop-20261025/review_art.py'
nodes=[n for n in ast.parse(source.read_text(encoding='utf-8-sig')).body if isinstance(n,ast.FunctionDef) and n.name in {'parse_fbx','children','propmap'}]
exec(compile(ast.Module(body=nodes,type_ignores=[]),str(source),'exec'),globals())
spec=importlib.util.spec_from_file_location('fixed_hash_review',LAB/'Tools/Verify-StellarCollision.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
read=mod.read;sha=mod.sha
receipt=mod.verify_package(PATCH);m=read(PATCH/'manifest.json')
assert sha(LAB.parent/m['interface']['path'])==m['interface']['sha256']
assert sha(BASE/'manifest.json')==m['baseline']['manifestSha256']
rel=m['parts'][0]['fbxFile'];assert sha(BASE/rel)==m['baseline']['replacedFbx']['sha256'];assert sha(PATCH/rel)==m['parts'][0]['fbxSha256']
before,after=[parse_fbx(p/rel) for p in (BASE,PATCH)]
obj=[next(n for n in tree if n['name']=='Objects') for tree in (before,after)]
geom=[children(x,'Geometry')[0] for x in obj]
kept=[]
for name in ('Vertices','PolygonVertexIndex','Edges','LayerElementNormal','LayerElementUV','LayerElementSmoothing'):
    assert children(geom[0],name)==children(geom[1],name),name;kept.append(name)
models=[{x['props'][1]:x for x in children(o,'Model')} for o in obj]
assert models[0].keys()==models[1].keys()
parents=[]
for tree,objects,models0 in zip((before,after),obj,models):
    byid={x['props'][0]:x['props'][1] for x in children(objects,'Model')}
    edges=children(next(x for x in tree if x['name']=='Connections'),'C')
    parents.append(sorted((byid[c['props'][1]],byid.get(c['props'][2],'ROOT')) for c in edges if c['props'][0]=='OO' and c['props'][1] in byid))
assert parents[0]==parents[1]
for key in models[0]:assert propmap(models[0][key])==propmap(models[1][key]),key
assert next(n for n in before if n['name']=='GlobalSettings')==next(n for n in after if n['name']=='GlobalSettings')
matnames=[x['props'][1].split('\0')[0] for x in children(obj[1],'Material')]
assert matnames==['MI_AGP006_Berth07Green','MI_AGP006_Berth07Guide'],matnames
indices=list(children(children(geom[1],'LayerElementMaterial')[0],'Materials')[0]['props'][0])
assert indices.count(0)==12 and indices.count(1)==24 and len(indices)==36
v=list(children(geom[1],'Vertices')[0]['props'][0]);v=list(zip(v[::3],v[1::3],v[2::3]));idx=list(children(geom[1],'PolygonVertexIndex')[0]['props'][0]);faces=[];face=[]
for i in idx:
    face.append(i if i>=0 else -i-1)
    if i<0:faces.append(face);face=[]
for slot,face in zip(indices,faces):
    xs=[abs(v[i][0]) for i in face];lo,hi=(51.8,52.6) if slot==0 else (47.9,48.5)
    assert min(xs)>=lo-1.e-5 and max(xs)<=hi+1.e-5,(slot,xs)
rows=[]
for row in m['collision']['unchangedFiles']:
    # Source package stores collision references, not a new replacement proxy.
    assert sha(BASE.parent/row['file'])==row['sha256']
    rows.append(row)
report=dict(task='MAIN176',passed=True,package=receipt,rawEqual=kept,modelsAndSocketParentsEqual=True,globalsEqual=True,
            vertices=len(v),triangles=sum(len(f)-2 for f in faces),slotTriangles=[24,48],slotSpatialAssignmentPassed=True,
            oldFbxSha256=sha(BASE/rel),newFbxSha256=sha(PATCH/rel),collisionReferences=rows,
            nativeImportVerified=False,gpuVerified=False,installed=False,
            recommendation='Source delta passed. Engineering should import only this marker + one new material, retaining existing contact asset; no changes requested to sockets or geometry.')
OUT.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(dict(passed=True,files=receipt['count'],triangles=report['triangles'],slotTriangles=report['slotTriangles'])))
