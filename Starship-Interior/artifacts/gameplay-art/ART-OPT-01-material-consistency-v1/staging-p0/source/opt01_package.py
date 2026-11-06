# ART-OPT-01 (Claude): freezes work/ into staging-p0 (refuses to overwrite). Checks first: ArtRequests top still asks for OPT-01 (MAIN372 /
# MAIN371 Claude notes), the backlog's OPT-01 section, copy rules unchanged; every source the stills were built from is read and its SHA recorded;
# the Unreal assets of the console (4 MIs, M_Industrial, 5 meshes) are only read and must still match the SHAs found before work (prefixes from
# the locate pass); the stills, masks, stats and board exist and the measured result holds (shell / screen rim unchanged, frame darker, nothing
# outside the console moved). Ships: notes, variants (slot -> parameters), source, renders, data, board, inputs.json, SHA256SUMS.
# Usage: python opt01_package.py <游戏 root>
import sys, os, json, shutil, hashlib
ROOT = sys.argv[1]
G = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'gameplay-art', 'ART-OPT-01-material-consistency-v1'); SRC, W, OUT = os.path.join(G, 'source'), os.path.join(G, 'work'), os.path.join(G, 'staging-p0')
L = os.path.join(ROOT, 'Starship-Unreal-Lab'); I = os.path.join(ROOT, 'Starship-Interior')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
assert not os.path.exists(OUT), 'staging-p0 exists (frozen)'
AR = os.path.join(L, 'Docs', 'ArtRequests.md'); art = open(AR, encoding='utf-8').read(); heads = [l for l in art.splitlines() if l.startswith('## ')]
assert heads[0].startswith('## MAIN373') and heads[1].startswith('## MAIN372') and heads[2].startswith('## MAIN371'), heads[:3]
n3 = art[art.index(heads[0]):art.index(heads[1])]; n1 = art[art.index(heads[2]):art.index(heads[3])]
assert '继续清单OPT-01诊断台材质一组候选三机位，不改网格/UV/屏幕/灯光/碰撞，不做长片' in n3, 'MAIN373 note changed: read it first'
RV = json.load(open(os.path.join(L, 'Docs', 'ArtContracts', 'ART-UI-11-session-main372-review.json'), encoding='utf-8'))
assert RV['claude']['nextItem'] == 'OPT-01' and '正面/斜侧/工作距离三机位' in RV['claude']['then'], 'MAIN372 receipt OPT-01 scope changed'
for w in ('先定位原可编辑源和材质槽', '区分涂装、深色边框和必要裸露金属，减少塑料感但不全体压黑', '保持网格/UV/屏幕/灯光/碰撞，不新增解释文字、不换整船颜色', '候选保留未验证标记，记录清单编号、源码/冻结资源SHA与具体收益'):
    assert w in n1, ('MAIN371 ask changed: read it first', w)
BL = os.path.join(L, 'Docs', '美术资源与优化清单.md'); bl = open(BL, encoding='utf-8').read()
assert '| 9 · OPT-01 统一表面质感' in bl and 'ART-OPT-01-material-consistency-v1' in bl and '不得仅把整件压黑' in bl, 'backlog OPT-01 changed: read it first'
RULES = os.path.join(L, 'Docs', '文案评审', '玩家界面文案必读.md'); assert sha(RULES).startswith('9b9e7d27'), 'copy rules changed'
SOURCES = {'batch_013.fbx': os.path.join(L, 'SourceData', 'FBX', 'batch_013.fbx'), 'import-manifest.json': os.path.join(L, 'SourceData', 'import-manifest.json'),
           'runtime-cabin-bindings.json': os.path.join(L, 'SourceData', 'runtime-cabin-bindings.json'), 'tex_011.png': os.path.join(L, 'SourceData', 'Textures', 'tex_011.png'),
           'import_ship.py': os.path.join(L, 'Content', 'Python', 'import_ship.py'), 'cabin_art.gd': os.path.join(I, 'src', 'cabin_art.gd'),
           'blender_budget.py': os.path.join(L, 'Tools', 'blender_budget.py'), 'run_bl.ps1': os.path.join(I, 'artifacts', 'freight-art-v132', 'run_bl.ps1'),
           'fbx_raw.py': os.path.join(I, 'artifacts', 'gameplay-art', 'ART-FUT-DETAIL-03-workbay-cargo-equipment-v1', 'staging-p1', 'source', 'fbx_raw.py'),
           'ref-1080-takeover-console-after.png': os.path.join(L, 'Automation', 'Evidence', 'Session370', 'shipping', '1080', 'takeover-console-after.png')}
