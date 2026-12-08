# ART-K01-01 shading probe (Claude, user request 2026-11-10): read-only scan of every manifest part for the "streak" defect found on the rear roof.
# For every welded vertex and every smooth group there (corners that share one stored normal) it compares
#   stored normal  /  area-weighted average of the group's face normals  /  corner-angle-weighted average of the same faces.
# A group is "auto" when the stored normal is the area average (within autoTolDeg); its "shift" is the angle between the area average and the angle
# average = how much the stored normal depends on the triangulation instead of on the surface. "bend" = angle between the stored normal and the
# faces it shades (smoothing across a sharp fold bends a flat face a lot).
# numpy only; nothing is written except the report. Usage: python k11_shipscan.py <游戏 root> <views json with installedBase> <out json>
import sys, os, json, time
import numpy as np
G, VIEWS, OUT = sys.argv[1:4]; SRC = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import k1_fbx
T0 = time.time(); SD = os.path.join(G, 'Starship-Unreal-Lab', 'SourceData'); MAN = json.load(open(os.path.join(SD, 'import-manifest.json'), encoding='utf-8'))
BASE = json.load(open(VIEWS, encoding='utf-8'))['installedBase']['parts']; AT = 4.0
def unit(a): return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-30)
def angd(a, b): return np.degrees(np.arccos(np.clip((unit(a) * unit(b)).sum(-1), -1, 1)))
def scan(mm):
    tri = mm['sizes'] == 3; st = mm['starts'][tri]; nT = len(st)
    if nT == 0: return None
    CI = st[:, None] + np.arange(3)[None, :]; P = mm['V'][mm['corners'][CI]].astype(np.float64); CN = mm['N'][CI].astype(np.float64)
    cr = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); AR = np.linalg.norm(cr, axis=1) / 2; ok = AR > 1e-10; FN = cr / np.maximum(2 * AR, 1e-30)[:, None]
    e1 = unit(np.roll(P, -1, 1) - P); e2 = unit(np.roll(P, -2, 1) - P); CA = np.arccos(np.clip((e1 * e2).sum(-1), -1, 1))            # corner angles (nT, 3)
    vid = np.unique(np.round(P.reshape(-1, 3) / 1e-5).astype(np.int64), axis=0, return_inverse=True)[1].reshape(nT, 3)
    keyrows = np.concatenate([vid.reshape(-1, 1), np.round(CN.reshape(-1, 3) / 2e-4).astype(np.int64)], 1); gid = np.unique(keyrows, axis=0, return_inverse=True)[1].reshape(nT, 3); nG = int(gid.max()) + 1
    w_ok = ok[:, None].astype(np.float64); SA = np.zeros((nG, 3)); SW = np.zeros((nG, 3)); cnt = np.zeros(nG, int); first = np.zeros((nG, 3)); garea = np.zeros(nG)
    np.add.at(SA, gid.ravel(), (FN[:, None, :] * (AR[:, None] * w_ok)[:, :, None]).repeat(3, 1).reshape(-1, 3) if False else np.repeat(FN * (AR * ok)[:, None], 3, 0))
    np.add.at(SW, gid.ravel(), (FN[:, None, :] * (CA * w_ok)[:, :, None]).reshape(-1, 3)); np.add.at(cnt, gid.ravel(), 1); np.add.at(garea, gid.ravel(), np.repeat(AR, 3) / 3)
    first[gid.ravel()] = CN.reshape(-1, 3); multi = (cnt > 1) & (np.linalg.norm(SA, axis=1) > 1e-12) & (np.linalg.norm(SW, axis=1) > 1e-12)
    a_auto = angd(first, SA); shift = angd(SA, SW); auto = multi & (a_auto <= AT); bend = angd(CN.reshape(-1, 3), np.repeat(FN, 3, 0)); bend = bend[np.repeat(ok, 3)]
    sm = multi[gid.ravel()][np.repeat(ok, 3)]; bs = bend[sm] if sm.any() else np.zeros(1)
    sh = shift[auto] if auto.any() else np.zeros(1)
    return {'triangles': int(nT), 'groups': int(multi.sum()), 'auto': int(auto.sum()), 'authored': int((multi & ~auto).sum()), 'shiftOver1': int((sh > 1).sum()), 'shiftOver2': int((sh > 2).sum()), 'shiftOver4': int((sh > 4).sum()),
            'shiftMax': round(float(sh.max()), 2), 'areaShiftOver2M2': round(float(garea[auto & (shift > 2)].sum()), 3), 'bendP90': round(float(np.percentile(bs, 90)), 1), 'bendMax': round(float(bs.max()), 1),
            'bendOver25Corners': int((bs > 25).sum()), 'areaM2': round(float(AR.sum()), 2)}
byb = {}
for p in MAN['parts']: byb.setdefault(p['fbx'], []).append(p)
rows = []
for fb, plist in sorted(byb.items()):
    models = k1_fbx.batch_models(os.path.join(SD, 'FBX', fb), wanted={p['id'] for p in plist})
    for p in plist:
        mm = models[p['id']]; src = 'source'
        if p['id'] in BASE: mm = k1_fbx.batch_models(os.path.join(G, BASE[p['id']]['fbx'].replace('/', os.sep)), wanted={p['id']})[p['id']]; src = 'installed candidate'
        r = scan(mm)
        if r: rows.append(dict(r, id=p['id'], name=p['name'], path=p['sourcePath'], file=src, sizeCm=[round(b - a) for a, b in zip(p['boundsMin'], p['boundsMax'])]))
rows.sort(key=lambda r: -r['areaShiftOver2M2'])
json.dump({'rule': 'see the header of k11_shipscan.py; autoTolDeg %.1f; areas in m2 (one third of each adjacent triangle per corner)' % AT, 'parts': rows}, open(OUT, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=0)
tot = lambda k: sum(r[k] for r in rows)
print('K11_SHIPSCAN_OK parts %d tris %d groups %d auto %d authored %d shift>2: %d (%.1f m2) in %.1fs' % (len(rows), tot('triangles'), tot('groups'), tot('auto'), tot('authored'), tot('shiftOver2'), tot('areaShiftOver2M2'), time.time() - T0))
for r in rows[:45]: print('%s %-28s tris %5d grp %5d auth %4d sh>1 %4d sh>2 %4d sh>4 %3d max %5.1f area>2 %6.2f bendP90 %4.1f bendMax %5.1f size %s  %s' % (r['id'], r['name'][:28], r['triangles'], r['groups'], r['authored'], r['shiftOver1'], r['shiftOver2'], r['shiftOver4'], r['shiftMax'], r['areaShiftOver2M2'], r['bendP90'], r['bendMax'], r['sizeCm'], r['path'][:70]))
