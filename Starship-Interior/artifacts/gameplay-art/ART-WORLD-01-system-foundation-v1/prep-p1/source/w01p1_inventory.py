# ART-WORLD-01-P1 prep (Claude): the layered resource integration checklist for the first system. Every resource the P1 scene needs is
# classified as REUSE (frozen, by path + SHA, no re-export), NEW (production asset still to make) or DECISION (waits for an engineering /
# design decision), with dependencies, LOD (triangles measured from the frozen FBX with the read-only FLIGHT-01 fbx_raw parser), material
# slots (from the FBX Material nodes and the package manifests) and the proposed load range. Pending decisions of P0 stay pending (sun
# position, mining_moon parent, ring shadow / daylight). Reads only; writes data/ and a CSV index into the prep output folder.
# Usage: python w01p1_inventory.py <source dir> <游戏 root> <out dir>
import sys, os, json, glob, math, hashlib, csv, importlib.util
SRC, ROOT, OUT = sys.argv[1:4]
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import w01_common as C
GA = C.GA
P0 = GA + 'ART-WORLD-01-system-foundation-v1/staging-p0'
_spec = importlib.util.spec_from_file_location('fbx_raw_flight01', os.path.join(ROOT, C.FLIGHT01, 'source', 'fbx_raw.py'))
FR = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(FR)
os.makedirs(os.path.join(OUT, 'data'), exist_ok=True)
J = lambda *p: json.load(open(os.path.join(ROOT, *p), encoding='utf-8'))
LAY = J(P0, 'data', 'system-layout.json'); P = LAY['proposed']
FILES = []


def sums_sha(pkg):
    return C.sha(os.path.join(ROOT, pkg, 'SHA256SUMS.txt'))


def fbx_stats(path):
    top = FR.parse_fbx(path); objs = FR.find(top, 'Objects')[0][2]
    tris = verts = 0; uv = 0
    for g in FR.find(objs, 'Geometry'):
        pv = FR.find(g[2], 'PolygonVertexIndex')
        if not pv:
            continue
        n = 0
        for k in pv[0][1][0]:
            n += 1
            if k < 0:
                tris += n - 2; n = 0
        verts += len(FR.find(g[2], 'Vertices')[0][1][0]) // 3; uv = max(uv, len(FR.find(g[2], 'LayerElementUV')))
    models = [m[1][1].split(b'\x00')[0].decode('utf-8', 'replace') for m in FR.find(objs, 'Model')]
    mats = sorted({m[1][1].split(b'\x00')[0].decode('utf-8', 'replace') for m in FR.find(objs, 'Material')})
    return {'triangles': tris, 'vertices': verts, 'uvSets': uv, 'materials': mats, 'meshModels': len([m for m in models if not m.startswith(('UCX_', 'SOCKET_'))]),
            'collisionModels': len([m for m in models if m.startswith('UCX_')]), 'sockets': sorted(m for m in models if m.startswith('SOCKET_'))}


def collect(groups):
    """groups: [(package, glob)] in supersede order (later wins by file name). Returns resolved file rows."""
    res = {}
    for pkg, pat in groups:
        for p in sorted(glob.glob(os.path.join(ROOT, pkg, pat))):
            res[os.path.basename(p)] = (pkg, p)
    rows = []
    for name, (pkg, p) in sorted(res.items()):
        st = fbx_stats(p); rel = os.path.relpath(p, ROOT).replace('\\', '/')
        lod = 'LOD1' if '_LOD1' in name else 'Collision' if 'Collision' in name or name.startswith('UCX_') else 'LOD0'
        row = dict(st, file=rel, sha256=C.sha(p), package=pkg, packageSums=sums_sha(pkg), lod=lod, part=name.replace('.fbx', '').replace('_LOD0', '').replace('_LOD1', ''))
        rows.append(row); FILES.append(row)
    return rows