SRCSHA = {k: sha(p) for k, p in SOURCES.items()}
assert SRCSHA['batch_013.fbx'].startswith('e1112292') and SRCSHA['import-manifest.json'].startswith('7011919e') and SRCSHA['runtime-cabin-bindings.json'].startswith('c4366003')
assert SRCSHA['cabin_art.gd'].startswith('2bd0bbb5') and SRCSHA['blender_budget.py'].startswith('8ae73e78')
UE = {'MI_mat_0245': ('Materials/Instances/MI_mat_0245.uasset', '5d05bc2e'), 'MI_mat_0246': ('Materials/Instances/MI_mat_0246.uasset', 'bdd2c6c2'),
      'MI_mat_0247': ('Materials/Instances/MI_mat_0247.uasset', 'a9c5a6cb'), 'MI_mat_0248': ('Materials/Instances/MI_mat_0248.uasset', '9d3f19f1'),
      'M_Industrial': ('Materials/M_Industrial.uasset', '5db6a897'), 'batch_013_part_02610': ('Meshes/batch_013_part_02610.uasset', '4d3aadf2'),
      'batch_013_part_02611': ('Meshes/batch_013_part_02611.uasset', '42a4fd47'), 'batch_013_part_02612': ('Meshes/batch_013_part_02612.uasset', '5e898837'),
      'batch_013_part_02619': ('Meshes/batch_013_part_02619.uasset', '49fee53a'), 'batch_013_part_02620': ('Meshes/batch_013_part_02620.uasset', 'ac5be4eb')}
UESHA = {}
for k, (rel, pre) in UE.items():
    UESHA[k] = sha(os.path.join(L, 'Content', 'Wayfarer', *rel.split('/'))); assert UESHA[k].startswith(pre), ('Unreal asset changed since the locate pass', k)
VAR = json.load(open(os.path.join(SRC, 'opt01_variants.json'), encoding='utf-8'))
assert [q for q, r in VAR['parts'].items() if r['candidate']] == ['part_02611'] and list(VAR['candidates']) == ['OPT01_c1_frame']
ST = json.load(open(os.path.join(W, 'opt01-stats.json'), encoding='utf-8')); LOG = json.load(open(os.path.join(W, 'renders', 'render-log.json'), encoding='utf-8'))
for cam in ('front', 'oblique', 'work'):
    s = ST[cam]
    assert abs(s['shell']['meanChangePct']) <= 1 and abs(s['screen']['meanChangePct']) <= 1 and s['frame']['meanChangePct'] <= -30 and s['outside']['maxAbsDiff8bit'] <= 2, (cam, s)
    assert s['face']['paleSharePctOriginal'] - s['face']['paleSharePctCandidate'] >= 15, (cam, s['face'])
    for v in ('original', 'c1'): assert os.path.exists(os.path.join(W, 'renders', '%s_%s.png' % (v, cam)))
    assert os.path.exists(os.path.join(W, 'renders', 'mask_%s.png' % cam))
assert LOG['mode'] == 'full' and LOG['energyScale'] == 1.25 and len(LOG['frames']) == 6
BOARD = 'opt01-01-诊断台边框材质对照.png'
for d in ('source', 'renders', 'data'): os.makedirs(os.path.join(OUT, d))
for f in sorted(os.listdir(SRC)):
    if f.endswith(('.py', '.json')): shutil.copy2(os.path.join(SRC, f), os.path.join(OUT, 'source', f))
