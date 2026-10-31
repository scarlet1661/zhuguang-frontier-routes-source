# ART-WORLD-02 P1 prep (Claude): P1 reuse relations, production dependencies and the interfaces still owed by engineering, built only from
# frozen data - the delivered P0 (staging-p0: pieces / station-layouts / parts-reuse / clearance / greybox OBJ), the WORLD-01 prep-p1 FBX
# index (haven 006A / 006B files with SHA, triangles, slots, sockets), the MAIN260 contract and StellarEnvironment168 rev 2. No modelling.
#   structure   exact triangle-to-triangle distances between the P0 pieces (vertex-to-triangle, edge-to-edge, edge-through-triangle):
#               contact <= 0.10 m, near contact <= 0.75 m, structural gap <= 3 m; distance of each piece to the shared-hangar reserve box
#               (<= 1.1 m = mounts on the installed hangar). Components over contacts / near contacts; a component with no hangar mount is
#               floating in the concept and needs a structural member in P1.
#   order       build order = shortest path from the hangar-mounted pieces over every edge <= 3 m (contact 1, gap 5: parents prefer
#               real contacts; gaps stay flagged)
#   reuse       shared kit across the stations, haven references (frozen FBX + SHA), station families, unique pieces, optional crown
#   interfaces  I-01..I-10: what engineering was asked to hand over, which pieces each one touches, what MAIN262 answered and what is
#               still open after it (integration gates owned by Codex; none of them blocks P1 authoring)
#   main262     the MAIN262 P1 contract (ART-WORLD-02-near-stations-main262.json, 2026-10-31) checked against the P0 geometry and the
#               native evidence it cites: the 14 mounts on their header / roof parts, crown support struts inside the two exception prisms,
#               LOD budgets vs P0 triangles, spatial child chunks (<= 160 m), r4 collision baseline vs the 128 budget, lower-bound margins
#               to the reserves and the continuous clearance envelope, nearest installed part to every piece, native camera frames
# Writes work-p1/data/p1-plan.json, p1-plan.md, work-p1/boards/W02P1-structure.png and W02P1-mounts.png.
# Usage: python w02p1_plan.py <source-p1 dir> <游戏 root> <work-p1 dir>
import sys, os, json, csv, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
SRC, ROOT, WORK = sys.argv[1:4]
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import w02_spec as S
KITR = S.GA + 'ART-WORLD-02-near-stations-v1'; P0R = KITR + '/staging-p0'; P0 = os.path.join(ROOT, P0R)
P0_SUMS = '689bfb9ffedb2370727dbee4e3eb3fc017b5ecf69d8a9226a78870f2349f5a60'
W1PREP = S.GA + 'ART-WORLD-01-system-foundation-v1/prep-p1'; W1PREP_SUMS = '00e3e9550ba5ed32a23c5308580e8ded6ff7cc39c0e0de6e448f191b9389aa38'
for p, h in ((os.path.join(P0, 'SHA256SUMS.txt'), P0_SUMS), (os.path.join(ROOT, W1PREP, 'SHA256SUMS.txt'), W1PREP_SUMS), (os.path.join(ROOT, S.MAIN260[0]), S.MAIN260[1])):
    if S.sha(p) != h:
        raise SystemExit('frozen input changed: %s' % p)
J = lambda *p: json.load(open(os.path.join(*p), encoding='utf-8'))
PIE, LAY, CLR = J(P0, 'data', 'pieces.json'), J(P0, 'data', 'station-layouts.json'), J(P0, 'data', 'clearance.json')
CON = J(ROOT, S.SE168, 'contract.json'); K260 = J(ROOT, S.MAIN260[0])
IDX = {os.path.basename(r['file']): r for r in csv.DictReader(open(os.path.join(ROOT, W1PREP, 'data', 'p1-file-index.csv'), encoding='utf-8-sig'))}
os.makedirs(os.path.join(WORK, 'data'), exist_ok=True); os.makedirs(os.path.join(WORK, 'boards'), exist_ok=True)
CONTACT, NEAR, GAP, MOUNT = 0.10, 0.75, 3.0, 1.1
# MAIN262 (P1 contract, review and the native run it names as frozenReference), read as data
LAB = 'Starship-Unreal-Lab/'
MAIN262 = (LAB + 'Docs/ArtContracts/ART-WORLD-02-near-stations-main262.json', '1e9539d9edc9dc3a8783487540b2f100e5701a3ee728749ffb803517964a03ff')
REVIEW262 = (LAB + 'Docs/ArtContracts/ART-WORLD-02-P0-main262-review.json', 'e65c5805c8a8a2fb83dee2476abaf5368e9d33813bb5cb65781f65cd3c3cc196')
NATIVE262 = (LAB + 'Automation/Evidence/World262-20261031/runtime-20261031-140854-716984e2/world262-native.json', '07182eb11371a66e125922615d85175201828357df0f0bb146956e7989f1ce7a')
for p, h in (MAIN262, REVIEW262, NATIVE262):
    if S.sha(os.path.join(ROOT, p)) != h:
        raise SystemExit('MAIN262 input changed: %s' % p)
K262, REV262, NAT = J(ROOT, MAIN262[0]), J(ROOT, REVIEW262[0]), J(ROOT, NATIVE262[0])
if LAB + K262['routes']['frozenReference'] != NATIVE262[0] or REV262['contract']['sha256'] != MAIN262[1] or K262['p0Sha256Sums'] != P0_SUMS:
    raise SystemExit('MAIN262 cross-references disagree')
R4MAP = {st: S.R4 + '/data/%s_collision-map.json' % st for st in S.STATIONS}
CHUNK_M, NEAR_PART = 160.0, 30.0                                     # loadingAndLod.largePieces aim; installed parts searched within 30 m
NAMED_CHUNK = {'Hub', 'Mast', 'MastPods', 'MastBeacons'}            # "Mast/Hub and scattered pods/beacons may have spatial child chunks"
ENV = K262['routes']['continuousCandidateClearance']; PRISMS = K262['crown']['limitedReserveException']['prismsSiteM']


def ue_site(u):
    """UE cm -> station165 m (inverse of MAIN262 coordinates.siteToUnrealCm)"""
    return np.array([u[1], u[0], u[2]], float) / 100.0


def box_lb(T, lo, hi):
    """lower bound of the distance from a triangle set to an axis-aligned box (per-triangle bounding boxes; 0 = may touch)"""
    a, b = T.min(1), T.max(1)
    return float(np.linalg.norm(np.maximum(np.maximum(np.asarray(lo) - b, a - np.asarray(hi)), 0), axis=1).min())


r3 = lambda v: [round(float(x), 3) for x in v]


# ---------------------------------------------------------------- exact triangle / triangle distance (Ericson, vectorised)
def pt_tri(P, A, B, C):
    ab, ac, ap = B - A, C - A, P - A; d1, d2 = (ab * ap).sum(1), (ac * ap).sum(1)
    bp = P - B; d3, d4 = (ab * bp).sum(1), (ac * bp).sum(1); cp = P - C; d5, d6 = (ab * cp).sum(1), (ac * cp).sum(1)
    va = d3 * d6 - d5 * d4; vb = d5 * d2 - d1 * d6; vc = d1 * d4 - d3 * d2
    den = np.where(np.abs(va + vb + vc) < 1e-30, 1e-30, va + vb + vc); v = vb / den; w = vc / den; Q = A + ab * v[:, None] + ac * w[:, None]
    e = np.finfo(float).eps
    with np.errstate(divide='ignore', invalid='ignore'):
        Q = np.where(((vc <= 0) & (d1 >= 0) & (d3 <= 0))[:, None], A + ab * np.clip(d1 / np.where(d1 - d3 == 0, e, d1 - d3), 0, 1)[:, None], Q)
        Q = np.where(((vb <= 0) & (d2 >= 0) & (d6 <= 0))[:, None], A + ac * np.clip(d2 / np.where(d2 - d6 == 0, e, d2 - d6), 0, 1)[:, None], Q)
        Q = np.where(((va <= 0) & ((d4 - d3) >= 0) & ((d5 - d6) >= 0))[:, None],
                     B + (C - B) * np.clip((d4 - d3) / np.where((d4 - d3) + (d5 - d6) == 0, e, (d4 - d3) + (d5 - d6)), 0, 1)[:, None], Q)
    Q = np.where(((d1 <= 0) & (d2 <= 0))[:, None], A, Q); Q = np.where(((d3 >= 0) & (d4 <= d3))[:, None], B, Q); Q = np.where(((d6 >= 0) & (d5 <= d6))[:, None], C, Q)
    return np.linalg.norm(P - Q, axis=1)


