# ART-WORLD-13 reshape-c00-cluster-p1 (Claude): per-instance mapping (row -> installed display / query -> proposed private display, query left
# for the collision step), volumes, nearest approach of the added material to the protected zones, protection results and rollback.
# Usage: python k9_mapping.py <survey.json> <fbx-report.json> <check.json> <out json>
import sys, json
sys.dont_write_bytecode = True
SVJ, FR, CK, OUT = sys.argv[1:5]
S = json.load(open(SVJ, encoding='utf-8')); R = json.load(open(FR, encoding='utf-8')); C = json.load(open(CK, encoding='utf-8'))
rows = {}
for iid, inst in S['instances'].items():
    r = inst['row']; f = R[iid]; a = C['added'][iid]; name = f['fbx'].split('/')[-1][:-4]
    near = {k: v for k, v in a.items() if k.startswith('nearest')}
    rows[iid] = dict(row=dict(id=iid, layer=r['layer'], asset=r['asset'], visualAsset=r.get('visualAsset'), locationUeCm=r['locationUeCm'], scale=r['scale'], transform='unchanged'),
                     role=f['role'], sharedAssetRows=inst['shareCount'], installedDisplay=r.get('visualAsset') or r['asset'], installedQuery=inst['queryAsset'],
                     proposedDisplay=dict(asset='/Game/Inspection713Reshape/' + name, fbx=f['fbx'], sha256=f['sha256'], triangles=f['triangles'], sourceFbx=f['source']),
                     query='not changed in this greybox; collision hook-up waits for the shape choice (the display now extends outside the installed query where material was added)',
                     construction=dict(base=f['base'], precuts=f['precuts'], blocks=f['blocks']),
                     volumeM3=dict(installed=a['volumeInstalledM3'], reshaped=a['volumeReshapedM3']), addedMaterialNearest=near, routeMinDistanceM=a['routeMinDistanceM'],
                     visiblePxApproachFar=C['frame']['visiblePx'][iid], checks=f['checks'])
out = dict(task='MAIN713 upper-left cluster: authorised local silhouette reshape, one isolated single-grey greybox after selected-placement-720.png',
           instances=rows, unchanged=['D10 (locked)', 'C04', 'C05', 'C07', 'every other row', 'all shared meshes', 'all queries'],
           protection=dict(sweeps=C['sweeps'], notch=C['notch']), frame=C['frame'],
           engineeringPrerequisite='The runtime accepts a visualAsset only on C00 with the notch path (WayfarerBeltEnvironment.cpp :44-45) and pairs it with the C00 query (:47-50); a per-ID {display, query} list is needed before these rows can load. Query shapes for the added material are a later step.',
           rollback=['Nothing is installed. If engineering stages these displays: remove the visualAssets from C01, C02, C08, C09, C10 and set C00 back to /Game/Inspection669/SM_W04_Mine_RockMain_C00Notch, table first, then program; delete /Game/Inspection713Reshape.',
                     'Queries were never changed, so collision, the four MAIN713 lines and the route need no rollback. P0 (greybox-c00-cluster-p0) stays frozen as the previous version.'])
json.dump(out, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1); print('mapping', list(rows))