for f in sorted(os.listdir(os.path.join(W, 'renders'))):
    if f.endswith('.png'): shutil.copy2(os.path.join(W, 'renders', f), os.path.join(OUT, 'renders', f))
shutil.copy2(os.path.join(W, 'renders', 'render-log.json'), os.path.join(OUT, 'data', 'render-log.json')); shutil.copy2(os.path.join(W, 'opt01-stats.json'), os.path.join(OUT, 'data', 'opt01-stats.json'))
shutil.copy2(os.path.join(W, 'full.log'), os.path.join(OUT, 'data', 'blender-full.log'))
for f in ('opt01-notes.md', BOARD): shutil.copy2(os.path.join(W, f), os.path.join(OUT, f))
shutil.copy2(os.path.join(SRC, 'opt01_variants.json'), os.path.join(OUT, 'opt01_variants.json'))
json.dump({'item': 'OPT-01', 'status': '候选，未验证（CPU 重建静帧；非 Unreal、非 GPU、非实机）', 'artRequests': sha(AR), 'artRequestsHeads': heads[:3], 'backlog': sha(BL), 'copyRules': sha(RULES),
           'sources': {k: {'path': os.path.relpath(p, ROOT).replace('\\', '/'), 'sha256': SRCSHA[k]} for k, p in SOURCES.items()},
           'unrealAssetsReadOnly': {k: {'path': 'Starship-Unreal-Lab/Content/Wayfarer/' + UE[k][0], 'sha256': UESHA[k]} for k in UE},
           'candidate': VAR['candidates'], 'changedParts': ['part_02611'], 'cameras': LOG['cameras'], 'rig': LOG['rig'], 'energyScale': LOG['energyScale'], 'frames': LOG['frames'],
           'result': {c: {'frameChangePct': ST[c]['frame']['meanChangePct'], 'shellChangePct': ST[c]['shell']['meanChangePct'], 'paleShare': [ST[c]['face']['paleSharePctOriginal'], ST[c]['face']['paleSharePctCandidate']],
                          'shellToFrame': [ST[c]['face']['shellToFrameOriginal'], ST[c]['face']['shellToFrameCandidate']]} for c in ST}},
          open(os.path.join(OUT, 'inputs.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
open(os.path.join(OUT, 'README.md'), 'w', encoding='utf-8').write(
    '# ART-OPT-01 · 系统诊断台边框材质层次（第一小样，候选，未验证）\n\n'
    '- `%s`：原状 / 候选同机位同曝光对照（正面、斜侧、常用工作距离），右侧为实测变化。\n'
    '- `opt01_variants.json`：部件 → 材质槽 → 候选参数（只新增 OPT01_c1_frame，挂 part_02611；外壳、把手、屏幕板与原 MI 不变）。\n'
    '- `opt01-notes.md`：定位、发现、参数表、静帧做法、结果、落地建议、开发日志。\n'
    '- `renders/`：6 张 CPU 静帧（original_* / c1_*）与 3 张角色遮罩（mask_*）。\n'
    '- `data/`：统计、渲染日志（含 CPU 上限记录）。`inputs.json`：来源与只读 Unreal 资产 SHA。\n'
    '- `source/`：可复现脚本（opt01_render.py 经 run_bl.ps1 / blender_budget.py 运行）。\n' % BOARD)
files = sorted(os.path.relpath(os.path.join(dp, f), OUT).replace('\\', '/') for dp, _, fs in os.walk(OUT) for f in fs)
open(os.path.join(OUT, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(OUT, f)), f) for f in files))
print('PACKAGED', len(files) + 1, 'files incl. SHA256SUMS; SHA256SUMS', sha(os.path.join(OUT, 'SHA256SUMS.txt')))