def seg_seg(P1, Q1, P2, Q2):
    d1, d2, r = Q1 - P1, Q2 - P2, P1 - P2; a, e, f = (d1 * d1).sum(1), (d2 * d2).sum(1), (d2 * r).sum(1); c, b = (d1 * r).sum(1), (d1 * d2).sum(1)
    den = a * e - b * b
    with np.errstate(divide='ignore', invalid='ignore'):
        s = np.where(den > 1e-18, np.clip((b * f - c * e) / den, 0, 1), 0.0); t = (b * s + f) / np.where(e > 1e-18, e, 1.0)
        s = np.where(t < 0, np.clip(-c / np.where(a > 1e-18, a, 1.0), 0, 1), np.where(t > 1, np.clip((b - c) / np.where(a > 1e-18, a, 1.0), 0, 1), s)); t = np.clip(t, 0, 1)
    return np.linalg.norm((P1 + d1 * s[:, None]) - (P2 + d2 * t[:, None]), axis=1)


def seg_hits_tri(P, Q, A, B, C):
    d = Q - P; e1, e2 = B - A, C - A; h = np.cross(d, e2); a = (e1 * h).sum(1); ok = np.abs(a) > 1e-12; f = 1 / np.where(ok, a, 1.0); s = P - A
    u = f * (s * h).sum(1); q = np.cross(s, e1); v = f * (d * q).sum(1); t = f * (e2 * q).sum(1)
    return ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t >= 0) & (t <= 1)


def tri_tri(TA, TB):
    """exact distances for paired triangles (n,3,3) x (n,3,3)"""
    out = np.full(len(TA), np.inf)
    for i in range(3):
        out = np.minimum(out, pt_tri(TA[:, i], TB[:, 0], TB[:, 1], TB[:, 2])); out = np.minimum(out, pt_tri(TB[:, i], TA[:, 0], TA[:, 1], TA[:, 2]))
        for j in range(3):
            out = np.minimum(out, seg_seg(TA[:, i], TA[:, (i + 1) % 3], TB[:, j], TB[:, (j + 1) % 3]))
        hit = seg_hits_tri(TA[:, i], TA[:, (i + 1) % 3], TB[:, 0], TB[:, 1], TB[:, 2]) | seg_hits_tri(TB[:, i], TB[:, (i + 1) % 3], TA[:, 0], TA[:, 1], TA[:, 2])
        out = np.where(hit, 0.0, out)
    return out


def piece_dist(TA, TB, reach=GAP):
    """min distance between two triangle sets, only pairs whose bounding boxes are within reach"""
    la, ha, lb, hb = TA.min(1), TA.max(1), TB.min(1), TB.max(1); best = np.inf
    for k in range(0, len(TA), 400):
        g = np.maximum(np.maximum(la[k:k + 400, None] - hb[None], lb[None] - ha[k:k + 400, None]), 0); ia, ib = np.nonzero(np.linalg.norm(g, axis=2) <= min(reach, best))
        if len(ia):
            best = min(best, float(tri_tri(TA[k + ia], TB[ib]).min()))
    return best


# ---------------------------------------------------------------- reuse classes and frozen haven references
HAVEN_REF = {'K-Container': ['SM_AGP006_Haven_CraneDeck_LOD0.fbx', 'SM_AGP006_Haven_CraneDeck_LOD1.fbx'], 'K-Tank': ['SM_AGP006_Haven_TankFarm_LOD0.fbx', 'SM_AGP006_Haven_TankFarm_LOD1.fbx'],
             'K-Truss': ['SM_AGP006_Haven_RepairCradle_LOD0.fbx', 'SM_AGP006_Haven_RepairCradle_LOD1.fbx'], 'K-BerthSign': ['SM_AGP006_Haven_Berth07Marker_LOD0.fbx'],
             'K-Beacon': ['SM_AGP006_Haven_RingMast_LOD0.fbx'], 'K-WindowStrip': ['SM_AGP006_Haven_RingArc_Near_LOD0.fbx']}   # pieces carrying MI_AGP006_Beacon / WindowWarm
SHARED = {'K-HangarLink', 'K-BerthSign'}; FAMILY = {'K-GreenhouseDrum', 'K-Dish'}


def reuse_class(p):
    if p['proposal']:
        return 'optional'
    if p['kit'] in SHARED:
        return 'shared-kit'
    if p['kit'] in HAVEN_REF:
        return 'haven-reference'
    if p['kit'] in FAMILY:
        return 'station-family'
    return 'station-unique'


CLASS_CN = {'shared-kit': '两站共用件', 'haven-reference': '参照启明已交件', 'station-family': '站内同族', 'station-unique': '站内独有', 'optional': '可选提案'}
CN_ST = {'meadow': '麦穗', 'relay': '远望'}
# ---------------------------------------------------------------- interfaces asked of engineering (MAIN260 prep) and what MAIN262 answered
# touches = pieces the interface concerns; residual = still open after MAIN262 (Codex integration gates / decisions; P1 authoring may start)
IFACES = [
    ('I-01', '分件边界与命名批准', 'P0 审阅结论：12 / 13 件的拆分、命名 SM_W02_*、建议轴心', 'all', 'MAIN260 approvalGate', 'provided', 'pieces; loadingAndLod.largePieces',
     '接受麦穗 12 件、远望 13 件逻辑划分与 SM_W02_* 命名，pieces[] 给建议轴心与包围盒；Mast / Hub 和散布的舱、信标可分 ≤ 160 m 空间子块，不合成整站网格'),
    ('I-02', '进近冠取舍', '保留 / 不保留可选冠；保留时的形式与高度', ['ApproachCrown'], 'P0 README §3', 'provided', 'crown',
     '两站冠保留为可单独加载、可关闭的可选件；冠体保持 y 38–41.5 m、底 ≥ 29.5 m 与已审阅轮廓；另加四脚支撑落到实测 23.10 m 屋顶，不做加大的整体冠'),
    ('I-03', '现装机库口部与顶部几何、挂点', '站牌板挂点、冠脚安装面、连接廊机库端接口面；服务桁架机库端', ['BerthSigns', 'ApproachCrown', 'HangarLink', 'ServiceTrusses'],
     'StellarEnvironment168 只给保护包络', 'partly', 'mounts; signsAndBeacons; crown.limitedReserveException',
     '每站 7 个挂点（站牌 1、信标 2、冠脚 4，两站共 14），支撑件为门楣与屋顶；门楣图形 / 信标皮可进出港保护体（≤ 5 cm、无碰撞），冠支撑只在两个窄棱柱内例外；连接廊机库端未给挂点'),
    ('I-04', '第三人称相机与停靠段', '弹簧臂碰撞 / 遮挡规则；近泊位默认镜头落在机库包络内时的处理', ['BerthSigns', 'ApproachCrown', 'HangarLink'], 'P0 approach-shots G2', 'provided', 'camera',
     '自定义吊臂：22 cm 球、ECC_Camera、船心 +1 m 起扫；站点阻挡参与、船体忽略；不透明件的碰撞提案需带 Camera 阻挡，薄文字 / 灯面不阻挡；作者图用原生相机帧，提议追尾单独标注'),
    ('I-05', '实际航路与整船扫掠', '到达方向、转入机库、整船转动扫掠结果；走廊旁件的最小余量', 'all', 'MAIN255 / 256; StellarEnvironment168 rotationSweepRule', 'provided', 'routes',
     'rules2 现装航路不变；50 Hz 原生到港为冻结参照；连续全偏航水平包络 x ±15.03、z −2.15–4.61 m 与两站 P0 候选零相交；P1 不得改航路或拿镜头弧线当碰撞契约'),
    ('I-06', '碰撞代理格式与验收', '每件 solid / decoration 映射、盒 / 凸包 / 三角面规则', 'all', 'StellarEnvironment168 collision', 'provided', 'collision',
     '视觉 FBX 无碰撞；另交闭合盒 / 凸包提案（站点变换 + 稳定 ID）；每站初始 128 个、每凸包 ≤ 64 顶点；未改的 r4 提案按 SHA 复用（麦穗 84 / 远望 77）；保留孔洞与通道，装饰件写明无碰撞理由'),
    ('I-07', 'LOD、加载距离与三角预算', 'LOD 切换、流送范围、每站与每件预算', 'all', 'StellarEnvironment168 lod.frozenDistances = false', 'provided', 'loadingAndLod',
     '每站三档上限 麦穗 40k / 24k / 10k、远望 60k / 32k / 18k（含冠与支撑，是上限不是目标）；屏幕尺寸候选 0.35 / 0.1；预取 18 km、进近 6 km、离开 8 km；切换由引擎负责'),
    ('I-08', '材质与自发光', 'MI_AGP006_* 参数组复用、温室玻璃、窗带与信标亮度', 'all', 'P0 materials proposal', 'provided', 'materials',
     '复用 006A / 006B MI_AGP006_* 与现有温室材质族；每个不透明件通常 ≤ 4 个语义槽，玻璃 / 窗 / 信标可为独立视觉子件；贴图只补缺口、≤ 2048；自发光最终值归工程'),
    ('I-09', 'FBX 导出与 sourceFrame 约定', '沿用 005 / 006A：四分之一转导出、单位、轴心矩阵、复核 OBJ', 'all', 'production-handoff coordinates', 'provided', 'coordinates',
     'UnitScaleFactor = 1 cm、导入比例 1；沿用已验证的导出轴约定并附轴向见证与变换清单；每件本地网格 + 一个 sourceToSite 矩阵；各档 LOD 轴心与槽序相同；站点换算只做一次'),
    ('I-10', '信标与灯光的运行时归属', '中轴信标、桅杆信标串、冠端信标是自发光网格还是运行时灯', ['Hub', 'MastBeacons', 'ApproachCrown', 'BerthSigns'], 'P0 pieces', 'provided', 'signsAndBeacons',
     '自发光网格（沿用现有信标材质族），不加点光源；左前琥珀、右前青色，与 FLIGHT01 一致；发光标量归引擎'),
]
RESIDUAL = {   # still open after MAIN262: owner Codex unless marked; gate = integration (after P1 import) or decision (an answer the author needs)
    'I-01': [], 'I-09': [],
    'I-02': [('冠是否随版本安装、近距可读性与玻璃 / 信标亮度（GPU）', 'integration')],
    'I-04': [('航行默认追尾相机由 Codex 实现，本轮未装', 'integration'), ('P1 导入后测试起始在实体内、快速转动、最大缩放、缩臂视图', 'integration')],
    'I-05': [('P1 实际几何的转动 / 平移整船扫掠、门梯升降、停靠与装卸', 'integration'), ('rules3 仍是候选', 'integration')],
    'I-06': [('候选原生扫掠：进出港 + 转动、手动交互、门 / 梯 / 升降 / 装卸，保留现有站点接触', 'integration')],
    'I-07': [('GPU 下的 LOD 阈值、过渡与性能；加载距离为初始隔离候选值', 'integration')],
    'I-08': [('自发光 / 照明最终数值、玻璃的 GPU 验证', 'integration')],
    'I-10': [('发光标量由引擎决定', 'integration')]}