def parts(rows):
    out = {}
    for r in rows:
        o = out.setdefault(r['part'], {'part': r['part'], 'lods': {}, 'materials': set()})
        o['lods'][r['lod']] = {'triangles': r['triangles'], 'file': r['file']}; o['materials'] |= set(r['materials'])
    return [dict(v, materials=sorted(v['materials'])) for k, v in sorted(out.items())]


def summary(rows):
    lod0 = sum(r['triangles'] for r in rows if r['lod'] == 'LOD0'); lod1 = sum(r['triangles'] for r in rows if r['lod'] == 'LOD1')
    mats = sorted({m for r in rows for m in r['materials']})
    return {'files': len(rows), 'lod0Triangles': lod0, 'lod1Triangles': lod1, 'materialSlots': mats, 'materialSlotCount': len(mats),
            'collisionModels': sum(r['collisionModels'] for r in rows), 'sockets': sorted({s for r in rows for s in r['sockets']})}


def manifest_status(pkg):
    p = os.path.join(ROOT, pkg, 'manifest.json')
    if not os.path.isfile(p):
        return None
    m = json.load(open(p, encoding='utf-8'))
    return {k: m[k] for k in ('status', 'acceptanceState') if k in m}


ITEMS = []


def item(iid, layer, where, title, cat, owner, deps, load, lod=None, mats=None, sources=None, status=None, notes=None, newSpec=None):
    ITEMS.append({'id': iid, 'layer': layer, 'location': where, 'title': title, 'category': cat, 'owner': owner, 'dependencies': deps, 'loadRange': load,
                  'lod': lod, 'materialSlots': mats, 'sources': sources, 'status': status, 'notes': notes, 'newSpec': newSpec})


HAV = GA + 'ART-GP-006-main173-closeout/staging'
r_hA = collect([(HAV + '/ART-GP-006A-haven-r4', 'fbx/*.fbx'), (GA + 'ART-GP-006-main175-marker-slot/staging', '**/*.fbx')])
r_hB = collect([(HAV + '/ART-GP-006B-haven-ring-r3', 'fbx/*.fbx')])
r_005 = collect([(GA + 'ART-GP-005/staging', 'fbx/*.fbx'), (GA + 'ART-GP-005-fix-main159/staging', 'fbx/*.fbx')])
r_005B = collect([(GA + 'ART-GP-005B/staging', 'fbx/*.fbx'), (GA + 'ART-GP-005B-fix-main159/staging', 'fbx/*.fbx')])
r_qn = collect([(GA + 'ART-GP-006C-qinghe/staging-near', 'fbx/*.fbx'), (GA + 'ART-GP-006C-qinghe/staging-near-r2', 'fbx/*.fbx')])
r_qf = collect([(GA + 'ART-GP-006C-qinghe/staging-far', 'fbx/*.fbx')])
r_buoy = collect([(C.FLIGHT01, 'fbx/SM_MK_*.fbx')])
r_fx = collect([(C.FLIGHT01, 'fbx/SM_FX_*.fbx')])
NEAR_LOD = 'StellarEnvironment168 lod: 600 m / 300 m / 3 km are concept grouping only (frozenDistances false); proposal LOD0 <= 600 m, LOD1 <= 3 km'
# ---------------------------------------------------------------- near layer
item('N-haven-near', 'near', 'haven 启明港', '启明港近景泊位组 / 吊车甲板 / 储罐 / 维修架（006A r4 + 175 号泊位牌插槽补丁）', 'REUSE', 'Codex import',
     ['StellarEnvironment168 contract r2 (station165 frame)', 'install before N-haven-ring (companion slice)', 'original 07 hangar stays as installed'],
     {'frame': 'haven (station165)', 'active': 'haven local scene', 'lod': NEAR_LOD, 'collision': '462 proposals (440 box + 22 convex) in the package data, not engine collision'},
     lod=summary(r_hA), mats=summary(r_hA)['materialSlots'], sources={'packages': sorted({r['package'] for r in r_hA}), 'parts': parts(r_hA)},
     status=manifest_status(HAV + '/ART-GP-006A-haven-r4'), notes='parameter materials, UV0 box projection 4 m; LOD1 for 6 of 8 parts (DeckFrame / Berth07Marker LOD0 only)')
