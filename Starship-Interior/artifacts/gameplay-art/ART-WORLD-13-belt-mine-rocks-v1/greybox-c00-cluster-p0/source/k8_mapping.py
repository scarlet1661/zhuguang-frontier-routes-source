# ART-WORLD-13 greybox-c00-cluster-p0 (Claude): per-instance mapping for engineering (row -> installed display / query -> proposed private
# display FBX, unchanged query, measured deviations) and the rollback. Reads survey.json, build-report.json, metrics.json, params.json.
# Usage: python k8_mapping.py <survey.json> <build dir> <metrics.json> <params.json> <out json>
import sys, json, os
sys.dont_write_bytecode = True
SVJ, BLD, MET, PRM, OUT = sys.argv[1:6]
S = json.load(open(SVJ, encoding='utf-8')); B = json.load(open(os.path.join(BLD, 'build-report.json'), encoding='utf-8')); M = json.load(open(MET, encoding='utf-8')); P = json.load(open(PRM, encoding='utf-8'))
rows = {}
for iid, inst in S['instances'].items():
    r = inst['row']; b = B[iid]; m = M['instances'][iid]; name = os.path.splitext(os.path.basename(b['fbx']))[0]
    rows[iid] = dict(
        row=dict(id=iid, layer=r['layer'], asset=r['asset'], visualAsset=r.get('visualAsset'), locationUeCm=r['locationUeCm'], scale=r['scale'],
                 transform='unchanged (location, axes, scale as installed)'),
        role=P['instances'][iid]['role'], sharedAssetRows=inst['shareCount'],
        installedDisplay=r.get('visualAsset') or r['asset'], installedQuery=inst['queryAsset'],
        proposedDisplay=dict(asset='/Game/Inspection713Grey/' + name, fbx=b['fbx'], sha256=b['sha256'], triangles=b['triangles'], sourceFbx=b['source']),
        proposedQuery=dict(asset=inst['queryAsset'], note='unchanged; the display is cut-only, so it lies inside this query (bounds containment of WayfarerBeltEnvironment.cpp :57-58 holds)'),
        cuts=P['instances'][iid]['cuts'],
        deviationsForEngineering=dict(maxRetreatInsideQueryM=m['maxRetreatInsideQueryM'], meanRetreatOnCutFacesM=m['meanRetreatOnCutFacesM'], removedVolumeShare=m['removedShare'],
                                      approachFarPx=dict(visibleBefore=m['visiblePxBefore'], visibleAfter=m['visiblePxAfter'], missingDisplayOpenSky=m['missingDisplayPx'],
                                                          queryProtrudesOver1m=m['pixelsQueryProtrudesOver1m'], maxQueryProtrudesOverOwnSurfaceInViewM=m['maxQueryProtrudesOverOwnSurfaceInViewM']),
                                      routeMinDistanceM=m['routeMinDistanceM'], passageClearanceBeyondHullM={k: v[iid] for k, v in M['passage'].items()}),
        checks=b['checks'])
out = dict(task='MAIN713 follow-up: upper-left rock cluster, selected layout, one private-display greybox', instances=rows, unchanged=['D10 (engineering supplement 15:04)', 'C04', 'C05', 'C07', 'every other row', 'all shared meshes', 'all queries'],
           notch=M['notch'], gaps=M['gaps'], frame=M['frame'],
           engineeringPrerequisite='WayfarerBeltEnvironment.cpp accepts a visualAsset only on C00 and only the published notch path (:44-45), and pairs any visualAsset with the C00 query (:47-50). Before these rows can load: replace that with a per-ID {display, query} list where C00 keeps /Game/Inspection669Contact/SM_C00Notch_Query and every other row keeps /Game/World428/Placed/SM_W04_Mine_<kind>. Otherwise the whole table is rejected (WayfarerGameRuntime.cpp:73).',
           rollback=['Table first: remove visualAsset from C01, C02, C08, C09, C10 and set C00 back to /Game/Inspection669/SM_W04_Mine_RockMain_C00Notch (the published notch display).',
                     'Then, if the program was generalised, it can stay (rows without visualAsset load as before) or be reverted after the table.',
                     'Delete the /Game/Inspection713Grey assets. Queries were never changed, so collision, the four MAIN713 manual cases and the approach route need no rollback.',
                     'Never pair a reverted program (C00-only whitelist) with a table that still carries these visualAssets: the table would be rejected at startup.'])
json.dump(out, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1); print('mapping', list(rows))
