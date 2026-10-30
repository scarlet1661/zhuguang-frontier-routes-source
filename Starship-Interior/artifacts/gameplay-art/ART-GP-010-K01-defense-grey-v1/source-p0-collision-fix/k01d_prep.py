# ART-GP-010-P0 (Claude): numpy preparation before the Blender build - site plinths (k01d_site.py), the reference manifest, and the
# ship triangles the build / boards need (current-import set in the Blender build frame B = UE with y negated, float32, with object and
# category ids). Read only on every input; writes only into <work>/data.
# Usage: python k01d_prep.py <source dir> <游戏 root> <work dir>
import sys, os, json, hashlib
import numpy as np
SRC, ROOT, WORK = sys.argv[1:4]
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import k01_ref as K, k01d_site as S, k01d_design as D
os.makedirs(os.path.join(WORK, 'data'), exist_ok=True)
ship = K.Ship(ROOT)
axes = S.site_axes(ship)
CATS = ['hull', 'interior', 'cockpit', 'door_stairs', 'freight_lift', 'antenna', 'radiator', 'landing_gear', 'drives_rcs']
cat_of_obj = np.array([CATS.index(ship.category(k)) for k in range(len(ship.objects))])
sites, grids = {}, {}
for key in S.SITES:
    info, bottom, (us, vs, H) = S.build_site(ship, key, axes)
    sites[key] = info; grids[key + '_us'] = us; grids[key + '_vs'] = vs; grids[key + '_roof'] = H
np.savez_compressed(os.path.join(WORK, 'data', 'roof-grids.npz'), **grids)
# candidates C2 / A2 / A2f (TRANSIT r4 boxes, reference m -> UE cm)
cand = {}
for name, c in ship.r4['candidates'].items():
    tag = {'JC-A2 低矮背脊整流罩': 'A2', 'JC-A2f 背脊贴合（不超运行时整船高度）': 'A2f', 'JC-C2 尾部收纳（不加长）': 'C2'}.get(name)
    if tag:
        b = c['boxM']; lo = K.ref_to_ue(np.array([b['x'][0], b['y'][0], b['z'][0]])); hi = K.ref_to_ue(np.array([b['x'][1], b['y'][1], b['z'][1]]))
        cand[tag] = {'r4Name': name, 'status': c.get('status'), 'boxReferenceM': b, 'ueMinCm': [round(float(v), 4) for v in np.minimum(lo, hi)],
                     'ueMaxCm': [round(float(v), 4) for v in np.maximum(lo, hi)]}
cats = {c: int((cat_of_obj[ship.cur_ids] == i).sum()) for i, c in enumerate(CATS)}
ref = {
    'schema': 'k01def-reference/1', 'id': 'ART-GP-010-P0 reference manifest',
    'basis': 'currentImportMatched (TRANSIT r4 / Codex engineering-data geometrySets): k01 dump objects with reference-membership currentImportedAndBound',
    'sets': ship.info, 'triangleCategories': cats,
    'categoryRule': 'k01_ref.Ship.category: antenna = n01894; radiator / freight_lift / door_stairs / cockpit / landing_gear by object name; collection 05 drives_rcs; '
                    'collection 01c and cabin / habitat / cargo / service / pressure meshes of collection 01 interior; everything else hull',
    'legacyPolicy': 'legacyExcluded (retired armour n01815-n01825 / n01829-n01831, dorsal plate n01763, ...) is never a seat, datum or clearance target',
    'frames': {'reference': 'KestrelExterior.blend dump: metres, +x starboard, +y nose, +z up',
               'ue': 'this package: cm, +X forward, +Y right (starboard), +Z up; UE = 100 * (y_ref, x_ref, z_ref)',
               'blenderBuild': 'cm, +X forward, +Y port, +Z up (as the accepted GP007-P1 FBX); B = (X, -Y, Z) of UE; FBX files keep B values with Lcl Rotation (0,0,180) from axis_forward -Y'},
    'inputs': {k: {'path': v, 'sha256': ship.sha[k]} for k, v in K.REF.items()}, 'pinnedByContract': K.PINNED,
    'candidates': cand, 'sites': {k: {kk: vv for kk, vv in v.items() if kk != 'plinth'} for k, v in sites.items()},
}
json.dump(ref, open(os.path.join(WORK, 'data', 'reference.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump(sites, open(os.path.join(WORK, 'data', 'sites.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
B = (ship.cur * np.array([1.0, -1.0, 1.0])).astype(np.float32)
np.savez_compressed(os.path.join(WORK, 'data', 'ship-current-B.npz'), tris=B, obj=ship.cur_ids.astype(np.int32), cat=cat_of_obj[ship.cur_ids].astype(np.int8),
                    cats=np.array(CATS), names=np.array([o['name'] for o in ship.objects]))
print('K01D_PREP_OK', {k: (v['mountingPlaneZCm'], v['plinth']['exactMinDistanceToShipCm']) for k, v in sites.items()}, cats, flush=True)