item('N-haven-ring', 'near', 'haven 启明港', '启明港脊梁与环（006B r3）', 'REUSE', 'Codex import', ['N-haven-near (install dependency)', 'StellarEnvironment168 contract r2'],
     {'frame': 'haven (station165)', 'active': 'haven local scene; the ring (R 260 m, centre x 1050 m) also reads at 1-20 km as a silhouette', 'lod': NEAR_LOD},
     lod=summary(r_hB), mats=summary(r_hB)['materialSlots'], sources={'packages': [HAV + '/ART-GP-006B-haven-ring-r3'], 'parts': parts(r_hB)},
     status=manifest_status(HAV + '/ART-GP-006B-haven-ring-r3'))
item('N-agri-pad', 'near', 'agri_surface 青禾地表港', '青禾地表港港台（005 + main159 修正）', 'REUSE', 'Codex import', ['surface005 frame', 'textures from the base batch (fix references them)'],
     {'frame': 'agri_surface (surface005)', 'active': 'surface port scene', 'lod': 'single LOD per piece'}, lod=summary(r_005), mats=summary(r_005)['materialSlots'],
     sources={'packages': [GA + 'ART-GP-005/staging', GA + 'ART-GP-005-fix-main159/staging'], 'parts': parts(r_005)}, status=manifest_status(GA + 'ART-GP-005/staging'))
item('N-agri-qinghe-near', 'near', 'agri_surface 青禾地表港', '青禾近景地形与设施（006C near + near-r2 四块中心地形法线修正）', 'REUSE', 'Codex import',
     ['N-agri-pad', 'D-agri-terrain-material (A / B choice)', 'border vertices fixed across chunks (seams bit-identical)'],
     {'frame': 'agri_surface (surface005)', 'active': 'surface port scene', 'extent': '+-650 m', 'lod': 'terrain one LOD per chunk (keep LOD0 until seams measured); facility LOD1 shares pivot / slots'},
     lod=summary(r_qn), mats=summary(r_qn)['materialSlots'], sources={'packages': [GA + 'ART-GP-006C-qinghe/staging-near', GA + 'ART-GP-006C-qinghe/staging-near-r2'], 'parts': parts(r_qn)},
     status=manifest_status(GA + 'ART-GP-006C-qinghe/staging-near'))
item('N-agri-qinghe-far', 'near', 'agri_surface 青禾地表港', '青禾远景地形至 ±18 km（006C far：32 块、高架、河、风机）', 'REUSE', 'Codex import', ['N-agri-qinghe-near (normals continuous)'],
     {'frame': 'agri_surface (surface005)', 'active': 'surface port scene and the final approach', 'extent': '+-18 km to the skyline, no fog edge hider', 'lod': 'far chunks are the coarse level'},
     lod=summary(r_qf), mats=summary(r_qf)['materialSlots'], sources={'packages': [GA + 'ART-GP-006C-qinghe/staging-far'], 'parts': parts(r_qf)},
     status=manifest_status(GA + 'ART-GP-006C-qinghe/staging-far'))
item('D-agri-terrain-material', 'near', 'agri_surface 青禾地表港', '青禾地形材质 006D r5（A / B 两方案，贴图冻结于 r1 / r5）', 'DECISION', 'Codex (choose A or B, GPU shimmer test)',
     ['N-agri-qinghe-near', 'N-agri-qinghe-far'], {'frame': 'agri_surface', 'active': 'surface port scene'}, mats=['MI_AGP006_QingheTerrain (vertex colour R rock / G crop / B wet meadow)'],
     sources={'packages': [GA + 'ART-GP-006D-qinghe-terrain-material/staging', GA + 'ART-GP-006D-qinghe-terrain-material/staging-r5']},
     status=manifest_status(GA + 'ART-GP-006D-qinghe-terrain-material/staging-r5'), notes='r5-tool-fix / r6 are tool fixes only; pending: UE build A / B, shimmer at 60-200 m, near / far blend')
