"""Create an evidence-bound author task for unchanged, visibly round service tools."""
from pathlib import Path
from prepare import L,E,read,sha,write
G=L.parent;A=G/'Starship-Interior/artifacts/gameplay-art'
manifest={p['id']:p for p in read(L/'SourceData/import-manifest.json')['parts']}
ship={p['id']:p for p in read(L/'SourceData/ship.json')['parts']}
bindings={p['actor']:p for p in read(L/'SourceData/runtime-bindings.json')['actors']}
ids=[f'part_{i:05}' for i in range(1676,1688)];backup=[f'part_{i:05}' for i in range(1720,1723)]
rows=[]
for pid in ids+backup:
    p=manifest[pid];s=ship[pid];b=bindings[pid]
    assert not b['mechanism'] and not b['collisionEnabled'] and s['visible']
    native='/Game/Wayfarer/Meshes/'+Path(p['fbx']).stem+'_'+pid
    f='Content/'+native.removeprefix('/Game/')+'.uasset';assert (L/f).is_file()
    rows.append(dict(p,group='main' if pid in ids else 'backup',nativeAsset=native,nativeSHA256=sha(L/f),
        sourceFBX='SourceData/FBX/'+p['fbx'],sourceSHA256=sha(L/'SourceData/FBX'/p['fbx']),
        sourceTransform=s['matrix'],sourceParent=s['parent'],binding=b))
assert sum(p['triangles'] for p in rows if p['group']=='main')==5760
assert sum(p['triangles'] for p in rows if p['group']=='backup')==664
imgs=read(E/'originals-for-claude.json')
contract=dict(task='MAIN595',goal='MAIN577 normal-play hard-surface and material quality; unchanged tools only',owner='Claude author / Codex integration',
    evidence=dict(path=str(E/'originals-for-claude.json'),sha256=sha(E/'originals-for-claude.json'),images=imgs['images'],
        observation='Four hanging tools still read as round pipe, U head and ring. The newly accepted P3 dark board makes their existing rounded construction conspicuous; wheel yellow rim reads as a uniformly soft tube. Do not rework the boards or pump.'),
    parts=rows,
    main=dict(parts=ids,objects=4,partsPerObject=['shaft','open head','end ring'],originalTriangles=5760,
        goal='Make the four existing complete tools read as forged/machined service tools: broader readable faces, deliberate bevels and metal roughness separation, preserving the U-head/ring-ended identity.',
        allowed='Inward-only local cross-section/facet/bevel changes inside the original solid envelope; preserve overall length, jaw opening, ring opening, part origins and join/clip interface surfaces. Keep original assembly; no moving or replacing tool category.',
        forbidden='No exterior expansion, extra teeth/screws, invented handles, decorative text, micro-scratch noise as the main change, or brighter scene/exposure.',
        lodTriangleCaps=[4096,2400,1200],originalPerTool=1440,
        protection=['part_00262/265 tool boards and part_00263/264/266/267 clips from installed MAIN594 remain untouched',
            'Preserve shaft section within each clip coverage plus 1 cm margin; preserve existing0.45cm clearance rather than moving a tool to hide it.',
            'Original shaft/head/ring contacts preserved, report inherited gaps separately. Existing silhouette extremes and jaw/ring holes stay in place.',
            'Main source origins are mixed: shafts/heads at ship origin, rings have nonzero origins. Never recenter all exports.']),
    backup=dict(parts=backup,originalTriangles=664,goal='Existing handwheel yellow coated metal rim versus bare metal spokes, visible in the same service view.',
        allowed='UV0 and private material only, geometry/normals/vertex positions/parent/transforms unchanged; retain warm yellow identity, not rubber.',
        forbidden='No wheel movement, extra controls, new assembly, collision or mechanical logic. Original runtime binding is visual/static even though source hierarchy has Node1716.',
        lod='Reuse original geometry; no duplicate LOD files required for this UV/material-only backup.'),
    materials=dict(textureCap=1024,sets=1,privateInstancesMax=2,slotsPerPart=1,keepOriginalSlotNames=True,
        channels='BC sRGB; ORM linear R AO/G roughness/B metallic; optional DirectX normal only if broad visible benefit warrants it. No need for noise-only normal.',
        reuse='Prefer existing installed base material M_C03_Exterior; private MI only. Do not edit shared MI_mat_0026/0012/0003 or WorkbayA/B.',
        ao='Self/own-tool AO only, do not bake old board, clip or pump shadows into reusable material.'),
    limits=['Each independent group at most two justified attempts; if no normal-view gain stop with the measured reason, no third attempt.',
        'No edits to accepted MAIN589/591/592/594, frozen DETAIL03 P1-P4, source batches, lighting, collision, personal saves or Unity.',
        'CPU preview is not Unreal approval; engineering decides native import, ordinary comparison and installation.',
        'No new gameplay, tool pickup/animation, marks or icon batch.'],
    cameras=[dict(name='rear',eyeCm=[-780,0,168],targetCm=[-952,0,140],fov=76),dict(name='board',eyeCm=[-760,0,168],targetCm=[-865,-204,120],fov=76)],
    deliverable=dict(root='Starship-Interior/artifacts/gameplay-art/ART-K01-03-service-tools-v1',source='source-p0',candidate='candidate-p0',
        files=['editable source/generator','main per-part3LOD FBX; backup UV-only3FBX only if useful','private material/texture binding table','source SHA/replacement and rollback map','original versus candidate contact/clearance/UV/normal report','normal rear/board before-after max2 pairs per group; no closeup-only benefit claim','README limits and SHA256SUMS.txt'],
        installed=False,unrealVerified=False,gpuVerified=False))
p=L/'Docs/ArtContracts/ART-K01-03-service-tools-main595.json';assert not p.exists();write(p,contract)
print('MAIN595 contract ready:',sha(p),'main12 parts5760 original triangles; backup3 parts664 unchanged triangles.')
