# ART-WORLD-05 candidate-material-p1 (Claude, MAIN430): read-only check and packaging (numpy / PIL, no Blender).
#   check    never writes into the folder it checks: the report is printed, and saved only when a path is given
#   package  builds <package>.building, checks it, renames; refuses to overwrite
# Usage: python w08_finish.py <游戏 root> <folder with fbx/ textures/ signs/ frames/ data/> check [report.json]
#        python w08_finish.py <游戏 root> <work dir> package <package dir>
import sys, os, json, hashlib, shutil
import numpy as np
from PIL import Image
G, ROOT0, MODE = sys.argv[1:4]; SRC = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import fbx_raw, w08_plan as PL
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def gp(rel): return os.path.join(G, rel.replace('/', os.sep))
def jl(p): return json.load(open(p, encoding='utf-8'))
def jd(o, p): json.dump(o, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
CONP = 'Starship-Unreal-Lab/Docs/ArtContracts/ART-WORLD-05-interior-material-main430.json'; CON = jl(gp(CONP)); A5 = jl(gp(PL.W05 + '/data/assembly.json')); MK = jl(gp(PL.W05 + '/data/markers.json')); B = CON['budget']
def geo(path):
    top = fbx_raw.parse_fbx(path); objs = fbx_raw.find(top, 'Objects')[0][2]; g = fbx_raw.find(objs, 'Geometry')[0]; L = lambda kind: fbx_raw.find(g[2], kind); f = lambda n, k: fbx_raw.find(n[2], k)[0][1][0]; uvs = L('LayerElementUV'); uv = uvs[0]; nm = L('LayerElementNormal')[0]
    pi = np.array(f(g, 'PolygonVertexIndex')); vi = np.where(pi < 0, -pi - 1, pi); N = np.array(f(nm, 'Normals')).reshape(-1, 3); ix = fbx_raw.find(nm[2], 'NormalsIndex'); N = N[np.array(ix[0][1][0])] if ix else N; N = N[vi] if f(nm, 'MappingInformationType') == b'ByVertice' else N
    return {'V': np.array(f(g, 'Vertices')).reshape(-1, 3), 'I': pi, 'vi': vi, 'UV': np.array(f(uv, 'UV')).reshape(-1, 2)[np.array(f(uv, 'UVIndex'))], 'uvLayers': len(uvs), 'N': N, 'mats': [m[1][1].split(b'\x00')[0].decode() for m in fbx_raw.find(objs, 'Material')],
            'matIdx': np.array(f(L('LayerElementMaterial')[0], 'Materials')), 'lcl': fbx_raw.props70(fbx_raw.find(objs, 'Model')[0]).get('Lcl Rotation'), 'usf': fbx_raw.props70(fbx_raw.find(top, 'GlobalSettings')[0])['UnitScaleFactor'], 'tangents': len(L('LayerElementTangent'))}
def run(ROOT):
    CHK = []
    def chk(name, ok, detail): CHK.append({'check': name, 'passed': bool(ok), 'detail': detail}); print('  %s %s | %s' % ('ok  ' if ok else 'FAIL', name, json.dumps(detail, ensure_ascii=False)[:300]), flush=True)
    pieces = {p['piece']: p for p in A5['pieces']}; white = sorted(k for k in pieces if k != PL.FROZEN_PIECE); dep = {k: sha(gp(PL.IND_SET[k])) for k in ('bc', 'n', 'orm')}
    chk('contract and bases: the 16 whitelisted pieces, the pane left out, the frozen interior, the window FBX and the texture dependency named by SHA', sha(gp(CONP)) == 'b864579a73fd48de7b4574fd8be7d717a37a5684d74a2a23cacc377abc488703' and white == sorted(CON['meshWhitelist']) and sha(gp(PL.W05 + '/SHA256SUMS.txt')) == CON['source']['sha256sums']
        and sha(gp(PL.WIN + '/fbx/SM_W04_Hub_Terminal.fbx')) == CON['source']['windowFbxSHA256'] and sha(gp(PL.W04M + '/SHA256SUMS.txt')) == CON['source']['optionalTextureCandidateSHA256SUMS'],
        {'pieces': len(white), 'frozenPiece': PL.FROZEN_PIECE, 'dependency': {'package': PL.W04M, 'sha256sums': CON['source']['optionalTextureCandidateSHA256SUMS'], 'textures': dep, 'status': 'author candidate, not accepted; replaceable'}})
    fb = sorted(os.listdir(os.path.join(ROOT, 'fbx'))); res = {}; piv = {k: next(e['locationUeCm'] for e in A5['instances'] if e['piece'] == k) for k in pieces}
    for f in fb:
        k = f[:-4]; a, b = geo(gp(PL.W05 + '/fbx/' + f)), geo(os.path.join(ROOT, 'fbx', f)); c = b['V'][b['vi']]; r = {'vertices': bool(np.array_equal(a['V'], b['V'])), 'polygons': bool(np.array_equal(a['I'], b['I'])), 'slots': a['mats'] == b['mats'] == pieces[k]['slots'], 'slotPerFace': bool(np.array_equal(a['matIdx'], b['matIdx'])),
             'node': a['lcl'] == b['lcl'] and a['usf'] == b['usf'], 'normalsMaxAngleDeg': round(float(np.degrees(np.arccos(np.clip((a['N'] * b['N']).sum(1), -1, 1))).max()), 4), 'uvLayers': [a['uvLayers'], b['uvLayers']], 'tangentLayers': b['tangents'], 'triangles': int(len(b['I']) // 3)}
        if 'Floor' in k: want = np.stack([0.5 + (c[:, 1] + piv[k][0]) / PL.FLOOR_SET['cmPerUvUnit'], (c[:, 0] + piv[k][1]) / PL.FLOOR_SET['cmPerUvUnit']], 1); r['uv0MaxErrorAgainstTheRule'] = float(np.abs(b['UV'] - want).max())
        else:
            ai = b['mats'].index(PL.ACC); tri = np.repeat(b['matIdx'], 3) == ai; onf = (np.abs(c[:, 0] - c[tri][:, 0].min()) < 1e-3).reshape(-1, 3).all(1); fr = tri & np.repeat(onf, 3); u = b['UV'][fr]; r['uv0MaxErrorAgainstTheRule'] = float(np.abs(u - np.stack([(58 - c[fr][:, 1]) / 116, 1 - ((18 - c[fr][:, 2]) / 36) / 3], 1)).max())
            r['frontFaceUv'] = [[round(float(x), 4) for x in u.min(0)], [round(float(x), 4) for x in u.max(0)]]; r['otherSlotUvUnchanged'] = bool(np.array_equal(a['UV'][~tri], b['UV'][~tri]))
        res[k] = r
    okf = fb == sorted(k + '.fbx' for k in PL.UV_CHANGED) and all(v['vertices'] and v['polygons'] and v['slots'] and v['slotPerFace'] and v['node'] and v['normalsMaxAngleDeg'] < 0.1 and v['uv0MaxErrorAgainstTheRule'] < 1e-5 and v['uvLayers'] == [1, 1] and v['tangentLayers'] >= 1 and v.get('otherSlotUvUnchanged', True) for v in res.values())
    chk('re-exported pieces: only UV0 (and the tangents that follow it) differ from the frozen FBX; UV0 follows the stated rule; vertices, polygons, slots and node are equal, corner normals within 0.1 degree', okf, res)
    T = jl(os.path.join(ROOT, 'textures', 'textures.json')); tx = sorted(f for f in os.listdir(os.path.join(ROOT, 'textures')) if f.endswith('.png')); tr = {}
    for f in tx: a = np.asarray(Image.open(os.path.join(ROOT, 'textures', f)).convert('RGB')); tr[f] = {'size': list(a.shape[:2]), 'wrapStepRatio': T['textures'][f]['wrapStepRatio'], 'metallicMax': int(a[..., 2].max()) if f.endswith('ORM.png') else None, 'shaOk': sha(os.path.join(ROOT, 'textures', f)) == T['textures'][f]['sha256']}
    surf = [f for f in tx if 'Sign' not in f]; okt = len(surf) == 3 and len(tx) == 4 and all(tr[f]['size'] == [1024, 1024] and tr[f]['wrapStepRatio'] <= 1.05 and tr[f]['shaOk'] and tr[f]['metallicMax'] in (None, 0) for f in surf) and tr['T_W05_SignAtlas.png']['size'] == [512, 512]
    chk('textures: one new 1024 surface set (three maps, tileable, metallic channel empty) and one 512 sign atlas', okt, tr)
    bind = []; used = set()
    for k in white:
        for sl in pieces[k]['slots']: i = PL.bind(k, sl); used.add(i); bind.append({'piece': k, 'slot': sl, 'instance': i})
    surfI = sorted(used & set(PL.INSTANCES)); signI = sorted(used & set(PL.SIGN_INSTANCE))
    chk('bindings: every slot of the 16 pieces has one instance; at most four surface instances and one sign instance; the pane keeps its slot', used <= set(PL.INSTANCES) | set(PL.SIGN_INSTANCE) and len(surfI) <= B['privateSurfaceInstancesMax'] and len(signI) <= B['privateSignInstancesMax'], {'bindings': len(bind), 'surfaceInstances': surfI, 'signInstances': signI})
    blades = [e for e in A5['instances'] if e['piece'] == 'SM_W05_SignBlade']; gid = {g['instanceWhat']: g['id'] for g in MK['guidance']}; rows = T['signRows']; per = PL.SIGN_INSTANCE['MI_W05P1_Sign']['perInstance']; svg = open(os.path.join(ROOT, 'signs', 'W05_signs.svg'), encoding='utf-8').read()
    oks = len(blades) == 3 and sorted(gid[e['what']] for e in blades) == sorted(rows) == sorted(per) and [rows[k]['label'] for k in PL.SIGN_ATLAS['rows']] == CON['backup']['labels'] and all(l in svg for l in CON['backup']['labels']) and [k for k in rows if rows[k]['arrow']] == ['exit'] and sha(gp(PL.FONT)) is not None
    chk('guidance: the three existing blades, one atlas row each, labels as the contract, an arrow on the exit blade only, editable SVG present', oks, {'blades': [{'instance': e['id'], 'row': gid[e['what']], 'label': rows[gid[e['what']]]['label'], 'vOffset': round(per[gid[e['what']]]['vOffset'], 4)} for e in blades], 'font': PL.FONT})
    EX = jl(os.path.join(ROOT, 'data', 'export.json')); fr = EX['frames']
    chk('frames: three before / after pairs at 1280 x 720', len(fr) == 3 <= B['previewPairsMax'] and all(Image.open(os.path.join(ROOT, f[t].replace('/', os.sep))).size == (1280, 720) for f in fr for t in ('before', 'after')), {'views': [f['view'] for f in fr]})
    return CHK, bind, white, pieces, tr, dep
if MODE == 'check':
    CHK = run(ROOT0)[0]; p = sum(c['passed'] for c in CHK); rep = {'task': 'ART-WORLD-05 candidate-material-p1 (MAIN430)', 'passed': p, 'total': len(CHK), 'checks': CHK, 'method': 'read-only, numpy / PIL; raw FBX read; nothing is written into the checked folder', 'notChecked': ['engine import and compression', 'the look under the game lights', 'glass', 'walking, collision, services']}
    if len(sys.argv) > 4: assert not os.path.abspath(sys.argv[4]).lower().startswith(os.path.abspath(ROOT0).lower() + os.sep), 'the report must be written outside the checked folder'; jd(rep, sys.argv[4])
    print('W08_CHECK %d/%d' % (p, len(CHK))); sys.exit(0 if p == len(CHK) else 1)
PKG = sys.argv[4]; assert os.path.normcase(os.path.abspath(PKG)) == os.path.normcase(os.path.abspath(gp(CON['output']))) and not os.path.exists(PKG); BLD = PKG + '.building'; assert not os.path.exists(BLD)
req = open(gp('Starship-Unreal-Lab/Docs/ArtRequests.md'), encoding='utf-8').read(); top = req[req.index('## MAIN'):req.index('## MAIN', req.index('## MAIN') + 1)]; assert 'MAIN430' in top or 'interior-material-main430' in top, 'the top MAIN section changed: read it again\n' + top[:200]
for d in ('fbx', 'textures', 'signs', 'frames', 'data', 'source', 'handover'): os.makedirs(os.path.join(BLD, d))
for d in ('fbx', 'textures', 'signs', 'frames'):
    for f in sorted(os.listdir(os.path.join(ROOT0, d))): shutil.copyfile(os.path.join(ROOT0, d, f), os.path.join(BLD, d, f))
shutil.copyfile(os.path.join(ROOT0, 'data', 'export.json'), os.path.join(BLD, 'data', 'export.json')); srcs = sorted(f for f in os.listdir(SRC) if f.endswith('.py'))
for f in srcs: shutil.copyfile(os.path.join(SRC, f), os.path.join(BLD, 'source', f))
CHK, bind, white, pieces, tr, dep = run(BLD); assert all(c['passed'] for c in CHK); p = len(CHK); jd({'task': 'ART-WORLD-05 candidate-material-p1 (MAIN430)', 'passed': p, 'total': p, 'checks': CHK, 'method': 'read-only, numpy / PIL; raw FBX read', 'notChecked': ['engine import and compression', 'the look under the game lights', 'glass', 'walking, collision, services']}, os.path.join(BLD, 'data', 'check.json'))
W4 = jl(gp(PL.W04M + '/data/bindings.json')); A4 = jl(gp(PL.W04 + '/data/assembly.json'))['sites']; reused = {s: sorted({e['unit'] for e in v['reuse']}) for s, v in A4.items()}
note = f"""# 交接说明：ART-WORLD-04 candidate-material-p1（不改该冻结包）

该包（SHA256SUMS `{sha(gp(PL.W04M + '/SHA256SUMS.txt'))}`）保持冻结，本说明只放在这里，不重渲、不重包。它是作者候选，没有通过原生、GPU 或正式安装验收。

## 1. 三张「后」图里多了什么

`frames/W04P1_*_arrival_after.png` 三张图除了 28 个作者新件的材质，还把**未获批准的兼容建议**一并显示了：

- 所有复用的 WORLD-02 模块，`MI_AGP006_HullPanel` 槽被换成了该地点的漆面实例（补给站 HubPaint、采掘点 MineSteel、中继站 RelayFaded）。
- 所有复用的 WORLD-02 模块，`MI_AGP006_StructureDark` 槽被换成了 `MI_W04P1_Frame`。
- 这些模块的其它槽在图里仍是平灰色。

涉及的复用模块：

- 北辰补给站：{', '.join(reused['outer_hub'])}
- 砾环采掘点：{', '.join(reused['belt_mine'])}
- 寂静中继站：{', '.join(reused['silent_relay'])}

因此：

- 这三张图**不能**当作「只改 28 件」的前后对照。只改 28 件的那次试做没有随包交图，只留了数字（该包 `data/attempts.json` 的 `attempt1_candidateOnly`）。
- 包内的像素变化比例只说明画面变了多少，不等于审美上的改善。
- 是否对复用模块做局部实例覆盖由工程决定；不得修改 WORLD-02 的公共材质。没有任何 WORLD-02 文件被该包改动。

## 2. 复检办法（不写入冻结包）

该包 README 把 `python source/w07_finish.py <游戏根目录> <包目录> check` 写成了只读，这是错的：它会重写 `<包目录>/data/check.json`（内容相同，但仍是写入）。请不要在冻结包里运行它。

改用本包附带的：

```
python source/w04_material_recheck.py <游戏根目录> [包外的报告路径.json]
```

它把冻结包复制到仓库外的临时目录，先按 SHA256SUMS 核对副本，再在副本上跑检查，打印结果，可选把报告写到你指定的包外路径，最后删除副本。冻结包全程只读；脚本拒绝把报告写进冻结包。作者已这样运行过一次，结果 5/5、清单无不符。

## 3. 观察窗

`candidate-window-p1` 没有新的作者返修：首版接受看见泊位主体，门框挡住船尾边缘，不再扩窗。
"""
open(os.path.join(BLD, 'handover', 'WORLD04-material-note.md'), 'w', encoding='utf-8', newline='\n').write(note)
mip = 4.0 / 3; mem = lambda n, bpt: round(n * n * bpt * mip / 2 ** 20, 2); ui = [{'piece': k, 'fbx': ('fbx/%s.fbx' % k) if k in PL.UV_CHANGED else PL.W05 + '/fbx/%s.fbx' % k, 'sha256': sha(os.path.join(BLD, 'fbx', k + '.fbx')) if k in PL.UV_CHANGED else sha(gp(PL.W05 + '/fbx/%s.fbx' % k)),
     'status': 'UV0 changed, re-exported' if k in PL.UV_CHANGED else 'frozen, unchanged (UV0 kept: 4 m box projection)', 'rollback': PL.W05 + '/fbx/%s.fbx' % k} for k in white]
jd({'schema': 'w05-material-p1-bindings/1', 'rule': 'slot names and order are the frozen ones; one instance per slot of a piece. tintSrgb multiplies BaseColor and is given as sRGB values without unit; roughnessScale scales ORM.G; metallic (0..1) replaces ORM.B; normal maps are DirectX. No baked shadow, exposure or light.',
    'textureSets': {'floor (new, this package)': PL.FLOOR_SET, 'industrial (dependency)': dict(PL.IND_SET, sha256=dep, status='from the ART-WORLD-04 author candidate d658de70...: not accepted by engineering; replace freely by any tileable painted-panel set at 4 m per UV unit')}, 'surfaceInstances': PL.INSTANCES, 'signInstance': PL.SIGN_INSTANCE, 'signAtlas': PL.SIGN_ATLAS,
    'bindings': bind, 'fbxIndex': ui, 'keptAsItIs': {PL.FROZEN_PIECE: 'frozen file and its slot; a translucent material, sorting and brightness are engineering-owned'},
    'guidance': [{'instance': e['id'], 'guidanceId': {g['instanceWhat']: g['id'] for g in MK['guidance']}[e['what']], 'locationUeCm': e['locationUeCm']} for e in A5['instances'] if e['piece'] == 'SM_W05_SignBlade'],
    'budgetDifference': {'newSurfaceTextures': 3, 'newSignAtlas': 1, 'privateSurfaceInstances': 4, 'privateSignInstances': 1, 'newSlots': 0, 'newTriangles': 0,
                         'estimatedMemoryMiBWithMips': {'floor 1024: BC as DXT1, N as BC5, ORM as DXT1': round(mem(1024, 0.5) * 2 + mem(1024, 1.0), 2), 'sign atlas 512 as DXT1': mem(512, 0.5), 'industrial 2048 (shared with the outer sites if that candidate is adopted)': round(mem(2048, 0.5) * 2 + mem(2048, 1.0), 2), 'note': 'an estimate from texel counts'},
                         'sharing': 'three of the four surface instances use the industrial dependency; the floor set is used by MI_W05P1_Floor only'}}, os.path.join(BLD, 'data', 'bindings.json'))
readme = f"""# ART-WORLD-05 北辰站内首版材质 candidate-material-p1（MAIN430）

在已交的一层灰盒上做的首版材质样段：入口、气闸、通廊、服务大厅、观察角；同包附三处短导向和 WORLD-04 材质包的交接说明。布局、顶点、拓扑、轴心、门洞、碰撞建议、挂点和槽都没有动。

## 先说限制

- **没有进引擎。** 3 组前后图是作者 CPU 预览（同机位、同一组作者灯、同色彩变换，什么都没隐藏），不是 Unreal 实拍；真实灯光下的观感没有验证。标记保持 false。
- **墙面、结构和柜台依赖一个未验收的候选。** 这三个实例用的是 WORLD-04 材质候选（`d658de70…`）里的工业贴图，工程还没有验收它；可以换成任何 4 米一个 UV 单位的可平铺漆面板贴图，绑定不用改。三张图的 SHA 写在 `data/bindings.json`。
- **室内用了 2 m × 1 m 的板缝。** 我的判断是可以接受：缝很浅，墙高 3–4.5 米上只有 3–4 道横缝，大面仍然安静；但近距离是否嫌密要看实机。
- **地面一个纹素是 2 厘米。** 地板是两块整板、不能加几何，所以用一张 20.48 米见方的图铺开，才能把行走磨损带落在真实主路上；代价是贴近看偏糊。
- **磨损只在地面主路上。** 柜台前沿、门槛、长凳没有各自的接触磨损——那需要给它们单独的贴图区域或遮罩，一套 1K 图装不下。
- **玻璃没有碰。** `SM_W05_Pane_View` 保持原文件和原槽，前后图里都是原来的不透明占位色。
- 只做了一次尝试（契约允许两次）。导向牌自身不发光。

## 材质层次

| 实例 | 用在哪 | 读法 |
| --- | --- | --- |
| `MI_W05P1_Floor` | 两块地板 | 深色防滑地砖（128 cm 一块），主路上一条 2.4 米宽、略亮略光滑的行走带，从停机坪边缘一直到柜台 |
| `MI_W05P1_WallPanel` | 墙、天花、补给间 | 安静的暖白漆面板 |
| `MI_W05P1_Structure` | 门框、饰条、门槛、门扇、柜台台面、长凳 | 深色结构 |
| `MI_W05P1_Service` | 柜台正面、柜台后背板、门扇色带、地面中线短划 | 全站唯一的服务色（青灰） |
| `MI_W05P1_Sign` | 三块导向牌 | 见下 |

参数（染色为 sRGB 数值、无单位；粗糙度为倍率；金属度 0–1）和逐件逐槽绑定在 `data/bindings.json`。

## 改了什么文件

- 新贴图 4 张：`T_W05_Floor_BC / N / ORM`（1024，可平铺，金属度通道为空）和 `T_W05_SignAtlas`（512）。
- 重导出 3 个 FBX，只有 UV0 和随之重算的切线不同：两块地板（平面投影，行走带对准 X = 0）和导向牌（牌面映射到图集最上一行）。顶点、多边形、槽位、节点与冻结件相同，逐角点法线相差不超过 0.04°（导入器编码往返）。
- 其余 13 件不重交，按路径和 SHA 引用，UV0 保持原来的 4 米方盒投影。

## 导向牌（备用项）

沿用原有三块牌的位置、尺寸和朝向。一张 512 图集分三行，同一个标牌实例，每块牌用一个 V 偏移选行：

| 牌 | 标签 | 图形 | V 偏移 |
| --- | --- | --- | --- |
| 通廊口上方（朝大厅） | 回船 | 向下箭头：从这块牌下面的门洞走，就是回泊位的路 | 0 |
| 柜台上方（朝入口） | 服务 | 柜台 | 1/3 |
| 补给窗上方（朝大厅） | 补给 | 货箱 | 2/3 |

只有「回船」带箭头；另外两块牌标的就是它们所在的位置，不指方向。没有按键、价目、规则或英文。可编辑源是 `signs/W05_signs.svg`，字体用仓库自带的 Noto Sans SC。

## 检查

只读检查 {p}/{p}（`data/check.json`）：16 件白名单与各基底 SHA；3 个重导出件只有 UV0 和切线不同且 UV0 符合所写规则；贴图尺寸、可平铺、金属度为空；每件每槽恰有一个实例，表面实例 4 个、标牌实例 1 个；三块牌各对应一行、标签与契约一致；3 组前后图齐全。

重跑（不会写入本包）：`python source/w08_finish.py <游戏根目录> <本包目录> check [包外的报告路径.json]`

没有检查的：引擎导入与压缩、游戏灯光下的观感、玻璃、步行、碰撞、服务。

## 交接说明

`handover/WORLD04-material-note.md`：WORLD-04 材质包的三张「后」图里混入了哪些未批准的复用件换材质建议，以及不写入冻结包的复检办法（`source/w04_material_recheck.py`）。

## 文件

- `fbx/`（3 个）、`textures/`（4 张 + `textures.json`）、`signs/W05_signs.svg`、`frames/`（3 组前后图，机位和灯在 `data/export.json`）。
- `data/bindings.json`（绑定、替换与回退索引、占用估算）、`check.json`、`export.json`。
- `handover/`、`source/`。
"""
open(os.path.join(BLD, 'README.md'), 'w', encoding='utf-8', newline='\n').write(readme)
jd({'package': 'ART-WORLD-05-station-interior-v1/candidate-material-p1', 'task': 'MAIN430 interior first materials + three guidance blades', 'contract': {'path': CONP, 'sha256': sha(gp(CONP))}, 'base': {'path': PL.W05 + '/SHA256SUMS.txt', 'sha256': sha(gp(PL.W05 + '/SHA256SUMS.txt'))},
    'dependency': {'path': PL.W04M + '/SHA256SUMS.txt', 'sha256': sha(gp(PL.W04M + '/SHA256SUMS.txt')), 'status': 'author candidate, not accepted; replaceable'}, 'reexportedFbx': {f: sha(os.path.join(BLD, 'fbx', f)) for f in sorted(os.listdir(os.path.join(BLD, 'fbx')))}, 'textures': {k: v['size'] for k, v in tr.items()},
    'attempts': {'used': 1, 'allowed': B['attemptsPerProblemMax']}, 'checks': '%d/%d' % (p, p), 'source': {f: sha(os.path.join(BLD, 'source', f)) for f in srcs}, 'cpuOnly': True, 'unrealVerified': False, 'gpuVerified': False, 'installed': False}, os.path.join(BLD, 'manifest.json'))
files = sorted(os.path.relpath(os.path.join(d, f), BLD).replace(os.sep, '/') for d, _, fs in os.walk(BLD) for f in fs)
open(os.path.join(BLD, 'FILELIST.txt'), 'w', encoding='utf-8', newline='\n').write('\n'.join(files + ['FILELIST.txt', 'SHA256SUMS.txt']) + '\n'); files = sorted(files + ['FILELIST.txt'])
open(os.path.join(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(BLD, f.replace('/', os.sep))), f) for f in files))
os.rename(BLD, PKG); print('W08_PACKAGE_OK', len(files) + 1, 'files; SHA256SUMS', sha(os.path.join(PKG, 'SHA256SUMS.txt')))