item('N-mine-pad', 'near', 'mine_surface 石脊矿港', '石脊矿港港台（005B + main159 修正）', 'REUSE', 'Codex import', ['surface005 frame'],
     {'frame': 'mine_surface (surface005)', 'active': 'surface port scene', 'lod': 'single LOD per piece'}, lod=summary(r_005B), mats=summary(r_005B)['materialSlots'],
     sources={'packages': [GA + 'ART-GP-005B/staging', GA + 'ART-GP-005B-fix-main159/staging'], 'parts': parts(r_005B)}, status=manifest_status(GA + 'ART-GP-005B/staging'))
item('N-mine-terrain', 'near', 'mine_surface 石脊矿港', '矿港周边地形与 190 m 矿坑（仅 MAIN165 概念）', 'NEW', 'Claude (after receipt)', ['N-mine-pad', 'D-sun-position (low sun shadows)', 'M-mining_moon (surface maps)'],
     {'frame': 'mine_surface (surface005)', 'active': 'surface port scene', 'extent': 'proposal +-650 m near + +-8 km far, airless horizon (curvature: 1800 km radius)'},
     sources={'concept': ['Starship-Interior/artifacts/stellar-concepts-main165/source/blend/mine_depth_concept.blend']},
     newSpec={'pattern': 'same as 006C: near chunks + coarse far chunks, fixed seam vertices, collision = terrain triangles', 'materials': ['MI_W01_MoonRegolith (albedo + normal, airless)', 'MI_W01_MinePitRock'],
              'budget': 'proposal: near <= 60k tris (4 chunks), far <= 40k tris'})
item('N-meadow-station', 'near', 'meadow 麦穗站', '麦穗站近景模块（目前只有 r4 概念站）', 'NEW', 'Claude (after receipt)', ['station165 frame', 'N-buoys (approach slots)', 'D-sun-position'],
     {'frame': 'meadow (station165)', 'active': 'meadow local scene', 'lod': NEAR_LOD},
     sources={'concept': ['Starship-Interior/artifacts/stellar-concepts-main165-r4/work/stations/station_meadow.blend', 'Starship-Interior/artifacts/stellar-concepts-main165-r4/data/proxies_meadow.json']},
     newSpec={'pattern': 'as 006A / 006B: named parts, LOD0 + LOD1 same pivot / slots, collision proposals, keep the shared hangar', 'materials': ['MI_AGP006_* parameter set + greenhouse glass'],
              'budget': 'proposal: LOD0 <= 40k tris, LOD1 <= 12k'})
item('N-relay-station', 'near', 'relay 远望站', '远望站近景模块（目前只有 r4 概念站，630 m 桁架天线）', 'NEW', 'Claude (after receipt)', ['station165 frame', 'N-buoys'],
     {'frame': 'relay (station165)', 'active': 'relay local scene', 'lod': NEAR_LOD},
     sources={'concept': ['Starship-Interior/artifacts/stellar-concepts-main165-r4/work/stations/station_relay.blend', 'Starship-Interior/artifacts/stellar-concepts-main165-r4/data/proxies_relay.json']},
     newSpec={'pattern': 'as 006A / 006B', 'budget': 'proposal: LOD0 <= 30k tris, LOD1 <= 8k; mast as its own part for far silhouette'})
item('N-buoys', 'near', 'all five ports', '进近浮标（FLIGHT-01，LOD0 / LOD1 / 远景卡）', 'REUSE', 'Codex (runtime already places them per MAIN235)',
     ['MAIN235 <port>/approach/<1..3>/<left|right>', 'surface ports: gate height 120 m / distance 300 m (WayfarerSurfaceNavigation)'],
     {'frame': 'each port frame, never camera attached', 'lod': 'LOD0 <= 400 m, LOD1 <= 1500 m, far card <= 6000 m (fade from 5000 m)'},
     lod=summary(r_buoy), mats=['M_MK_Body', 'M_MK_Band', 'M_MK_Reflector', 'M_MK_Emissive', 'M_MK_FarSprite'], sources={'packages': [C.FLIGHT01], 'parts': parts(r_buoy)},
     status={'status': 'FLIGHT-01 P1 frozen; runtime placement in WayfarerFlightVisuals (Codex)'})
