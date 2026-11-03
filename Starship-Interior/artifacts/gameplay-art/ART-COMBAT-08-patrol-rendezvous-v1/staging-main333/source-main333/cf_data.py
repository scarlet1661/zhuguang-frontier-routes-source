# ART-COMBAT-08 MAIN333 (Claude): lamp prominence in the player frames (peak level and lit pixels around each lamp, 720p and 1080p) and the
# conflict hooks for engineering (conflict-hooks.json: staging-p0 hooks unchanged + the mid-range halo, lane / enemy facts, occlusion, intervals).
# Usage: python cf_data.py <游戏 root> <staging-p0 dir> <work dir>
import sys, os, json, hashlib
import numpy as np
from PIL import Image
ROOT, P0, W = sys.argv[1:4]
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
P0C = json.load(open(os.path.join(P0, 'data', 'compose.json'), encoding='utf-8'))['images']; CFC = json.load(open(os.path.join(W, 'data', 'compose-conflict.json'), encoding='utf-8'))['images']
SCAN = json.load(open(os.path.join(W, 'data', 'scan.json'), encoding='utf-8'))


def meas(path, pts):
    A = np.asarray(Image.open(path).convert('L')).astype(int); out = []
    for x, y in pts:
        x, y = int(round(x)), int(round(y)); w = A[y - 6:y + 7, x - 6:x + 7]; bg = np.median(A[y - 20:y + 21, x - 20:x + 21]); out.append((int(w.max()), int((w > bg + 40).sum())))
    return out


def lamps(info, key, view):
    flag = 'inSky' if view == 'seat' else 'inFrame'
    return [p['xy'] for p in info.get(key, []) if p.get(flag, True)]


PROM = {'generator': 'cf_data.py', 'metric': 'peak grey level in 13 x 13 px around the lamp head / pixels brighter than the local median + 40', 'frames': {}}
SETS = [('seat', 'far', 'C', 'p0'), ('seat', 'k3', 'A', 'cf'), ('seat', 'k3', 'C', 'cf'), ('seat', 'k3', 'C2', 'cf'), ('chase', 'far', 'C', 'p0'), ('chase', 'k2', 'A', 'cf'),
        ('chase', 'k2', 'C', 'cf'), ('chase', 'k2', 'C2', 'cf')]
for r in ('720', '1080'):
    for view, key, var, src in SETS:
        name = '%s-%s-%s-%s.png' % (view, key, var, r)
        if src == 'p0': info = P0C[name]; path = os.path.join(P0, 'player', name); z = [l['xy'] for l in info['lamps'] if l.get('inSky', l.get('inFrame', True))]; ln = []
        else: info = CFC[name]; path = os.path.join(W, 'player', name); z = lamps(info, 'zone', view); ln = lamps(info, 'lanes', view)
        PROM['frames'][name] = {'zone': meas(path, z), 'lanes': meas(path, ln) if ln else [], 'zoneM': info['zoneM']}
rng = lambda v: '%d–%d' % (min(v), max(v)) if min(v) != max(v) else '%d' % v[0]
def row(view, key, var, r='720'):
    f = PROM['frames']['%s-%s-%s-%s.png' % (view, key, var, r)]; return '峰值 %s · 像素 %s' % (rng([a for a, _ in f['zone']]), rng([b for _, b in f['zone']]))
lane = lambda view, key: (lambda f: '峰值 %s · 像素 %s' % (rng([a for a, _ in f['lanes']]), rng([b for _, b in f['lanes']])))(PROM['frames']['%s-%s-C-720.png' % (view, key)])
PROM['rows'] = [('驾驶座 · C 远处 2.98 km（staging-p0，远景卡）', row('seat', 'far', 'C')), ('驾驶座 · A 约 0.65 km（K3，LOD1）', row('seat', 'k3', 'A')),
                ('驾驶座 · C 约 0.65 km（K3，LOD1）', row('seat', 'k3', 'C')), ('驾驶座 · C2 约 0.65 km（K3，加中距光晕）', row('seat', 'k3', 'C2')),
                ('驾驶座 · 航道门 14 约 0.5 km（K3）', lane('seat', 'k3')), ('追尾 · C 远处 2.98 km（staging-p0）', row('chase', 'far', 'C')),
                ('追尾 · C 约 0.8 km（K2）', row('chase', 'k2', 'C')), ('追尾 · C2 约 0.8 km（K2）', row('chase', 'k2', 'C2')), ('追尾 · 航道门 12 / 13 约 0.5 km（K2）', lane('chase', 'k2'))]