plan = {'schema': 'w02p1-plan/2', 'status': 'P1 preparation only - no modelling, no new geometry. MAIN262 (2026-10-31) released P1 authoring; the user\'s chat instruction '
        'still holds P1 modelling until they confirm, so nothing here is packaged or frozen',
        'inputs': {'p0': {'path': P0R, 'sha256SumsSha256': P0_SUMS}, 'world01PrepIndex': {'path': W1PREP + '/data/p1-file-index.csv', 'packageSha256Sums': W1PREP_SUMS},
                   'main260': {'path': S.MAIN260[0], 'sha256': S.MAIN260[1]}, 'stellarEnvironment168': {'path': S.SE168 + '/contract.json', 'sha256': S.sha(os.path.join(ROOT, S.SE168, 'contract.json'))},
                   'main262': {'path': MAIN262[0], 'sha256': MAIN262[1]}, 'main262Review': {'path': REVIEW262[0], 'sha256': REVIEW262[1]},
                   'main262Native': {'path': NATIVE262[0], 'sha256': NATIVE262[1]},
                   'r4CollisionMaps': {st: {'path': R4MAP[st], 'sha256': S.sha(os.path.join(ROOT, R4MAP[st]))} for st in S.STATIONS}},
        'thresholds_m': {'contact': CONTACT, 'nearContact': NEAR, 'structuralGap': GAP, 'hangarMount': MOUNT, 'chunkLongAxis': CHUNK_M, 'installedPartSearch': NEAR_PART},
        'p1DeliverablesPerPiece': CON['delivery']['require'], 'p1Delivery': K262['delivery'], 'collisionRules': K262['collision'], 'loadingAndLod': K262['loadingAndLod'],
        'materials': K262['materials'], 'coordinates': K262['coordinates'], 'notAllowed': K260['notAllowed'], 'scope262': K262['scope'],
        'stations': {}, 'interfaces': [], 'unchanged': 'P0 staging-p0 stays frozen; location frames, shared hangar, ship, stairs, cargo, collision, saves, FLIGHT-01 ranges unchanged',
        'unrealVerified': False, 'gpuVerified': False, 'installed': False}
