"""Fixed read-only engineering inventory for Claude DETAIL03, never changes assets."""
from pathlib import Path
import json,hashlib,collections
L=Path(__file__).resolve().parents[1];D=L/'Docs/ArtContracts'
def read(p):return json.loads(p.read_text('utf-8-sig'))
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
m=read(L/'SourceData/import-manifest.json');parts={p['id']:p for p in m['parts']}
s={p['id']:p for p in read(L/'SourceData/ship.json')['parts']}
b={p['actor']:p for p in read(L/'SourceData/runtime-bindings.json')['actors']}
c=read(L/'SourceData/runtime-cabin-bindings.json');dynamic={p['id'] for p in c['items']}
groups=collections.OrderedDict()
def ids(a,z):return ['part_'+str(i).zfill(5) for i in range(a,z+1)]
groups['P1_port_service_cabinet']=ids(227,237)
groups['P2_starboard_service_cabinet']=ids(240,250)
for side,key in [(-1,'P1_port_service_cabinet'),(1,'P2_starboard_service_cabinet')]:
    groups[key]+=[p['id'] for p in m['parts'] if p['name'].startswith('ServiceMesh_') and -895<p['origin'][0]<-835 and abs(p['origin'][1]-side*204)<.01 and 65<p['origin'][2]<145 and p['id']>='part_01560']
groups['P3_rear_diagnostic_and_tool_mounts']=ids(253,267)
groups['P4_cargo_cold_unit_and_upper_pipe_fittings']=ids(270,275)+['part_01728','part_01730']
groups['P4_cargo_cold_unit_and_upper_pipe_fittings'] += [p['id'] for p in m['parts'] if p['name'].startswith('CargoMesh_') and -720<p['origin'][0]<-250 and abs(abs(p['origin'][1])-290)<.01 and 235<p['origin'][2]<265 and p['slots']==['mat_0000']]
chosen=[p for a in groups.values() for p in a];assert len(chosen)==len(set(chosen))
refs=[];hashes={}
for path in ['SourceData/import-manifest.json','SourceData/ship.json','SourceData/runtime-bindings.json','SourceData/runtime-cabin-bindings.json','SourceData/runtime-cargo-bindings.json']:
    hashes[path]=sha(L/path)
for group,ids0 in groups.items():
    for pid in ids0:
        p=parts[pid];binding=b[pid]
        assert pid not in dynamic and p['kind']=='visual' and not binding['mechanism'] and not binding['collisionEnabled'] and not binding['blocksPawn']
        assert s[pid]['active'] and s[pid]['visible'] and binding['node']=='part_00000'
        asset='Content/Wayfarer/Meshes/'+Path(p['fbx']).stem+'_'+pid+'.uasset';assert (L/asset).is_file()
        hashes['SourceData/FBX/'+p['fbx']]=sha(L/'SourceData/FBX'/p['fbx'])
        refs.append(dict(group=group,**p,nativeAsset='/Game/Wayfarer/Meshes/'+Path(asset).stem,nativeSha256=sha(L/asset),sourceTransform=s[pid]['matrix'],parent=s[pid]['parent'],binding=binding))
protectedText=[t for t in c['texts'] if -1000<t['position'][0]<-180]
labels=[p for p in m['labels'] if -1000<p['origin'][0]<-180 and abs(p['origin'][1])<340]
contract=dict(task='ART-FUT-DETAIL-03-workbay-cargo-equipment',engineeringTask='MAIN207',owner='Claude aesthetics/assets; Codex technical acceptance/integration',
 authorization='User 2026-10-28 asked for a substantial Claude task; isolated replacement candidates only, no installation.',
 axes='Unreal centimetres: X forward, Y right, Z up. Retain each original FBX transform and pivot; no double transform.',
 groups=groups,referenceParts=refs,sourceHashes=hashes,protectedRuntimeTextPlanes=protectedText,protectedSourceLabels=labels,
 budgets=dict(lod0Triangles=60000,lod1Triangles=30000,lod2Triangles=10000,max2KAtlasSets=2,maxMaterialSlotsPerPart=2),
 boundaries=['Whitelist only; original per-part bounds/pivots/parent/contact planes are design limits. Export tolerance .05cm is not permission for expansion or intentional gaps.',
 'No new or altered collision, UCX, navigation, physics, lights, emission, transparencies, labels, screens, textures containing words, interactions or animation.',
 'Retain original connection/support footprints. No guessed pipe expansion, floating clamps, coplanar visible layers or normal-only concealment of broken geometry.',
 'Keep corridors, door and stair sweeps, cargo paths and berth/case standards unchanged. No part merging, deletions, new capacities, upgrades or gameplay.',
 'P1 is the full representative sample. Other whitelist batches may proceed in greybox while P1 is reviewed; final material rollout follows sample acceptance.',
 'Reuse design evidence and parts intentionally, but preserve each unique sourceId/part/FBX mapping and all three LOD contact planes.',
 'Original geometry may be imperfect. If improvement requires extra envelope or changed adjacent mesh, deliver a separate measured proposal; never clamp vertices or alter tests to pass.',
 'GPU/dynamic LOD and production integration remain Codex pending; CPU visuals and static measurements are labelled separately.'],
 protected=dict(dynamicCabinItems='All runtime-cabin-bindings items excluded from replacement',cargo='All RuntimeCargo and cargo berth, latch, crate, lift, movable valve and upgrades excluded',frozen='DETAIL02 P1-P4, console r3, corridor/drop ceilings, hull, signage/HUD, Unity and saves remain untouched'),
 cameras=[dict(name='service_aisle',eyeCm=[-760,0,168],targetCm=[-865,-204,120],fov=76),dict(name='service_rear',eyeCm=[-780,0,168],targetCm=[-952,0,140],fov=76),dict(name='cargo_cold_unit',eyeCm=[-480,-100,168],targetCm=[-480,-294,148],fov=76)],
 staging='Starship-Interior/artifacts/gameplay-art/ART-FUT-DETAIL-03-workbay-cargo-equipment-v1/staging-p1 .. staging-p4',gpuVerified=False,installed=False)
path=D/'ART-FUT-DETAIL-03-workbay-cargo-equipment.json';assert not path.exists();path.write_text(json.dumps(contract,ensure_ascii=False,indent=2),'utf-8')
print(json.dumps(dict(parts=len(refs),groups={k:len(v) for k,v in groups.items()},sha256=sha(path),dynamicExcluded=True),ensure_ascii=False))