json.dump(PROM, open(os.path.join(W, 'data', 'prominence.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
O = SCAN['occlusion']; iv = SCAN['branches']['D']['intervals']
fmt = lambda spans: ' / '.join('%.1f–%.1f s' % (a, b) for a, b in spans if b - a >= 0.15)       # 0.1 s scan: drop single-sample blips
HK = {'schema': 'ART-COMBAT-08 conflict-hooks/1 (MAIN333)',
      'base': {'path': 'Starship-Interior/artifacts/gameplay-art/ART-COMBAT-08-patrol-rendezvous-v1/staging-p0/data/rendezvous-beacons.json',
               'sha256': sha(os.path.join(P0, 'data', 'rendezvous-beacons.json')), 'note': 'proposal C hooks, rhythm and triggers unchanged'},
      'add': {'id': 'mid-range halo (C2)', 'refs': 'range/patrol/0/left|right|top', 'mesh': 'SM_MK_BuoyFarCard + T_MK_BeaconHalo (ART-FLIGHT-01, unchanged)',
              'when': 'eye distance > 400 m while the buoy shows LOD0 / LOD1 (beyond 1500 m the far card already replaces the mesh)',
              'anchor': 'lamp head = buoy centre + (0, 0, 276) cm, faces the camera', 'screenPx': 'clamp(400 / cm-per-px, 6, 14)', 'tintIntensity': 'same Tint and Intensity as the lamp (in step with the rhythm)'},
      'lanes': {'installed': 'PlaceBuoys slots 0..3 on TwinDrive drills: gate Nearest-1 in slots 0 / 1 (slot gate 1: double flash), Nearest in 2 / 3 (single, +0.5 s); (g x 300, +/-52, -12) m; amber left / teal right',
                'observation': 'the gate behind the ship carries the final-gate double flash; it is the most noticeable lane light when the ship faces backwards. Not required for C.'},
      'enemy': {'installed': 'GP007 without lights (Exhaust emissive gain 0); ContactMarker red corner frame 65 x 65 widget px, 0.66 x width / 1920 per px, always on in the drill'},
      'occlusion': {b: O[b] for b in O},
      'intervalsBranchD': {k: v for k, v in iv.items() if v},
      'zoneAndEnemyTogether': 'never (every 0.1 s of all six branches, seat and chase)'}
HK['table'] = [('接应灯（不变）', 'staging-p0 rendezvous-beacons.json：左 / 右 / 顶三灯，白光，同步长亮短灭 1.2 s（灭 0.3 s），远景卡最小 6 px，进入后常亮'),
               ('新增：中距光晕', 'range/patrol 三灯在 400 m 外（LOD0 / LOD1 时）也叠现有光晕卡，挂灯头（中心上 276 cm），clamp(400 / 每像素厘米, 6, 14) px，亮度与节奏同灯头'),
               ('槽位（MAIN334 已定）', '顶灯用独立第 7 槽；船后两道航道门（槽位 0–3）保留'),
               ('航道灯（现装，不变）', '槽位 0–3：船后第二对（0/1）双闪、最近一对（2/3）单闪，琥珀左 / 青绿右，±52 m、低 12 m'),
               ('敌艇（现装，不变）', 'GP007 无灯；红色角框 65 × 65 控件像素（720p 约 29 px，1080p 约 43 px），演练中常显'),
               ('遮挡 · 驾驶座', '配平时三灯始终在窗内，进入前 %.1f s 移出；不落在驾驶卡下；打转扫过窗沿时立柱会瞬时拆开三角' % (O['A']['end'] - O['A']['seat']['allThreeVisibleUntil'])),
               ('遮挡 · 追尾', '配平时始终在画面内、不被船体挡住，进入前 %.2f s 顶灯出画；打转时只有 1/5–1/3 的时间可见' % (O['A']['end'] - O['A']['chase']['allThreeVisibleUntil'])),
               ('同框条件（分支 D）', '航道灯 + 敌艇 %s；接应 + 航道灯 %s，最近相距 %.0f px（1080p）；接应 + 敌艇从不' % (fmt(iv['seat lane+enemy']), fmt(iv['seat zone+lane']), O['D']['seat']['closestLaneToZonePx1080'][0])),
               ('观察（不要求改）', '船后的航道门用了末门双闪（槽位 0/1），背向时最显眼；不影响 C 的识别')]
json.dump(HK, open(os.path.join(W, 'data', 'conflict-hooks.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=float)
for k, v in PROM['rows']: print(k, v)