for st in S.STATIONS:
    G = S.read_obj_groups(os.path.join(P0, 'obj', 'W02_%s_greybox.obj' % st)); pcs = PIE['stations'][st]
    T = {p['id']: np.vstack([G['%s__%s' % (p['id'], s)] for s in (p['conceptParts'] or list(p['roles']))]) for p in pcs}
    pv = next(k for k in CON['places'] if k['id'] == st)['protectedOriginalAssemblyBlenderM']; lo, hi = np.array(pv['min']), np.array(pv['max'])
    mount = {k: float(np.linalg.norm(np.maximum(np.maximum(lo - v.reshape(-1, 3), v.reshape(-1, 3) - hi), 0), axis=1).min()) for k, v in T.items()}
    ids = list(T); edges = []
    for i, a in enumerate(ids):
        for b in ids[i + 1:]:
            d = piece_dist(T[a], T[b])
            if d <= GAP:
                edges.append({'a': a, 'b': b, 'distance_m': round(d, 3), 'kind': 'contact' if d <= CONTACT else 'nearContact' if d <= NEAR else 'structuralGap'})
    parent = {k: k for k in ids}

    def root(k):
        while parent[k] != k:
            k = parent[k]
        return k
    for e in edges:
        if e['kind'] != 'structuralGap':
            parent[root(e['a'])] = root(e['b'])
    comps = {}
    for k in ids:
        comps.setdefault(root(k), []).append(k)
    comps = sorted(comps.values(), key=len, reverse=True); mounted = {k for k in ids if mount[k] <= MOUNT}
    floating = [c for c in comps if not set(c) & mounted]
    # breadth-first build order from the hangar-mounted pieces over every edge <= 3 m
    adj = {k: [] for k in ids}
    for e in edges:
        adj[e['a']].append((e['b'], e)); adj[e['b']].append((e['a'], e))
    # shortest path from the hangar (contact / near contact cost 1, structural gap cost 5) - parents prefer real contacts
    import heapq
    cost = {k: 0.0 for k in mounted}; level = {k: 0 for k in mounted}; via = {k: {'from': 'shared hangar', 'kind': 'hangarMount', 'distance_m': round(mount[k], 3)} for k in mounted}
    heap = [(0.0, k) for k in sorted(mounted)]; heapq.heapify(heap); done = set()
    while heap:
        c, k = heapq.heappop(heap)
        if k in done:
            continue
        done.add(k)
        for n, e in sorted(adj[k], key=lambda x: (x[1]['distance_m'], x[0])):
            nc = c + (5.0 if e['kind'] == 'structuralGap' else 1.0)
            if n not in done and nc < cost.get(n, 1e9):
                cost[n] = nc; level[n] = level[k] + 1; via[n] = {'from': k, 'kind': e['kind'], 'distance_m': e['distance_m']}; heapq.heappush(heap, (nc, n))
    unreach = [k for k in ids if k not in level]
    nearest = {}
    for k in unreach:                                                 # how far the detached pieces are from the reachable structure
        cand = [(piece_dist(T[k], T[n], reach=200.0), n) for n in ids if n in level]
        dmin, n = min(cand); nearest[k] = {'nearestReachablePiece': n, 'distance_m': round(dmin, 3)}
    # ------------------------------------------------ MAIN262 against the P0 geometry and the native run it cites
    NS = next(x for x in NAT['stations'] if x['id'] == st); CB = {}
    for c in NS['componentsAtBerth']:
        a, b = ue_site(c['boundsUEcm']['min']), ue_site(c['boundsUEcm']['max']); CB[c['id']] = (np.minimum(a, b), np.maximum(a, b), c)
    vols = {v['kind']: v for v in next(k for k in CON['places'] if k['id'] == st)['newSolidExclusionVolumesBlenderM']}
    m262 = {'mounts': [], 'contractPiecesMatchP0': []}
    for q in K262['pieces'][st]:                                      # contract pieces = P0 pieces (bounds, pivot)
        p = next((x for x in pcs if x['id'] == q['id']), None)
        if p is None or q['piece'] != p['piece'] or q['proposedPivotSiteM'] != p['proposedPivotSiteM'] or \
                max(abs(u - v) for k in ('min', 'max') for u, v in zip(q['boundsSiteM'][k], p['boundsSiteM'][k])) > 1e-3:
            m262['contractPiecesMatchP0'].append(q['id'])
    m262['contractPiecesMatchP0'] = not m262['contractPiecesMatchP0'] and len(K262['pieces'][st]) == len(pcs)
    for m in K262['mounts'][st]:
        p = np.array(m['positionSiteM']); slo, shi, _ = CB[m['support']]
        rec = {k: m[k] for k in ('id', 'positionSiteM', 'normalSite', 'upSite', 'maxFaceM', 'support')}; rec['supportBoundsSiteM'] = {'min': r3(slo), 'max': r3(shi)}
        if m['normalSite'] == [0, 1, 0]:                              # sign face / beacon skin on the mouth header
            w, h = m['maxFaceM']
            rec['faceInsideHeaderXZ'] = bool(p[0] - w / 2 >= slo[0] - 1e-6 and p[0] + w / 2 <= shi[0] + 1e-6 and p[2] - h / 2 >= slo[2] - 1e-6 and p[2] + h / 2 <= shi[2] + 1e-6)
            rec['inFrontOfHeaderM'] = round(float(p[1] - shi[1]), 4); rec['maxAddedDepthM'] = 0.05
            rec['insideOutboundCorridor'] = bool(p[1] >= vols['automatic-outbound-corridor']['min'][1]); rec['collision'] = 'NoCollision (signsAndBeacons.mouthSurfaceException)'
        else:                                                         # crown foot on the measured roof: strut to the low end of the P0 crown on that side
            pr = next(q for q in PRISMS if q['min'][0] <= p[0] <= q['max'][0]); V = T['ApproachCrown'].reshape(-1, 3); V = V[np.sign(V[:, 0]) == np.sign(p[0])]
            zl = float(V[:, 2].min()); low = V[V[:, 2] <= zl + 0.05]; tx = float(low[np.argmin(np.abs(low[:, 0] - p[0])), 0])
            tgt = np.array([tx, float(np.clip(p[1], low[:, 1].min(), low[:, 1].max())), zl]); dx, rise = abs(tgt[0] - p[0]), zl - p[2]
            inside = lambda v: all(pr['min'][i] - 1e-6 <= v[i] <= pr['max'][i] + 1e-6 for i in range(3))
            rec.update({'roofTopM': round(float(shi[2]), 4), 'onRoofDeltaM': round(float(p[2] - shi[2]), 6), 'insideRoofXY': bool(slo[0] <= p[0] <= shi[0] and slo[1] <= p[1] <= shi[1]),
                        'exceptionPrism': pr, 'crownLowEnd': {'zM': round(zl, 3), 'xRangeM': r3([low[:, 0].min(), low[:, 0].max()]), 'yRangeM': r3([low[:, 1].min(), low[:, 1].max()])},
                        'strut': {'fromSiteM': r3(p), 'toSiteM': r3(tgt), 'splayM': round(dx, 3), 'riseM': round(rise, 3), 'lengthM': round(float(math.hypot(dx, rise)), 3),
                                  'tiltFromVerticalDeg': round(math.degrees(math.atan2(dx, rise)), 2), 'bothEndsInsidePrism': bool(inside(p) and inside(tgt)),
                                  'endClearanceToPrismSidesM': round(float(min(p[0] - pr['min'][0] if p[0] > 0 else pr['max'][0] - p[0], p[1] - pr['min'][1], pr['max'][1] - p[1],
                                                                                   pr['max'][0] - tgt[0] if tgt[0] > 0 else tgt[0] - pr['min'][0], tgt[1] - pr['min'][1], pr['max'][1] - tgt[1])), 3)}})
        m262['mounts'].append(rec)
    crown = T['ApproachCrown'].reshape(-1, 3)
    m262['crownBody'] = {'p0BottomM': round(float(crown[:, 2].min()), 3), 'yRangeM': r3([crown[:, 1].min(), crown[:, 1].max()]), 'contractBottomAtLeastM': 29.5,
                         'aboveRoofM': round(float(crown[:, 2].min()) - 23.1, 3), 'optional': True}
    bs = next(p for p in pcs if p['id'] == 'BerthSigns')
    m262['signs'] = {'p0Parts': bs['conceptParts'], 'p0Triangles': bs['triangles'], 'p0Role': 'reference only - P0 tall posts / bars / boards are not rebuilt (signsAndBeacons.decision)',
                     'p1': 'one header-bound sign face (<= %s m, <= 5 cm deep) + two beacon skins (left amber, right teal) at the mounts; NoCollision' % 'x'.join(str(v) for v in K262['mounts'][st][0]['maxFaceM']),
                     'backMouth': 'no mount in MAIN262 - the -Y mouth gets no P1 sign'}
    tri0 = sum(p['triangles'] for p in pcs); BG_ = K262['loadingAndLod']['lodBudgetsTriangles'][st]
    m262['budget'] = {'lodBudgetsTriangles': BG_, 'p0Triangles': tri0, 'p0TrianglesWithoutSigns': tri0 - bs['triangles'], 'p0ShareOfEachLod': [round(tri0 / v, 3) for v in BG_],
                      'scope': K262['loadingAndLod']['budgetScope']}
    m262['chunks'] = []
    for q in K262['pieces'][st]:
        ext = np.array(q['boundsSiteM']['max']) - np.array(q['boundsSiteM']['min']); ax = int(np.argmax(ext))
        if ext[ax] > CHUNK_M:
            m262['chunks'].append({'id': q['id'], 'piece': q['piece'], 'longAxis': 'xyz'[ax], 'lengthM': round(float(ext[ax]), 3), 'childChunks': int(math.ceil(ext[ax] / CHUNK_M)),
                                   'namedInContract': q['id'] in NAMED_CHUNK})
    cm = J(ROOT, R4MAP[st]); cpart = {q['id']: q for q in cm['parts']}; prox = {q['id']: q for q in J(ROOT, os.path.join(os.path.dirname(R4MAP[st]), cm['proxies']))}
    coll = {}
    for p in pcs:
        cids = [i for cp in (p['conceptParts'] or []) if cp in cpart for i in cpart[cp]['collisionIds']]
        coll[p['id']] = {'r4Proxies': len(cids), 'r4Shapes': {s: sum(prox[i]['shape'] == s for i in cids) for s in ('box', 'convex')},
                         'r4DecorationParts': [cp for cp in (p['conceptParts'] or []) if cp in cpart and cpart[cp]['collisionRole'] == 'decoration']}
    m262['collision'] = {'r4Map': {'path': R4MAP[st], 'sha256': S.sha(os.path.join(ROOT, R4MAP[st]))}, 'r4ProxiesPath': os.path.dirname(R4MAP[st]) + '/' + cm['proxies'],
                         'r4ProxiesSha256': S.sha(os.path.join(ROOT, os.path.dirname(R4MAP[st]), cm['proxies'])), 'r4Total': cm['summary']['proxies'],
                         'budget': K262['collision']['initialBudgetPerStation'], 'convexVertexBudget': K262['collision']['convexVertexBudget'],
                         'dropWithP0Signs': coll['BerthSigns']['r4Proxies'], 'perPiece': coll}
    m262['clearanceLowerBoundsM'] = {p['id']: dict({'continuousCandidateClearance': round(box_lb(T[p['id']], ENV['min'], ENV['max']), 3)},
                                                   **{k: round(box_lb(T[p['id']], v['min'], v['max']), 3) for k, v in vols.items()}) for p in pcs}
    cl = np.array([v[0] for v in CB.values()]); ch = np.array([v[1] for v in CB.values()]); cid = list(CB); vis = np.array([v[2]['visible'] for v in CB.values()])

    def nearest_installed(Tp):
        a, b = Tp.min(1), Tp.max(1); g = np.linalg.norm(np.maximum(np.maximum(cl - b.max(0), a.min(0) - ch), 0), axis=1); best = (np.inf, None)
        for j in np.nonzero((g <= NEAR_PART) & vis)[0]:
            best = min(best, (float(np.linalg.norm(np.maximum(np.maximum(cl[j] - b, a - ch[j]), 0), axis=1).min()), cid[j]))
        c = CB[best[1]][2] if best[1] else None
        return {'part': best[1], 'lowerBoundM': None if c is None else round(best[0], 3), 'partBoundsSiteM': None if c is None else {'min': r3(CB[best[1]][0]), 'max': r3(CB[best[1]][1])},
                'collisionCameraPawn': None if c is None else [c['collision'], c['camera'], c['pawn']]}
    m262['installedNearest'] = {p['id']: nearest_installed(T[p['id']]) for p in pcs}
    if 'ServiceTrusses__service_truss_to_hangar' in G:
        m262['installedNearest']['ServiceTrusses:service_truss_to_hangar'] = nearest_installed(G['ServiceTrusses__service_truss_to_hangar'])
    fr = NS['arrivalFrames']; i95 = next(i for i, f in enumerate(fr) if f['positionUEcm'][0] <= 9500.0); ib = min(range(len(fr)), key=lambda i: fr[i]['boomCm'])
    m262['cameraFrames'] = [{'label': 'current-default (native 50 Hz, MAIN262 routes.frozenReference)', 'frame': nm, 'index': i, 'timeS': fr[i]['time'],
                             'shipSiteM': r3(ue_site(fr[i]['positionUEcm'])), 'yawRadians': round(fr[i]['yawRadians'], 5), 'cameraSiteM': r3(ue_site(fr[i]['cameraSiteUEcm'])),
                             'boomPivotSiteM': r3(ue_site(fr[i]['positionUEcm']) + [0, 0, 1.0]), 'boomM': round(fr[i]['boomCm'] / 100.0, 3), 'docking': fr[i]['docking'],
                             'fovHDeg': S.EXT_FOV, 'fovSource': 'P0 w02_spec EXT_FOV (default orbit, MAIN257 camera section); the native run records no FOV'}
                            for nm, i in (('cross95m', i95), ('minimumBoom', ib), ('docked', len(fr) - 1))]
    m262['cameraClampFrames'], m262['minimumBoomM'] = NS['cameraClampFrames'], round(NS['minimumBoomCm'] / 100.0, 3)
    # author-owned connectors (P1) vs what needs engineering. The shortest connector joins a point of A within dd of B (so inside the box of the
    # A triangles near B, clipped to B's box grown by dd) to a point of B likewise; it stays inside the box around both clipped boxes (gap
    # region, dd = gap + 0.5 m). No overlap of the gap region with any reserve / the clearance envelope = clear by construction
    SPINE = {'meadow': 'Hub', 'relay': 'Mast'}[st]

    def gap_region(TA, TB, dd):
        los, his = [], []
        for X, Y in ((TA, TB), (TB, TA)):
            a, b, c_, e_ = X.min(1), X.max(1), Y.min(1), Y.max(1); sel = []
            for k in range(0, len(X), 400):
                g = np.linalg.norm(np.maximum(np.maximum(a[k:k + 400, None] - e_[None], c_[None] - b[k:k + 400, None]), 0), axis=2).min(1); sel.append(X[k:k + 400][g <= dd])
            V = np.vstack([s.reshape(-1, 3) for s in sel if len(s)])
            los.append(np.maximum(V.min(0), c_.min(0) - dd)); his.append(np.minimum(V.max(0), e_.max(0) + dd))
        return np.minimum(*los), np.maximum(*his)

    def reserve_hits(a, b, gap):
        ulo, uhi = gap_region(T[a], T[b], gap + 0.5)
        return {'gapRegionSiteM': {'min': r3(ulo), 'max': r3(uhi)},
                'gapRegionHitsReserves': [k for k, v in list(vols.items()) + [('continuousCandidateClearance', ENV)] if np.all(ulo < np.array(v['max'])) and np.all(uhi > np.array(v['min']))]}
    fixes = [dict({'between': [e['a'], e['b']], 'gapM': e['distance_m'], 'kind': 'structuralGap', 'what': '站内连接箍 / 支架', 'owner': 'Claude (P1)'},
                  **reserve_hits(e['a'], e['b'], e['distance_m'])) for e in edges if e['kind'] == 'structuralGap']
    for comp in floating:
        if any(e['kind'] == 'structuralGap' and (e['a'] in comp) != (e['b'] in comp) for e in edges):
            continue                                                  # reached through a recorded gap: closing that gap connects it
        k = min((x for x in comp if x in nearest), key=lambda x: nearest[x]['distance_m'])
        alt = round(piece_dist(T[k], T[SPINE], reach=200.0), 3) if SPINE not in comp else None
        fixes.append(dict({'between': [k, nearest[k]['nearestReachablePiece']], 'gapM': nearest[k]['distance_m'], 'kind': 'floatingComponent', 'component': comp,
                           'what': '结构臂（目标由作者定；主干 %s 相距 %s m）' % (SPINE, alt), 'spineAlternative': {'piece': SPINE, 'distanceM': alt}, 'owner': 'Claude (P1)'},
                          **reserve_hits(k, nearest[k]['nearestReachablePiece'], nearest[k]['distance_m'])))
    hl = m262['installedNearest']['HangarLink']
    fixes.append({'between': ['HangarLink', '现装机库 ' + str(hl['part'])], 'gapM': hl['lowerBoundM'], 'kind': 'hangarEnd',
                  'what': '端面离保护体 %.2f m，但最近的现装件至少 %s m，中间是原装配保护体；要接上需像冠支撑那样的窄例外，否则端面停在保护体外加端盖' % (mount['HangarLink'], hl['lowerBoundM']),
                  'owner': 'Codex decision (I-03)', 'gapRegionHitsReserves': ['original-assembly-preserve']})
    if 'ServiceTrusses:service_truss_to_hangar' in m262['installedNearest']:
        sn = m262['installedNearest']['ServiceTrusses:service_truss_to_hangar']
        fixes.append({'between': ['ServiceTrusses:service_truss_to_hangar', '现装机库 ' + (sn['part'] or '（%g m 内无）' % NEAR_PART)], 'gapM': sn['lowerBoundM'], 'kind': 'trussEnd',
                      'what': '桁架“机库端”%g m 内没有现装件：改为收在站内结构（ServiceModule / HangarLink）上，不需要挂点' % NEAR_PART, 'owner': 'Claude (P1)', 'gapRegionHitsReserves': []})
    m262['structuralFixes'] = fixes
    m262['reEvaluateCollision'] = sorted({x.split(':')[0] for f in fixes if f['owner'] == 'Claude (P1)' for x in f['between'] if x.split(':')[0] in T} | {'ApproachCrown', 'BerthSigns'})
    rows = []
    for p in pcs:
        cls = reuse_class(p); refs = [{'file': IDX[f]['file'], 'sha256': IDX[f]['sha256'], 'lod': IDX[f]['lod'], 'triangles': int(IDX[f]['triangles']), 'materials': IDX[f]['materials'].split(';'),
                                       'sockets': [s for s in IDX[f]['sockets'].split(';') if s]} for f in HAVEN_REF.get(p['kit'], [])]
        other = [q['piece'] for q in PIE['stations'][[s for s in S.STATIONS if s != st][0]] if q['kit'] and q['kit'] == p['kit'] and p['kit'] in SHARED]
        touches = [i[0] for i in IFACES if i[3] == 'all' or p['id'] in i[3]]; ch_ = next((c for c in m262['chunks'] if c['id'] == p['id']), None)
        rows.append({'piece': p['piece'], 'id': p['id'], 'reuseClass': cls, 'reuseClassCn': CLASS_CN[cls], 'kit': p['kit'], 'sharedWith': other, 'havenReferences': refs,
                     'p0': {'triangles': p['triangles'], 'sizeM': p['sizeM'], 'conceptParts': p['conceptParts']}, 'hangarMountDistance_m': round(mount[p['id']], 3),
                     'buildLevel': level.get(p['id']), 'buildAfter': via.get(p['id']), 'attachments': [dict(e, other=e['b'] if e['a'] == p['id'] else e['a']) for e in edges if p['id'] in (e['a'], e['b'])],
                     'interfaces': touches, 'authoringBlockers': [], 'integrationGates': [],
                     'p1Outputs': ['LOD0 / LOD1 / LOD2 FBX (same pivot and slot order)', 'site-space triangle OBJ', 'sourceToSite matrix', 'bounds + semantic material slots (<= 4 opaque)',
                                   'collision proposal (closed box / convex, stable IDs)'] +
                     (['mount references (MAIN262 mounts)'] if p['id'] in ('BerthSigns', 'ApproachCrown') else []) +
                     (['%d spatial child chunks along %s (<= 160 m)' % (ch_['childChunks'], ch_['longAxis'])] if ch_ else []),
                     'collisionBaseline': {'r4Proxies': m262['collision']['perPiece'][p['id']]['r4Proxies'],
                                           'p1': 'new / re-evaluate' if p['id'] in m262['reEvaluateCollision'] else 'reuse r4 by SHA if the visual solid stays unchanged'},
                     'canPrepareWithoutModelling': {'shared-kit': 'one parametric spec for both stations (section, lengths, board convention)', 'haven-reference': 'map to the frozen haven piece: slots, scale, socket convention',
                                                    'station-family': 'one family spec with the P0 sizes', 'station-unique': 'part list and attachment points from P0', 'optional': 'supports to the four roof mounts (MAIN262 crown)'}[cls]})
    plan['stations'][st] = {'pieces': rows, 'edges': edges, 'components': comps, 'hangarMounted': sorted(mounted), 'floatingComponents': floating, 'unreachableWithin3m': unreach,
                            'unreachableNearest': nearest, 'main262': m262,
                            'structuralGaps': [e for e in edges if e['kind'] == 'structuralGap'],
                            'buildOrder': [sorted([k for k in level if level[k] == L]) for L in range(max(level.values()) + 1)] + ([sorted(unreach)] if unreach else [])}
    print('W02P1', st, 'edges', len(edges), 'gaps', [(e['a'], e['b'], e['distance_m']) for e in edges if e['kind'] == 'structuralGap'], 'mounted', sorted(mounted),
          'floating', floating, 'unreachable', unreach, flush=True)