item('N-ship-K01', 'near', 'player ship', 'K-01 现装船体（座舱、舱盖玻璃）', 'REUSE', 'installed (Codex)', [], {'active': 'always'},
     status={'status': 'installed current import; P0 only read it through GP010 k01d_prep'}, notes='no change for WORLD-01')
# ---------------------------------------------------------------- mid layer (bodies, distant facilities)
bd = {b['id']: b for b in P['bodies']}; sites = {s['locationId']: s for s in P['portSites']}
locs = {l['id']: l for l in LAY['baseline']['snapshot']['locations']}


def ang_table(body):
    c = bd[body]['centerMetres']; r = bd[body]['radiusMetres']
    return {lid: round(C.angular_diameter_deg(r, math.dist(c, l['frame']['origin'])), 4) for lid, l in locs.items()}


TIERS = {'mesh': '>= 2 deg: sphere mesh (cube-sphere) + atmosphere / cloud shells, camera-relative float64 placement',
         'impostor': '0.1 .. 2 deg: lit sphere impostor (phase from the sun direction)', 'point': '< 0.1 deg: point sprite with phase-correct brightness'}


def tiers(tab):
    return {k: ('mesh' if v >= 2 else 'impostor' if v >= 0.1 else 'point') for k, v in tab.items()}


for body, title, cat, mats, spec in (
        ('agri_world', '青禾行星本体：地表 / 云 / 夜灯 / 大气', 'NEW', ['MI_W01_AgriSurface (albedo + detail)', 'MI_W01_AgriClouds (alpha, shadowless)', 'MI_W01_AgriNight (emissive mask)',
                                                                   'SkyAtmosphere component (FLIGHT-01 parameters)'],
         {'maps': 'production cube-sphere 6 x 4K albedo / clouds / night (P0 2048 x 1024 equirect are look candidates)', 'atmosphere': 'REUSE FLIGHT-01 atmosphere.json + T_ATM ramps'}),
        ('mining_moon', '矿业月体本体：岩质无大气', 'NEW', ['MI_W01_MoonSurface (albedo + normal / height)', 'dust glow (FLIGHT-01 airless ramp)'],
         {'maps': 'cube-sphere 6 x 2K albedo + height; crater relief for the low sun', 'atmosphere': 'REUSE FLIGHT-01 mining_moon (Rayleigh 0)'}),
        ('warm_giant', '母巨星候选与光环', 'DECISION', ['MI_W01_GiantBands', 'MI_W01_GiantRing (alpha, ring shadow pending)'],
         {'maps': 'only if the parent is adopted: band albedo 2K + ring radial strip', 'blocked': 'D-moon-parent, D-ring-shadow'})):
    tab = ang_table(body)
    item('M-%s' % body, 'mid', body, title, cat, 'Claude maps after receipt; Codex render path',
         ['D-body-render-path', 'D-sun-position'] + (['D-moon-parent', 'D-ring-shadow'] if body == 'warm_giant' else []),
         {'frame': 'system float64 (camera-relative)', 'angularDiameterAtPortsDeg': tab, 'tierAtPorts': tiers(tab), 'tiers': TIERS},
         mats=mats, sources={'p0Candidates': [P0 + '/textures/T_W01_%s_albedo.png' % body], 'flight01': C.FLIGHT01 + '/atmosphere.json'}, newSpec=spec,
         status={'status': 'P0 proposal (system-layout proposed); radius / centre baseline unchanged'})
item('M-distant-stations', 'mid', 'stations 2-200 km away', '远处站点信标（FLIGHT-01 远景卡 / 光晕）', 'REUSE', 'Codex', ['N-buoys far card'],
     {'band': '3 km .. 200 km: beacon card 3-14 px; LOD1 silhouette below 3 km; nothing beyond 200 km'}, mats=['M_MK_FarSprite'],
     sources={'packages': [C.FLIGHT01], 'files': [C.FLIGHT01 + '/fbx/SM_MK_BuoyFarCard.fbx', C.FLIGHT01 + '/textures/T_MK_BeaconHalo.png']})
