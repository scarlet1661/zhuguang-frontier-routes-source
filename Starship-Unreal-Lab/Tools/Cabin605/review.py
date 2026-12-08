"""Compare inspected native normals with the untouched source; no game changes."""
from pathlib import Path
import hashlib
import importlib.util
import json
import numpy as np

L=Path(__file__).resolve().parents[2]
E=L/'Automation/Evidence/Cabin605'
read=lambda p:json.loads(Path(p).read_bytes())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def ref(p):return dict(path=str(p),sha256=sha(p))
parser=L.parent/'Starship-Interior/artifacts/gameplay-art/ART-FUT-DETAIL-02-cockpit-equipment-v1/staging-p1/source/fbx_raw.py'
spec=importlib.util.spec_from_file_location('normal605_raw',parser);raw=importlib.util.module_from_spec(spec);spec.loader.exec_module(raw)
inputs=read(E/'inputs.json');native=read(E/'native-r2/read.json')
manifest={r['id']:r for r in read(L/'SourceData/import-manifest.json')['parts']}
rows=[]
for r in inputs['parts']:
    pid=r['id'];p=manifest[pid];mesh=native['meshes'][pid]
    s=raw.model_mesh(L/'SourceData/FBX'/p['fbx'],pid)
    v=np.array(s['vertices'])*[100,-100,100]+p['origin'];tri=v[np.array(s['polygons'],int)]
    ns=np.array(next(iter(s['normals'].values()))).reshape(-1,3,3)*[1,-1,1]
    expected={tuple(sorted(tuple(np.round(q,3)) for q in t)):i for i,t in enumerate(tri)}
    assert len(expected)==len(tri)
    seen=[];max_pos=0.;max_normal=0.;max_plane=0.;max_packed=0.
    for section in mesh['sections']:
        vs=np.array(section['positions']);normals=np.array(section['normals'])
        for ix in np.array(section['indices'],int).reshape(-1,3):
            points=vs[ix];n=normals[ix]
            key=tuple(sorted(tuple(np.round(q,3)) for q in points));i=expected[key];seen.append(i)
            order=np.argmin(np.linalg.norm(points[:,None,:]-tri[i][None,:,:],axis=2),axis=1)
            assert len(set(order))==3
            max_pos=max(max_pos,float(np.linalg.norm(points-tri[i][order],axis=1).max()))
            a=n/np.linalg.norm(n,axis=1)[:,None];b=ns[i][order]/np.linalg.norm(ns[i][order],axis=1)[:,None]
            # UE FPackedNormal stores signed int8, RoundToInt32(v*127),
            # then GetVectorRegister multiplies by float32(1/127).
            # Compare that actual encoding, not an arbitrary angle limit.
            scaled=b.astype(np.float32)*np.float32(127)
            packed=np.clip(np.floor(scaled+np.float32(.5)),-128,127).astype(np.float32)
            decoded=packed*np.float32(1/127)
            max_packed=max(max_packed,float(np.abs(n-decoded).max()))
            max_normal=max(max_normal,float(np.degrees(np.arccos(np.clip(np.sum(a*b,axis=1),-1,1))).max()))
            g=np.cross(points[1]-points[0],points[2]-points[0]);g/=np.linalg.norm(g)
            max_plane=max(max_plane,float(np.degrees(np.arccos(np.clip(abs(a@g),0,1))).max()))
    assert sorted(seen)==list(range(len(tri))) and max_pos<.001
    assert max_packed<1e-6, (pid,max_packed,max_normal)
    rows.append(dict(id=pid,triangles=len(seen),maxPositionDifferenceCm=max_pos,
                     maxSourceNormalDifferenceDegrees=max_normal,maxNativeCornerToPlaneDegrees=max_plane,
                     maxPackedNormalComponentError=max_packed,
                     normalMapConnected=any(native['materials'][s['material']]['inputs']['normal']['node'] is not None for s in mesh['slots']),
                     recomputeNormals=mesh['recomputeNormals']))
assert all(not r['normalMapConnected'] for r in rows)
safety=read(E/'native-r2/read-safety.json');protection=read(E/'protection.json')
assert safety['exitCode']==0 and safety['windows']==0 and safety['endpoints']==0 and protection['productionUnchanged'] and protection['isolatedAssetsUnchanged']
report=dict(task='MAIN605',decision='Exclude native normal import and normal-texture causes on the two identified receivers.',
    inspectionPassed=True,gpuVerified=False,installed=False,gameChanged=False,
    meshes=rows,
    findings=['Native triangles match the source, and corner normals match UE signed-int8 packing; neither material connects the Normal input.',
              'Several bright/dark screen samples map to the same flat source triangle, so the observed boundary should not be sculpted into a new panel.',
              'Both instances use the original procedural industrial material family. This read does not isolate BaseColor variations or the actual light/shadow source.',
              'Previous MAIN205 high-bay sampling fix remains unchanged. Do not repeat its filter/radius sweep or claim this read solved the visible shading.'],
    limitations=['Native asset read, not a fresh loaded-game scene capture. No GPU shadow buffer or current light isolation was run.',
                 'Only part_00122 and part_02243 were checked; no claim about every cabin mesh or shader.'],
    evidence=[ref(E/'native-r2/read.json'),ref(E/'native-r2/read-safety.json'),ref(E/'protection.json'),ref(parser),
              ref(Path('C:/Program Files/Epic Games/UE_5.8/Engine/Source/Runtime/RenderCore/Public/PackedNormal.h'))],
    correctedComparison='Initial <0.1 degree assumption was not an Unreal import contract. The observed difference is checked against the actual FPackedNormal encoder/decoder component by component; it is not repaired or hidden by a relaxed angular threshold.',
    failedAttempt='native/read.log: Python property access used dot syntax for editor-only imported_material_slot_name. Corrected to get_editor_property; failure retained. No game asset defect.',
    next='Claude MAIN604 geometry scope unchanged. For engineering shading work, use one bounded current-view direct-light/receiver diagnostic; do not invent normal repairs or tune many parameters.')
(E/'review.json').write_bytes(json.dumps(report,ensure_ascii=False,indent=2).encode())
print(json.dumps(dict(rows=rows,inspectionPassed=True,gameChanged=False),ensure_ascii=False))