hl_gap = {st: next(f for f in plan['stations'][st]['main262']['structuralFixes'] if f['kind'] == 'hangarEnd') for st in S.STATIONS}
hl_mount = {st: next(r for r in plan['stations'][st]['pieces'] if r['id'] == 'HangarLink')['hangarMountDistance_m'] for st in S.STATIONS}
RESIDUAL['I-03'] = [('连接廊机库端：P0 端面离保护体 %.2f m，但最近的现装机库件（%s）至少 %.2f m，中间隔着原装配保护体；契约没有给挂点或例外。要么给一个窄例外棱柱让连接廊接上，要么 P1 端面停在保护体外加端盖'
                     % (min(hl_mount.values()), '；'.join('%s %s' % (CN_ST[s], hl_gap[s]['between'][1].split(' ')[-1]) for s in S.STATIONS), min(hl_gap[s]['gapM'] for s in S.STATIONS)), 'decision')]
for iid, title, need, touches, src, status, ref, answer in IFACES:
    plan['interfaces'].append({'id': iid, 'title': title, 'need': need, 'source': src, 'owner': 'Codex', 'main262': status, 'main262Ref': ref, 'main262Answer': answer,
                               'residual': [{'item': t, 'gate': g, 'owner': 'Codex'} for t, g in RESIDUAL[iid]], 'blocksP1Authoring': False,
                               'touches': {st: [p['id'] for p in PIE['stations'][st] if touches == 'all' or p['id'] in touches] for st in S.STATIONS}})
