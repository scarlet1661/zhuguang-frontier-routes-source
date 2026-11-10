# ART-WORLD-04 candidate-material-p1 (Claude, MAIN429): bindings, read-only check and packaging in one numpy / PIL step (no Blender).
#   check    reads the re-exported FBX and the frozen ones raw (fbx_raw), the textures, the contract and the plan; nothing is taken from the Blender step's memory
#   package  builds <package>.building, re-runs the check on it and renames; refuses to overwrite
# Usage: python w07_finish.py <游戏 root> <work dir> check | package <package dir>
import sys, os, json, hashlib, shutil
import numpy as np
from PIL import Image
G, WORK, MODE = sys.argv[1:4]; SRC = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import fbx_raw, w07_plan as PL
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def gp(rel): return os.path.join(G, rel.replace('/', os.sep))
def jl(p): return json.load(open(p, encoding='utf-8'))
def jd(o, p): json.dump(o, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
CONP = 'Starship-Unreal-Lab/Docs/ArtContracts/ART-WORLD-04-outer-belt-material-main429.json'; CON = jl(gp(CONP)); ASM = jl(gp(PL.W04 + '/data/assembly.json')); B = CON['budget']
def geo(path):
    top = fbx_raw.parse_fbx(path); objs = fbx_raw.find(top, 'Objects')[0][2]; g = fbx_raw.find(objs, 'Geometry')[0]; L = lambda kind: fbx_raw.find(g[2], kind)
    uv = L('LayerElementUV')[0]; nm = L('LayerElementNormal')[0]; f = lambda n, k: fbx_raw.find(n[2], k)[0][1][0]
    pi = np.array(f(g, 'PolygonVertexIndex')); vi = np.where(pi < 0, -pi - 1, pi); bv = f(nm, 'MappingInformationType') == b'ByVertice'      # a fully smooth piece stores one normal per vertex: expand it to corners
    return {'V': np.array(f(g, 'Vertices')), 'I': np.array(f(g, 'PolygonVertexIndex')), 'UV': np.array(f(uv, 'UV')).reshape(-1, 2)[np.array(f(uv, 'UVIndex'))], 'N': (lambda nv, ix: nv[np.array(ix[0][1][0])] if ix else nv)(np.array(f(nm, 'Normals')).reshape(-1, 3), fbx_raw.find(nm[2], 'NormalsIndex'))[vi if bv else slice(None)], 'mats': [m[1][1].split(b'\x00')[0].decode() for m in fbx_raw.find(objs, 'Material')],
            'matIdx': np.array(f(L('LayerElementMaterial')[0], 'Materials')), 'lcl': fbx_raw.props70(fbx_raw.find(objs, 'Model')[0]).get('Lcl Rotation'), 'gs': fbx_raw.props70(fbx_raw.find(top, 'GlobalSettings')[0])['UnitScaleFactor'], 'tangents': len(L('LayerElementTangent'))}
def run(ROOT):
    CHK = []
    def chk(name, ok, detail): CHK.append({'check': name, 'passed': bool(ok), 'detail': detail}); print('  %s %s | %s' % ('ok  ' if ok else 'FAIL', name, json.dumps(detail, ensure_ascii=False)[:300]), flush=True)
    pieces = {}
    for sid, s in ASM['sites'].items():
        for p in s['pieces']: pieces.setdefault(p['piece'], {'slots': p['slots'], 'sites': []})['sites'].append(sid)
    white = sorted(k for k in pieces if k not in PL.EXCLUDED); win = jl(gp(PL.WIN + '/manifest.json'))
    chk('contract and bases: 28 author pieces without the buoy; the terminal base is the window candidate, named by SHA', sha(gp(CONP)) == 'ac7f3f94c086f80d5db7a65785f48931f994c990fcbb46c7ebedab5f7b8f3835' and len(white) == 28 and sha(gp(PL.W04 + '/SHA256SUMS.txt')) == CON['source']['sha256sums'] and sha(gp(PL.WIN + '/fbx/SM_W04_Hub_Terminal.fbx')) == win['candidate']['sha256'],
        {'pieces': len(white), 'excluded': PL.EXCLUDED, 'terminalBaseSha256': win['candidate']['sha256'], 'frozenPackage': CON['source']['sha256sums'][:16]})
    fb = sorted(os.listdir(os.path.join(ROOT, 'fbx'))); res = {}
    for f in fb:
        a, b = geo(gp(PL.W04 + '/fbx/' + f)), geo(os.path.join(ROOT, 'fbx', f)); k = PL.UV_RESCALE[f[:-4]]
        res[f[:-4]] = {'vertices': bool(np.array_equal(a['V'], b['V'])), 'polygons': bool(np.array_equal(a['I'], b['I'])), 'normalsMaxAngleDeg': round(float(np.degrees(np.arccos(np.clip((a['N'] * b['N']).sum(1), -1, 1))).max()), 4) if a['N'].shape == b['N'].shape else None, 'slots': a['mats'] == b['mats'], 'slotPerFace': bool(np.array_equal(a['matIdx'], b['matIdx'])),
                       'node': a['lcl'] == b['lcl'] and a['gs'] == b['gs'], 'uv0MaxErrorAgainstFrozenDividedBy%g' % k: float(np.abs(b['UV'] - a['UV'] / k).max()), 'tangentLayers': b['tangents'], 'triangles': int(len(b['I']) // 3)}
    okf = fb == sorted(k + '.fbx' for k in PL.UV_RESCALE) and all(v['vertices'] and v['polygons'] and v['slots'] and v['slotPerFace'] and v['node'] and v['normalsMaxAngleDeg'] is not None and v['normalsMaxAngleDeg'] < 0.1 and v['tangentLayers'] >= 1 and [x for k2, x in v.items() if k2.startswith('uv0')][0] < 1e-5 for v in res.values())
    chk('re-exported pieces: only UV0 (and the tangents that follow it) differ from the frozen FBX; vertices, polygons, slots and node are equal, per-corner normals within 0.1 degree (importer round trip)', okf, res)
    T = jl(os.path.join(ROOT, 'textures', 'textures.json'))['textures']; tx = sorted(f for f in os.listdir(os.path.join(ROOT, 'textures')) if f.endswith('.png')); tr = {}
    for f in tx:
        a = np.asarray(Image.open(os.path.join(ROOT, 'textures', f)).convert('RGB')); tr[f] = {'size': list(a.shape[:2]), 'wrapStepRatio': T[f]['wrapStepRatio'], 'metallicMax': int(a[..., 2].max()) if f.endswith('ORM.png') else None, 'stdMip0to6': T[f]['greyStdPerMip'][:7], 'shaOk': sha(os.path.join(ROOT, 'textures', f)) == T[f]['sha256']}
    okt = len(tx) == 6 <= B['newTextureFilesMax'] and all((v['size'][0] <= (2048 if 'Industrial' in k else 1024)) and v['wrapStepRatio'] <= 1.05 and v['shaOk'] and (v['metallicMax'] in (None, 0)) and all(x >= y - 0.05 for x, y in zip(v['stdMip0to6'], v['stdMip0to6'][1:])) for k, v in tr.items())
    chk('textures: six files within the size limits, tileable, metallic channel empty, contrast only falls from mip to mip (no pattern that grows when reduced)', okt, tr)
    bind = []; used = set()
    for k in white:
        for sid in pieces[k]['sites']:
            for sl in pieces[k]['slots']: i = PL.bind(k, sl, sid); used.add(i); bind.append({'piece': k, 'site': sid, 'slot': sl, 'instance': i})
    multi = sorted({b['piece'] for b in bind if len({x['instance'] for x in bind if x['piece'] == b['piece'] and x['slot'] == b['slot']}) > 1})
    chk('bindings: every slot of every whitelisted piece has one instance; at most six private instances; no slot renamed or added', used <= set(PL.INSTANCES) and len(used) <= B['privateMaterialInstancesMax'] and not multi, {'bindings': len(bind), 'instances': sorted(used), 'piecesBoundDifferentlyOnTwoSites': multi})
    EX = jl(os.path.join(ROOT, 'data', 'export.json')); fr = EX['frames']; okfr = len(fr) == 3 and all(os.path.exists(os.path.join(ROOT, f['after'].replace('/', os.sep))) and os.path.exists(gp(f['before'])) for f in fr)
    chk('frames: one after frame per site at the frozen arrival camera; the before frames are the frozen files (six in all)', okfr and 2 * len(fr) <= B['previewFramesMax'], {'after': [f['after'] for f in fr], 'beforeByReference': [f['before'].split('/')[-1] for f in fr], 'reusedUnitsShownWithTheCompatibilitySuggestion': EX['reusedUnitsShownWithTheCompatibilitySuggestion']})
    return CHK, bind, white, pieces, tr
if MODE == 'check':
    CHK, bind, white, pieces, tr = run(WORK); p = sum(c['passed'] for c in CHK); jd({'task': 'ART-WORLD-04 candidate-material-p1 (MAIN429)', 'passed': p, 'total': len(CHK), 'checks': CHK, 'method': 'read-only, numpy / PIL; raw FBX read', 'notChecked': ['engine import and compression', 'anti-aliasing and mips in the game', 'the look under the game lights']}, os.path.join(WORK, 'data', 'check.json'))
    print('W07_CHECK %d/%d' % (p, len(CHK))); sys.exit(0 if p == len(CHK) else 1)
PKG = sys.argv[4]; assert not os.path.exists(PKG); BLD = PKG + '.building'; assert not os.path.exists(BLD); REP = jl(os.path.join(WORK, 'data', 'check.json')); assert REP['passed'] == REP['total']
req = open(gp('Starship-Unreal-Lab/Docs/ArtRequests.md'), encoding='utf-8').read(); assert 'MAIN429' in req[:req.index('## MAIN', req.index('## MAIN') + 1)], 'the top MAIN section changed: read it again'
for d in ('fbx', 'textures', 'frames', 'data', 'source'): os.makedirs(os.path.join(BLD, d))
for d in ('fbx', 'textures', 'frames'):
    for f in sorted(os.listdir(os.path.join(WORK, d))): shutil.copyfile(os.path.join(WORK, d, f), os.path.join(BLD, d, f))
for f in ('export.json', 'attempts.json', 'check.json'): shutil.copyfile(os.path.join(WORK, 'data', f), os.path.join(BLD, 'data', f))
srcs = sorted(f for f in os.listdir(SRC) if f.endswith('.py'))
for f in srcs: shutil.copyfile(os.path.join(SRC, f), os.path.join(BLD, 'source', f))
CHK, bind, white, pieces, tr = run(BLD); assert all(c['passed'] for c in CHK); AT = jl(os.path.join(BLD, 'data', 'attempts.json')); a1, a2 = AT['attempt1_candidateOnly'], AT['attempt2_withReuseSuggestion']
fbx_index = [{'piece': k, 'fbx': ('fbx/%s.fbx' % k) if k in PL.UV_RESCALE else (PL.WIN if k == 'SM_W04_Hub_Terminal' else PL.W04) + '/fbx/%s.fbx' % k, 'sha256': sha(os.path.join(BLD, 'fbx', k + '.fbx')) if k in PL.UV_RESCALE else sha(gp((PL.WIN if k == 'SM_W04_Hub_Terminal' else PL.W04) + '/fbx/%s.fbx' % k)),
              'status': 'UV0 rescaled, re-exported' if k in PL.UV_RESCALE else ('window candidate (candidate-window-p1), unchanged here' if k == 'SM_W04_Hub_Terminal' else 'frozen, unchanged'), 'rollback': PL.W04 + '/fbx/%s.fbx' % k} for k in white]
mip = 4.0 / 3; mem = lambda n, bpt: round(n * n * bpt * mip / 2 ** 20, 2)
jd({'schema': 'w04-material-p1-bindings/1', 'rule': 'slot names and order are the frozen ones; a slot name is bound per piece because the frozen names repeat across the sites. tint multiplies BaseColor (sRGB values), roughnessScale scales ORM.G, metallic replaces ORM.B, normal maps are DirectX.',
    'textureSets': {'industrial': PL.IND, 'rock': PL.ROCK}, 'instances': PL.INSTANCES, 'parentSuggestion': 'one opaque parent with BaseColor x Tint, Normal, ORM and three scalars; engineering-owned', 'bindings': bind, 'fbxIndex': fbx_index,
    'keptAsTheyAre': {'SM_W04_ApproachBuoy': 'beacon buoy: frozen file and its grey slots (contract)', 'reusedWorld02Units': 'all 16 units keep their files and installed materials'},
    'compatibilitySuggestion': {'what': 'not part of the candidate; no WORLD-02 file changes. Their UV0 is the same 4 m box projection, so the industrial set fits as it is.', 'perSite': {'MI_AGP006_HullPanel': 'the site paint instance (HubPaint / MineSteel / RelayFaded)', 'MI_AGP006_StructureDark': 'MI_W04P1_Frame'}, 'otherSlots': 'keep the installed material',
                                'glass': 'window slots of reused units: keep; for the station band MI_W04P1_DarkPanel is opaque (base 0.10, 0.17, 0.27, roughness about 0.25); a translucent version, sorting and brightness are engineering-owned'},
    'budgetDifference': {'newTextureFiles': 6, 'newPrivateInstances': 6, 'newSlots': 0, 'newTriangles': 0, 'greySlotsReplaced': 'the five flat grey instances of the P0 greybox are no longer needed on the 28 pieces (the buoy keeps two)',
                         'estimatedMemoryMiBWithMips': {'industrial 2048: BC as DXT1, N as BC5, ORM as DXT1': mem(2048, 0.5) + mem(2048, 1.0) + mem(2048, 0.5), 'rock 1024: same formats': mem(1024, 0.5) + mem(1024, 1.0) + mem(1024, 0.5), 'note': 'an estimate from texel counts; the real figure depends on the import settings'},
                         'sharing': 'five of the six instances share the industrial set; the rock set is used by MI_W04P1_MineRock only (three rock pieces and the boulder)'}}, os.path.join(BLD, 'data', 'bindings.json'))
pct = lambda a, s: '%s%% / %s%%' % (a[s]['changedOver12Pct'], a[s]['changedOver30Pct'])
readme = f"""# ART-WORLD-04 外缘矿带三地点第一版环境材质 candidate-material-p1（MAIN429）

给 WORLD-04 的 28 个作者新件配第一版材质：两套贴图、六个私有材质实例、逐件逐槽绑定。几何、轮廓、轴心、槽名和槽序、装配都没有动。

## 先说限制

- **只在采掘点上证明了明显改善。** 只换这 28 件时，进近画面里变化超过 12/255 和 30/255 的物体像素占比：采掘点 {pct(a1, 'belt_mine')}，补给站 {pct(a1, 'outer_hub')}，中继站 {pct(a1, 'silent_relay')}。补给站和中继站的大体块是复用的 WORLD-02 模块，契约规定它们保持原材质，所以这两处变化有限。
- **3 张「后」图里含一条兼容建议，不只是候选本身。** 复用模块的 UV0 与新工业贴图同为 4 米方盒投影，可以直接用；建议工程把它们的 `HullPanel` 和 `StructureDark` 两个槽按地点绑到同一组实例，其余槽保持现装材质。预览图按这条建议显示，对应数字是：采掘点 {pct(a2, 'belt_mine')}，补给站 {pct(a2, 'outer_hub')}，中继站 {pct(a2, 'silent_relay')}。不采纳的话，观感以第一条的数字为准。没有任何 WORLD-02 文件被改。
- **两次尝试已用完**（契约上限）：第一次是只换 28 件，第二次是同一套材质加上面的兼容建议。没有继续微调。
- **没有进引擎。** 6 张图是作者 CPU 预览（3 张「前」直接引用冻结包里的原图，3 张「后」同机位同光照新渲），不是 Unreal 实拍。标记保持 false。
- **远处细线的抗锯齿没有验证。** 工业贴图有 2 米 × 1 米的板缝，缩小统计显示对比只降不升，但预览里仍能看到细格；实机的 mip 和抗锯齿表现要工程看。
- 补给站和中继站靠色值和明暗区分（冷白对褪色暖灰），没有做剥落、破口内外差异的专门贴图——那需要第三套图或遮罩，超出本轮预算。
- 玻璃：只给了不透明深色实例和参数建议；透明材质、排序和现场亮度归工程。没有加文字、读数或闪灯。

## 内容

- **贴图 6 张**：工业表面 2048（BaseColor / DirectX 法线 / ORM），中性灰漆面板，供实例染色；岩面 1024 同三张，低频块状，不是裂纹网。金属度通道为空，由实例给值。
- **实例 6 个**（参数见 `data/bindings.json`）：
  - `MI_W04P1_HubPaint` 冷白漆面——补给站。
  - `MI_W04P1_MineSteel` 赭色机械漆——采掘设施。
  - `MI_W04P1_RelayFaded` 褪色发粉的旧漆——废弃中继。
  - `MI_W04P1_Frame` 深色框架、支腿和三处的平台甲板。
  - `MI_W04P1_DarkPanel` 光滑深蓝——补给站窗带和灯面、中继站阵列板和核心。
  - `MI_W04P1_MineRock` 哑光褐灰岩面。
- **改了 UV0 的 FBX 4 个**：三块岩体和碎石，UV0 整体除以 8（4 米 → 32 米一个 UV 单位），切线随之重算；顶点、多边形、槽位与冻结件逐项相同；逐角点法线相差不超过 0.04°（经 Blender 导入器 16 位编码往返）。
- **其余 24 件不重交**，按路径和 SHA 引用；航站楼的几何基底是观察窗候选，SHA `{sha(gp(PL.WIN + '/fbx/SM_W04_Hub_Terminal.fbx'))}`。航标浮标和 16 种复用模块保持原样。

## 检查

只读检查 {REP['passed']}/{REP['total']}（`data/check.json`）：白名单 28 件与基底 SHA；4 个重导出件只有 UV0 和切线不同；6 张贴图尺寸、可平铺、金属度为空、缩小后对比不升；每件每槽恰有一个实例、总数不超过 6；6 张图齐全。

没有检查的：引擎导入与压缩、游戏内抗锯齿和 mip、游戏灯光下的观感。

## 备用项（同包）

`data/bindings.json`：逐件逐槽绑定、替换与回退索引（`fbxIndex`）、哪些保持原材质、兼容建议、贴图共享与占用估算。旧模块表没有重做。

## 文件

- `fbx/`（4 个）、`textures/`（6 张 + `textures.json`）、`frames/`（3 张「后」图；「前」图路径在 `data/export.json`）。
- `data/bindings.json`、`check.json`、`attempts.json`、`export.json`。
- `source/`：生成脚本。重跑检查：`python source/w07_finish.py <游戏根目录> <本包目录> check`（会重写 `data/check.json`）。
"""
open(os.path.join(BLD, 'README.md'), 'w', encoding='utf-8', newline='\n').write(readme)
jd({'package': 'ART-WORLD-04-outer-belt-v1/candidate-material-p1', 'task': 'MAIN429 first environment materials', 'contract': {'path': CONP, 'sha256': sha(gp(CONP))}, 'prerequisite': {'windowCandidate': PL.WIN + '/SHA256SUMS.txt', 'sha256': sha(gp(PL.WIN + '/SHA256SUMS.txt'))},
    'base': {'path': PL.W04 + '/SHA256SUMS.txt', 'sha256': sha(gp(PL.W04 + '/SHA256SUMS.txt'))}, 'reexportedFbx': {f: sha(os.path.join(BLD, 'fbx', f)) for f in sorted(os.listdir(os.path.join(BLD, 'fbx')))}, 'textures': {k: v['size'] for k, v in tr.items()}, 'instances': sorted(PL.INSTANCES),
    'attempts': {'used': 2, 'allowed': B['attemptsPerProblemMax'], 'results': AT}, 'checks': '%d/%d' % (REP['passed'], REP['total']), 'source': {f: sha(os.path.join(BLD, 'source', f)) for f in srcs}, 'cpuOnly': True, 'unrealVerified': False, 'gpuVerified': False, 'installed': False}, os.path.join(BLD, 'manifest.json'))
files = sorted(os.path.relpath(os.path.join(d, f), BLD).replace(os.sep, '/') for d, _, fs in os.walk(BLD) for f in fs)
open(os.path.join(BLD, 'FILELIST.txt'), 'w', encoding='utf-8', newline='\n').write('\n'.join(files + ['FILELIST.txt', 'SHA256SUMS.txt']) + '\n'); files = sorted(files + ['FILELIST.txt'])
open(os.path.join(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(BLD, f.replace('/', os.sep))), f) for f in files))
os.rename(BLD, PKG); print('W07_PACKAGE_OK', len(files) + 1, 'files; SHA256SUMS', sha(os.path.join(PKG, 'SHA256SUMS.txt')))