# ---------------------------------------------------------------- far layer
item('F-starfield', 'far', 'sky', '星野（确定性星表 9600 颗 + 银河带）', 'NEW', 'Claude (export from the P0 catalogue)', ['P0 data/starfield-catalog.json'],
     {'band': 'infinity, attitude only; no translation, no speed streaks'}, mats=['MI_W01_StarField (cubemap, unlit)'],
     sources={'p0': [P0 + '/data/starfield-catalog.json', P0 + '/textures/T_W01_StarField_equirect.png']},
     newSpec={'deliverable': 'cubemap 6 x 2048 HDR (or sprite instances) generated by w01_starfield from the same seed; equirect 4096 kept as preview'})
item('F-star-disc', 'far', 'primary_star', '主恒星圆盘与眩光', 'NEW', 'Claude (sprite) / Codex (light)', ['D-sun-position'],
     {'band': 'infinity in direction; angular diameter 0.89-1.12 deg at the ports (P0 proposal)'}, mats=['MI_W01_StarDisc (limb darkening 0.6)', 'MI_W01_StarGlare'],
     newSpec={'colour': 'FLIGHT-01 referenceSun colorLinear (1, 0.72, 0.45)', 'shadow': 'disc casts no shadow (StellarEnvironment168)'})
item('Q-quantum-fx', 'quantum', 'ship', '量子航行效果（护套 / 流线 / 场环 / 光点 / 一次性爆发）', 'REUSE', 'Codex runtime', ['MAIN183 FSnapshot + FCursor'],
     {'band': 'ship-attached effect layer, never moves stars or destinations'}, lod=summary(r_fx), mats=summary(r_fx)['materialSlots'] or ['additive unlit (Tint)'],
     sources={'packages': [C.FLIGHT01], 'parts': parts(r_fx)})
# ---------------------------------------------------------------- decisions (kept pending from P0)
for iid, title, owner, deps, note in (
        ('D-sun-position', '主恒星位置：P0 提案（照亮两地表港）或原点备选', 'Codex / design', [], 'P0 system-layout proposed.star; per-port sun directions in portSites'),
        ('D-moon-parent', 'mining_moon 父体：MAIN165 带环巨星候选或直接绕恒星', 'Codex / design', [], 'legacy ID kept either way'),
        ('D-ring-shadow', '光环阴影与日照（StellarEnvironment168 要求单独审阅）', 'Codex / design', ['D-moon-parent'], 'ring shadow on the moon / port lighting'),
        ('D-body-render-path', '天体渲染路径：相机相对大世界、网格 / 替身 / 点的切换、SkyAtmosphere 用法', 'Codex', ['D-sun-position'], 'tiers proposed in M-* loadRange'),
        ('D-sun-light', '每个地点的 DirectionalLight 选择与朝向（太阳圆盘不投影）', 'Codex', ['D-sun-position'], 'P0 planet-shine fill was a CPU approximation'),
        ('D-flight-curve', '连续航路 rules3（圆角 / 姿态）', 'Codex', [], 'MAIN256: CPU-accepted in isolated play (takeover, pause, save failure, reopen), '
                                                                       'not installed; normal departures still use the old rules; P0 curve is illustration only')):
    item(iid, 'decision', '-', title, 'DECISION', owner, deps, None, notes=note)