for st in S.STATIONS:
    for r in plan['stations'][st]['pieces']:
        r['integrationGates'] = [i['id'] for i in plan['interfaces'] if i['id'] in r['interfaces'] and i['residual']]
json.dump(plan, open(os.path.join(WORK, 'data', 'p1-plan.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
# ---------------------------------------------------------------- markdown tables
CN = {'meadow': '麦穗站', 'relay': '远望站'}; KN = {'contact': '贴合', 'nearContact': '近贴（≤ 0.75 m）', 'structuralGap': '结构缺口', 'hangarMount': '挂在共享机库'}
md = ['# ART-WORLD-02 P1 准备：复用关系、制作依赖与待定接口（自动生成，数字以 p1-plan.json 为准）', '',
      '只整理，不建模。距离为 P0 灰盒三角面之间的精确最小距离；与保护体、现装件的距离是按三角形包围盒算的下限（≥）。MAIN262 已放行 P1 制作，下表“仍待验”都是 Codex 的集成门槛或决定，不阻塞建模。', '']
for st in S.STATIONS:
    s_ = plan['stations'][st]; md += ['## %s' % CN[st], '', '| 分件 | 复用类别 | 复用族 / 参照 | P0 三角 | 建造层 | 接在 | 仍待验的接口 |', '|---|---|---|---|---|---|---|']
    for r in s_['pieces']:
        ref = r['kit'] or '—'
        if r['havenReferences']:
            ref += '（' + '、'.join(os.path.basename(x['file']) for x in r['havenReferences']) + '）'
        if r['sharedWith']:
            ref += '；共用：' + '、'.join(r['sharedWith'])
        a = r['buildAfter']; after = '—' if a is None else '%s（%s %.2f m）' % ({'shared hangar': '共享机库'}.get(a['from'], a['from']), KN[a['kind']], a['distance_m'])
        md.append('| %s | %s | %s | %d | %s | %s | %s |' % (r['id'], r['reuseClassCn'], ref, r['p0']['triangles'], '—' if r['buildLevel'] is None else r['buildLevel'], after, '、'.join(r['integrationGates'])))
    md += ['', '- 挂在共享机库上（离保护包络 ≤ 1.1 m）：' + '、'.join(s_['hangarMounted']),
           '- 结构缺口（0.75–3 m，P1 需补构件或确认）：' + ('；'.join('%s ↔ %s %.2f m' % (e['a'], e['b'], e['distance_m']) for e in s_['structuralGaps']) or '无'),
           '- 与机库不连通的组（按贴合 / 近贴）：' + ('；'.join('、'.join(c) for c in s_['floatingComponents']) or '无'),
           '- 3 m 内够不到任何件：' + ('、'.join('%s（最近 %s %.1f m）' % (k, v['nearestReachablePiece'], v['distance_m']) for k, v in s_['unreachableNearest'].items()) or '无'), '']
md += ['## 接口：MAIN262 已答复与仍待验', '', '| 编号 | 接口 | MAIN262 | 答复要点 | 仍待验（Codex） | 涉及（麦穗 / 远望） |', '|---|---|---|---|---|---|']
for i in plan['interfaces']:
    md.append('| %s | %s | %s | %s | %s | %d / %d 件 |' % (i['id'], i['title'], {'provided': '已给', 'partly': '部分'}[i['main262']], i['main262Answer'],
                                                     '；'.join(('【需决定】' if x['gate'] == 'decision' else '') + x['item'] for x in i['residual']) or '—',
                                                     len(i['touches']['meadow']), len(i['touches']['relay'])))
for st in S.STATIONS:
    m = plan['stations'][st]['main262']; md += ['', '## MAIN262 对照：%s' % CN[st], '', '契约分件与 P0 一致（名称、轴心、包围盒）：%s' % ('是' if m['contractPiecesMatchP0'] else '否'), '',
                                                  '| 挂点 | 位置（站点 m） | 支撑件 | 核对 |', '|---|---|---|---|']
    for r in m['mounts']:
        if 'strut' in r:
            s = r['strut']; chk = '屋顶顶面 %.2f m，差 %.1e m；在屋顶范围内：%s；支撑到冠低端 (%.2f, %.2f, %.2f)：外撇 %.2f m、升高 %.2f m、长 %.2f m、偏垂直 %.1f°；两端都在例外棱柱内：%s，端部离棱柱侧面 ≥ %.2f m' % (
                r['roofTopM'], r['onRoofDeltaM'], '是' if r['insideRoofXY'] else '否', *s['toSiteM'], s['splayM'], s['riseM'], s['lengthM'], s['tiltFromVerticalDeg'],
                '是' if s['bothEndsInsidePrism'] else '否', s['endClearanceToPrismSidesM'])
        else:
            chk = '面 %s m 在门楣 x / z 内：%s；在门楣前 %.2f m，最大加深 0.05 m；位于出港走廊内（只许无碰撞图形）：%s' % (
                '×'.join(str(v) for v in r['maxFaceM']), '是' if r['faceInsideHeaderXZ'] else '否', r['inFrontOfHeaderM'], '是' if r['insideOutboundCorridor'] else '否')
        md.append('| %s | (%s) | %s | %s |' % (r['id'], ', '.join('%.2f' % v for v in r['positionSiteM']), r['support'], chk))
    b, c = m['budget'], m['collision']
    md += ['', '- 冠体：P0 底 %.2f m（契约 ≥ 29.5），离屋顶 %.2f m；可选、可单独关闭。' % (m['crownBody']['p0BottomM'], m['crownBody']['aboveRoofM']),
           '- 站牌：P0 高位立柱 / 横梁 / 板（%d 三角）只作参照，不重建；P1 = 门楣上 1 块站牌面 + 2 个信标皮，无碰撞；背面（−Y）口没有挂点，不做。' % m['signs']['p0Triangles'],
           '- 三角预算（每站含冠与支撑，上限非目标）：LOD0 / 1 / 2 = %s；P0 灰模 %d 三角，占各档 %s。' % (' / '.join(str(v) for v in b['lodBudgetsTriangles']), b['p0Triangles'],
                                                                                   ' / '.join('%.0f%%' % (100 * v) for v in b['p0ShareOfEachLod'])),
           '- 空间子块（长轴 > 160 m）：' + ('；'.join('%s %.0f m → %d 块%s' % (x['id'], x['lengthM'], x['childChunks'], '' if x['namedInContract'] else '（契约未点名，可选）') for x in m['chunks']) or '无'),
           '- 碰撞基线：r4 提案 %d 个（SHA 见 json），预算 %d；P0 站牌立柱的 %d 个随站牌一起不再沿用，可直接复用的上限 %d 个，余量 %d 个给冠支撑、连接件和改动过的轮廓。需重评：%s。' % (
               c['r4Total'], c['budget'], c['dropWithP0Signs'], c['r4Total'] - c['dropWithP0Signs'], c['budget'] - (c['r4Total'] - c['dropWithP0Signs']), '、'.join(m['reEvaluateCollision'])),
           '- 原生默认相机帧（50 Hz，标“当前默认”；提议追尾另行标注）：' + '；'.join('%s 船 (%s) 相机 (%s) 吊臂 %.2f m' % (f['frame'], ', '.join('%.2f' % v for v in f['shipSiteM']),
                                                                                      ', '.join('%.2f' % v for v in f['cameraSiteM']), f['boomM']) for f in m['cameraFrames']) +
           '；缩臂帧 %d 帧，最短 %.2f m。' % (m['cameraClampFrames'], m['minimumBoomM']), '', '| 结构补件 | 距离 | 归属 | 补件区域碰到的保护体 | 说明 |', '|---|---|---|---|---|']
    for f in m['structuralFixes']:
        md.append('| %s | %s | %s | %s | %s |' % (' ↔ '.join(f['between']), '> %g m' % NEAR_PART if f['gapM'] is None else '%.2f m' % f['gapM'], f['owner'],
                                                 '、'.join(f['gapRegionHitsReserves']) or '无', f['what']))
    md += ['', '| 分件 | 离连续航道包络 ≥ | 离保护体 ≥ | 离出港走廊 ≥ | 离旧进近保护 ≥ | 最近现装件（≥ 距离） |', '|---|---|---|---|---|---|']
    for k, v in m['clearanceLowerBoundsM'].items():
        n = m['installedNearest'][k]
        md.append('| %s | %.2f | %.2f | %.2f | %.2f | %s |' % (k, v['continuousCandidateClearance'], v['original-assembly-preserve'], v['automatic-outbound-corridor'],
                                                         v['legacy-opposite-approach-preserve'], '—（30 m 内无）' if n['part'] is None else '%s %.2f m' % (n['part'], n['lowerBoundM'])))
open(os.path.join(WORK, 'data', 'p1-plan.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join(md) + '\n')
# ---------------------------------------------------------------- board: structure / dependency graph per station
FONT = 'C:/Windows/Fonts/msyh.ttc'; f = lambda s: ImageFont.truetype(FONT, s); BG = (14, 16, 20); FG = (232, 236, 240); DIM = (160, 168, 178)
COL = {'shared-kit': (90, 150, 220), 'haven-reference': (110, 190, 140), 'station-family': (200, 170, 90), 'station-unique': (150, 150, 160), 'optional': (230, 200, 140)}
BLOCK = {st: 50 + 62 * max(len(c) for c in [['x'] * 3] + plan['stations'][st]['buildOrder']) + 60 for st in S.STATIONS}   # block height from the tallest column
W_, H_ = 1920, 130 + sum(BLOCK.values()) + 20; im = Image.new('RGB', (W_, H_), BG); d = ImageDraw.Draw(im)
d.text((24, 14), 'ART-WORLD-02 P1 准备 · 两站结构与制作依赖（由 P0 灰盒三角面精确距离推出；不建模）', font=f(26), fill=FG)
d.text((24, 54), '实线 = 贴合 / 近贴；红虚线 = 结构缺口（0.75–3 m，P1 需补构件）；灰框 = 挂在共享机库；从左到右为建造层。', font=f(16), fill=DIM)
for i, (k, c) in enumerate(COL.items()):
    d.rectangle((24 + i * 230, 86, 44 + i * 230, 106), fill=c); d.text((52 + i * 230, 84), CLASS_CN[k], font=f(15), fill=FG)
for si, st in enumerate(S.STATIONS):
    s_ = plan['stations'][st]; y0 = 130 + sum(BLOCK[x] for x in S.STATIONS[:si]); d.text((24, y0), CN[st], font=f(22), fill=FG)
    cols = [['共享机库']] + s_['buildOrder']; pos = {}; step = min(300, (W_ - 60 - 230) // max(1, len(cols) - 1))
    for ci, colk in enumerate(cols):
        for ri, k in enumerate(colk):
            pos[k] = (60 + ci * step, y0 + 50 + ri * 62)
    by = {r['id']: r for r in s_['pieces']}
    for k in s_['hangarMounted']:
        (x1, y1), (x2, y2) = pos['共享机库'], pos[k]; d.line((x1 + 200, y1 + 20, x2, y2 + 20), fill=(120, 120, 130), width=2)
    tree = {frozenset((r['id'], r['buildAfter']['from'])) for r in s_['pieces'] if r['buildAfter'] and r['buildAfter']['from'] != 'shared hangar'}; routed = 0
    for e in s_['edges']:                                             # build-tree edges + every structural gap; other contacts are in the json
        if e['kind'] != 'structuralGap' and frozenset((e['a'], e['b'])) not in tree:
            continue
        (x1, y1), (x2, y2) = pos[e['a']], pos[e['b']]
        if x1 > x2:
            (x1, y1), (x2, y2) = (x2, y2), (x1, y1)
        if x1 == x2:
            path = [(x1 + 100, y1 + (40 if y1 < y2 else 0)), (x2 + 100, y2 + (0 if y1 < y2 else 40))]
        elif x2 - x1 > step + 1:                                      # skips a column: route along a lane above the nodes (one lane each)
            lane = y0 + 40 - 14 * routed; routed += 1; path = [(x1 + 200, y1 + 20), (x1 + 215 + 40 * routed, lane), (x2 - 15, lane), (x2, y2 + 20)]
        else:
            path = [(x1 + 200, y1 + 20), (x2, y2 + 20)]
        if e['kind'] == 'structuralGap':
            for (ax, ay), (bx, by_) in zip(path[:-1], path[1:]):
                n = max(2, int(math.hypot(bx - ax, by_ - ay) / 14))
                for t in range(0, n, 2):
                    d.line((ax + (bx - ax) * t / n, ay + (by_ - ay) * t / n, ax + (bx - ax) * (t + 1) / n, ay + (by_ - ay) * (t + 1) / n), fill=(230, 80, 70), width=3)
            mx, my = (path[len(path) // 2 - 1][0] + path[len(path) // 2][0]) / 2, (path[len(path) // 2 - 1][1] + path[len(path) // 2][1]) / 2
            d.text((mx + 4, my - 18), '%.2f m' % e['distance_m'], font=f(13), fill=(240, 120, 110))
        else:
            d.line([c for p_ in path for c in p_], fill=(200, 205, 210), width=2)
    for k, (x, y) in pos.items():
        if k == '共享机库':
            d.rectangle((x, y, x + 200, y + 40), outline=(160, 160, 170), width=2, fill=(40, 42, 48)); d.text((x + 12, y + 9), '共享机库（不改）', font=f(15), fill=FG); continue
        r = by[k]; d.rectangle((x, y, x + 200, y + 40), fill=COL[r['reuseClass']], outline=(200, 200, 205) if k in s_['hangarMounted'] else None, width=3)
        d.text((x + 8, y + 2), k, font=f(15), fill=(15, 15, 18)); d.text((x + 8, y + 21), '%d 三角 · %s' % (r['p0']['triangles'], r['kit'] or '—'), font=f(12), fill=(25, 25, 30))
    fl = s_['floatingComponents']; txt = '与机库不连通：' + ('；'.join('、'.join(c) for c in fl) if fl else '无') + '    3 m 内够不到：' + \
        ('、'.join('%s（离 %s %.1f m）' % (k, v['nearestReachablePiece'], v['distance_m']) for k, v in s_['unreachableNearest'].items()) or '无')
    d.text((24, y0 + BLOCK[st] - 44), txt, font=f(15), fill=(240, 150, 120) if fl or s_['unreachableWithin3m'] else DIM)
im.save(os.path.join(WORK, 'boards', 'W02P1-structure.png'), optimize=True)
# ---------------------------------------------------------------- board: MAIN262 mouth mounts over the P0 crown / sign (front and side elevations)
SC, ZR, XR, YR = 13.4, (12.0, 56.0), (-32.0, 32.0), (30.0, 56.0); PH = int((ZR[1] - ZR[0]) * SC); PW, SW = int((XR[1] - XR[0]) * SC), int((YR[1] - YR[0]) * SC)
W2, H2 = 1920, 120 + 2 * (PH + 90); im = Image.new('RGB', (W2, H2), BG); d = ImageDraw.Draw(im)
AMBER, TEAL, RED, GREY = (240, 170, 60), (70, 200, 200), (230, 80, 70), (120, 124, 132)
d.text((24, 14), 'ART-WORLD-02 P1 准备 · MAIN262 门口挂点与冠支撑（P0 几何 + 契约挂点 + 原生门楣 / 屋顶包围盒；不建模）', font=f(24), fill=FG)
d.text((24, 52), '左：正立面，从机库内向外看（+Y），画面右 = 站点 +x；右：侧立面，画面右 = +y（出港方向）。灰 = P0 冠；暗灰 = P0 站牌（参照，不重建）；红框 = 冠支撑例外棱柱；', font=f(15), fill=DIM)
d.text((24, 76), '黄框 = 站牌面上限 20×3 m；琥珀 / 青 = 左 / 右信标；白线 = 由屋顶冠脚到 P0 冠低端的支撑走向；虚线 = 保护体顶 28.48 m、出港走廊（y ≥ 48、z ≤ 32）。', font=f(15), fill=DIM)


def dashed(pts, fill, w=1, seg=8):
    for (ax, ay), (bx, by_) in zip(pts[:-1], pts[1:]):
        n = max(2, int(math.hypot(bx - ax, by_ - ay) / seg))
        for t in range(0, n, 2):
            d.line((ax + (bx - ax) * t / n, ay + (by_ - ay) * t / n, ax + (bx - ax) * (t + 1) / n, ay + (by_ - ay) * (t + 1) / n), fill=fill, width=w)


for si, st in enumerate(S.STATIONS):
    s_ = plan['stations'][st]; m = s_['main262']; G = S.read_obj_groups(os.path.join(P0, 'obj', 'W02_%s_greybox.obj' % st)); y0 = 120 + si * (PH + 90)
    d.text((24, y0), CN[st], font=f(22), fill=FG); fx0, sx0 = 60, 60 + PW + 60; py0 = y0 + 40
    FX = lambda x, z: (fx0 + (x - XR[0]) * SC, py0 + (ZR[1] - z) * SC); SX = lambda y, z: (sx0 + (y - YR[0]) * SC, py0 + (ZR[1] - z) * SC)
    for x0_, w_ in ((fx0, PW), (sx0, SW)):
        d.rectangle((x0_, py0, x0_ + w_, py0 + PH), outline=(60, 64, 72), fill=(20, 22, 27))
    sup = {r['support']: r['supportBoundsSiteM'] for r in m['mounts']}
    for sid, bb in sup.items():                                       # installed header / roof (native bounds)
        lo_, hi_ = bb['min'], bb['max']
        d.rectangle((*FX(max(lo_[0], XR[0]), hi_[2]), *FX(min(hi_[0], XR[1]), lo_[2])), fill=(52, 56, 64), outline=GREY)
        d.rectangle((*SX(max(lo_[1], YR[0]), hi_[2]), *SX(min(hi_[1], YR[1]), lo_[2])), fill=(52, 56, 64), outline=GREY)
        d.text(FX(min(hi_[0], XR[1]) - 9.5, lo_[2] + 0.2 if lo_[2] < 20 else hi_[2] + 1.6), '%s %s' % ('门楣' if lo_[2] < 20 else '屋顶', sid), font=f(12), fill=DIM)
    for g, Tg in G.items():                                           # P0 crown and front sign, projected
        if not g.startswith(('ApproachCrown', 'BerthSigns__berth_sign_P')):
            continue
        col = (150, 160, 178) if g.startswith('ApproachCrown') else (95, 98, 106)
        for t in Tg:
            d.polygon([FX(v[0], v[2]) for v in t], fill=col); d.polygon([SX(v[1], v[2]) for v in t], fill=col)
    for pr in PRISMS:
        d.rectangle((*FX(pr['min'][0], pr['max'][2]), *FX(pr['max'][0], pr['min'][2])), outline=RED, width=2)
    d.rectangle((*SX(PRISMS[0]['min'][1], PRISMS[0]['max'][2]), *SX(PRISMS[0]['max'][1], PRISMS[0]['min'][2])), outline=RED, width=2)
    pz = next(k for k in CON['places'] if k['id'] == st)['protectedOriginalAssemblyBlenderM']['max'][2]
    dashed([FX(XR[0], pz), FX(XR[1], pz)], (200, 120, 110)); dashed([SX(YR[0], pz), SX(YR[1], pz)], (200, 120, 110))
    dashed([SX(48, ZR[0]), SX(48, 32), SX(YR[1], 32)], (110, 170, 230)); dashed([FX(XR[0], 32), FX(XR[1], 32)], (110, 170, 230))
    d.text(SX(48.3, 32.6), '出港走廊', font=f(12), fill=(110, 170, 230)); d.text(FX(XR[0] + 0.5, pz + 0.3), '保护体顶 %.2f' % pz, font=f(12), fill=(200, 120, 110))
    for r in m['mounts']:
        p = r['positionSiteM']
        if 'strut' in r:
            s = r['strut']; d.line((*FX(p[0], p[2]), *FX(s['toSiteM'][0], s['toSiteM'][2])), fill=(245, 245, 245), width=3)
            d.line((*SX(p[1], p[2]), *SX(s['toSiteM'][1], s['toSiteM'][2])), fill=(245, 245, 245), width=3)
            for c_ in (FX(p[0], p[2]), SX(p[1], p[2])):
                d.ellipse((c_[0] - 4, c_[1] - 4, c_[0] + 4, c_[1] + 4), fill=(255, 255, 255))
        else:
            w_, h_ = r['maxFaceM']; col = AMBER if r['id'].endswith('left') else TEAL if r['id'].endswith('right') else (235, 215, 90)
            d.rectangle((*FX(p[0] - w_ / 2, p[2] + h_ / 2), *FX(p[0] + w_ / 2, p[2] - h_ / 2)), outline=col, width=2, fill=None if r['id'] == 'sign.front' else col)
            d.line((*SX(p[1], p[2] + h_ / 2), *SX(p[1], p[2] - h_ / 2)), fill=col, width=3)
    d.text(FX(-9.5, 19.5), '站牌面 ≤ 20×3 m（运行时文字）', font=f(13), fill=(235, 215, 90))
    st_ = [r['strut'] for r in m['mounts'] if 'strut' in r][0]
    d.text(FX(-31.5, 54.5), '冠底 %.2f m · 冠脚 4 个在屋顶 %.2f m · 支撑 外撇 %.2f m / 升高 %.2f m / 长 %.2f m · 两端在棱柱内：%s' % (
        m['crownBody']['p0BottomM'], m['mounts'][-1]['roofTopM'], st_['splayM'], st_['riseM'], st_['lengthM'], '是' if all(r['strut']['bothEndsInsidePrism'] for r in m['mounts'] if 'strut' in r) else '否'),
        font=f(13), fill=FG)
    for xv in (-24, -16, 0, 16, 24):
        d.text((FX(xv, ZR[0])[0] - 8, py0 + PH + 4), '%d' % xv, font=f(12), fill=DIM)
    for yv in (38, 41.5, 48):
        d.text((SX(yv, ZR[0])[0] - 10, py0 + PH + 4), '%g' % yv, font=f(12), fill=DIM)
    for zv in (14.3, 23.1, 29.5, 32):
        d.text((sx0 + SW + 8, SX(YR[1], zv)[1] - 8), 'z %g' % zv, font=f(12), fill=DIM)
    tx0 = sx0 + SW + 70; ty = py0
    for line in ['挂点核对（MAIN262 mounts）'] + ['%s：%s' % (r['id'], ('在门楣内 · 前 %.2f m' % r['inFrontOfHeaderM']) if 'strut' not in r else
                                                    ('屋顶 %.2f · 棱柱内 %s · 端距 %.2f m' % (r['roofTopM'], '是' if r['strut']['bothEndsInsidePrism'] else '否', r['strut']['endClearanceToPrismSidesM'])))
                                       for r in m['mounts']] + ['', '原生默认相机（50 Hz）：'] + \
            ['%s：相机 (%.1f, %.1f, %.1f) · 吊臂 %.2f m' % (c['frame'], *c['cameraSiteM'], c['boomM']) for c in m['cameraFrames']]:
        d.text((tx0, ty), line, font=f(14), fill=FG if line.endswith('：') or line.startswith('挂点') else DIM); ty += 24
im.save(os.path.join(WORK, 'boards', 'W02P1-mounts.png'), optimize=True)
print('W02P1_PLAN ok', {st: len(plan['stations'][st]['structuralGaps']) for st in S.STATIONS},
      {st: [(f['between'], f['gapM'], f['owner']) for f in plan['stations'][st]['main262']['structuralFixes']] for st in S.STATIONS}, flush=True)
