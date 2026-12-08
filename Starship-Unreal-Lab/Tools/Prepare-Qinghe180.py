"""Hash-pin reviewed Qinghe sources into a fresh native QA host."""
from pathlib import Path
import importlib.util,shutil,json
import numpy as np
LAB=Path(__file__).resolve().parents[1]
s=importlib.util.spec_from_file_location('q',LAB/'Tools/Review-Qinghe177.py');q=importlib.util.module_from_spec(s);s.loader.exec_module(q)
def prepare(host,evidence):
    root=q.ROOT;receipts=[q.h.verify_package(root/n) for n in ('staging-near','staging-near-r2','staging-far')]
    near=q.h.read(root/'staging-near/manifest.json');fix=q.h.read(root/'staging-near-r2/manifest.json');far=q.h.read(root/'staging-far/manifest.json');replacements={p['id']:p for p in fix['parts']}
    for d in far['dependsOn']:
        assert q.h.sha(root/d['staging']/'manifest.json')==d['manifestSha256'];assert q.h.sha(root/d['staging']/'SHA256SUMS.txt')==d['sha256sumsSha256']
    plan=dict(scope='MAIN180-qinghe-isolated',meshes=[],parts=[],materials={},materialLimitations=['Flat authored colors only. Terrain layer textures, greenhouse transmission and river shading require separate art/material acceptance.'])
    (host/'Input').mkdir()
    for folder,m in [(root/'staging-near',near),(root/'staging-far',far)]:
        proxies={p['id']:p for p in q.h.read(folder/'data/collision_proposals.json')}
        for key,r in m['materials'].items():
            recipe={k:r[k] for k in ('baseColorLinear','roughness','metallic')};recipe['engineEmissionLinear']=r.get('emissiveColorLinear',[0,0,0])
            if key in plan['materials']:assert plan['materials'][key]==recipe
            plan['materials'][key]=recipe
        for p in m['parts']:
            terrain=p['collisionRole']=='surface';part=dict(id=p['id'],pivotUeCm=p['pivotUeCm'],terrain=terrain,collisions=[proxies[i] for i in p['collisionIds']],probes=[])
            for lod in p['lods']:
                file=folder/lod['fbxFile'];digest=lod['fbxSha256']
                if p['id'] in replacements:
                    r=replacements[p['id']];file=root/'staging-near-r2'/r['fbxFile'];digest=r['fbxSha256']
                assert q.h.sha(file)==digest;shutil.copy2(file,host/'Input'/file.name)
                tree=q.parse_fbx(file);g=q.children(next(n for n in tree if n['name']=='Objects'),'Geometry')[0];raw=np.array(q.value(g,'Vertices')).reshape(-1,3);ue=(raw*[100,-100,100]).astype(np.float32).astype(float)
                spec=dict(name=file.stem,file=file.name,sha256=digest,triangles=lod['triangleCount'],slots=lod['materialSlots'],min=ue.min(0).tolist(),max=ue.max(0).tolist(),terrain=terrain,boundToleranceCm=.001,sourcePositionsCm=ue.tolist(),conversionLimitCm=float(np.abs(ue).max())*3e-7+.001)
                plan['meshes'].append(spec)
                if terrain:
                    ids=q.value(g,'PolygonVertexIndex');tri=[];face=[]
                    for i in ids:
                        face.append(i if i>=0 else -i-1)
                        if i<0:
                            for j in range(1,len(face)-1):tri.append([face[0],face[j],face[j+1]])
                            face=[]
                    # Native collision accuracy is measured against the exact
                    # float32 imported geometry, separately from source conversion.
                    native=ue[np.array(tri)[np.linspace(0,len(tri)-1,65,dtype=int)]].mean(1)+p['pivotUeCm']
                    part['probes']=(native[:,[1,0,2]]/100).tolist()
            if not terrain:
                for c in part['collisions']:
                    if c['shape']=='box':
                        # Along the box's own Z axis only if its top is world-up.
                        if np.dot(c['axisZ'],[0,0,1])>.99999:part['probes'].append((np.array(c['centre'])+np.array(c['axisZ'])*c['half'][2]).tolist())
            plan['parts'].append(part)
    assert len(plan['parts'])==51 and len(plan['meshes'])==53
    q.h.write(host/'Input/qinghe-plan.json',plan);q.h.write(evidence/'plan.json',plan);q.h.write(evidence/'packages.json',receipts)