# ---------------------------------------------------------------- write
cats = {c: [i['id'] for i in ITEMS if i['category'] == c] for c in ('REUSE', 'NEW', 'DECISION')}
json.dump({'schema': 'world01-p1-resource-checklist/1', 'date': '2026-10-30',
           'basis': {'p0': {'path': P0, 'sha256sums': C.sha(os.path.join(ROOT, P0, 'SHA256SUMS.txt'))}, 'contract': {'path': C.AC + 'ART-WORLD-01-system-foundation-main253.json',
                     'sha256': C.sha(os.path.join(ROOT, C.AC, 'ART-WORLD-01-system-foundation-main253.json'))}, 'snapshot': {'path': C.SNAPSHOT[0], 'sha256': C.SNAPSHOT[1]}},
           'categories': {'REUSE': 'frozen, used by path + SHA, no re-export', 'NEW': 'production asset still to make (after the P0 receipt allows)',
                          'DECISION': 'waits for an engineering / design decision; kept pending from P0'},
           'pendingFromP0': ['D-sun-position', 'D-moon-parent', 'D-ring-shadow'], 'byCategory': cats, 'loadTiers': TIERS,
           'items': ITEMS}, open(os.path.join(OUT, 'data', 'p1-resource-checklist.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
with open(os.path.join(OUT, 'data', 'p1-file-index.csv'), 'w', encoding='utf-8-sig', newline='') as fh:
    w = csv.writer(fh); w.writerow(['file', 'sha256', 'package', 'packageSha256Sums', 'lod', 'triangles', 'vertices', 'uvSets', 'materials', 'collisionModels', 'sockets'])
    for r in FILES:
        w.writerow([r['file'], r['sha256'], r['package'], r['packageSums'], r['lod'], r['triangles'], r['vertices'], r['uvSets'], ';'.join(r['materials']), r['collisionModels'],
                    ';'.join(r['sockets'])])
CATZH = {'REUSE': '可直接复用（冻结，按路径 + SHA 引用，不重新导出）', 'NEW': '需新制（P0 回执允许后制作）', 'DECISION': '待工程 / 设计决定（本轮保留待定）'}
LAYZH = {'near': '近景', 'mid': '中景', 'far': '远景', 'quantum': '量子层', 'decision': '决定'}


def cell(x):
    return str(x).replace('|', '/').replace('\n', ' ') if x is not None else '—'


def load_text(l):
    if not l:
        return '—'
    if 'tierAtPorts' in l:
        return '按视径分层：' + '，'.join('%s %s' % (k, v) for k, v in l['tierAtPorts'].items())
    return '；'.join(cell(l[k]) for k in ('frame', 'active', 'band', 'extent', 'lod') if k in l)


md = ['# ART-WORLD-01 P1 分层资源接入清单（自动生成，数字取自 data/p1-resource-checklist.json）', '',
      '三角面由冻结 FBX 实测（FLIGHT-01 只读解析器）；材质槽来自 FBX Material 节点。加载范围是提案，LOD 切换距离归工程。', '']
for c in ('REUSE', 'NEW', 'DECISION'):
    md += ['## %s · %s（%d 项）' % (c, CATZH[c], len(cats[c])), '', '| ID | 层 | 地点 | 资源 | LOD0 / LOD1 三角面 | 材质槽 | 加载范围 | 依赖 | 负责 |', '|---|---|---|---|---|---|---|---|---|']
    for i in ITEMS:
        if i['category'] != c:
            continue
        lod = i['lod'] or {}; tri = ('%s / %s（%d 个 FBX）' % (lod.get('lod0Triangles'), lod.get('lod1Triangles') or '—', lod.get('files'))) if lod else \
            cell((i.get('newSpec') or {}).get('budget'))
        mats = ('%d：%s' % (len(i['materialSlots']), '、'.join(i['materialSlots'][:6]) + ('…' if len(i['materialSlots']) > 6 else ''))) if i['materialSlots'] else '—'
        md.append('| %s | %s | %s | %s | %s | %s | %s | %s | %s |' % (i['id'], LAYZH[i['layer']], cell(i['location']), cell(i['title']), tri, mats, load_text(i['loadRange']),
                                                                   cell('、'.join(i['dependencies']) or '—'), cell(i['owner'])))
    md.append('')
open(os.path.join(OUT, 'data', 'p1-resource-checklist.md'), 'w', encoding='utf-8').write('\n'.join(md))
print('W01P1_INVENTORY items', len(ITEMS), {k: len(v) for k, v in cats.items()}, 'fbx', len(FILES), flush=True)
