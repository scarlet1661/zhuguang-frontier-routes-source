# ART-NEED-06 (Claude): before writing anything, re-reads ArtRequests - the top must be the task this delivery answers (MAIN376, read
# 2026-11-06: N376-01 / N376-02 small fixes, then the NEED-06 main delivery; MAIN375 / MAIN374 below it) with its Claude ask unchanged, and
# no NEED-06 receipt may exist yet - then re-verifies every source identity of the MAIN374 contract, writes source-map.json (paths, SHA,
# slots, cells, runtime mapping) and SHA256SUMS.txt over the delivery files in <work>. If a newer MAIN appears: read it, then update
# this identity check; never just drop it. Run last.
# Usage: python n06_package.py <游戏 root> <work dir>
import sys, os, json, hashlib, re
ROOT, W = sys.argv[1:3]
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
UL = os.path.join(ROOT, 'Starship-Unreal-Lab'); AR = os.path.join(UL, 'Docs', 'ArtRequests.md')
art = open(AR, encoding='utf-8').read(); heads = [l for l in art.splitlines() if l.startswith('## ')]
assert heads[0].startswith('## MAIN376') and heads[1].startswith('## MAIN375') and heads[2].startswith('## MAIN374'), heads[:3]
_s = art[art.index(heads[0]):art.index(heads[1])]; assert _s.count('**给Claude') == 1, 'MAIN376 Claude ask changed: read it first'
for w in ('本次先收口N376-01/02：模拟分数不能替代玩家可辨结论，方法说明同步现有投影代码，打包前确认最新任务身份并保留契约/来源护栏',
          '随后完成NEED-06主要交付：准确来源/SHA/槽位及五货类+中性货签的正常通道面/端面结论', '复用已经完成的两张CPU静帧，不追加渲染',
          '分清可观察问题、极斜/远距离限制和证据不足', '如无实际缺陷，交结论结束，不强行重画'):
    assert w in _s, ('MAIN376 ask changed: read it first', w)
assert not [f for f in os.listdir(os.path.join(UL, 'Docs', 'ArtContracts')) if re.search(r'NEED-06.*(review|main37[5-9])', f)], 'a NEED-06 receipt exists: read it first'
S = json.load(open(os.path.join(W, 'data', 'sim.json'), encoding='utf-8'))
NC = os.path.join(UL, 'Docs', 'ArtContracts', 'ART-NEED-06-cargo-recognition-main374.json'); C = json.load(open(NC, encoding='utf-8'))
for s in C['sourceIdentities']: assert sha(s['path']) == s['sha256'], s['path']
GA = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'gameplay-art'); GP = os.path.join(GA, 'ART-GP-002-cargo-labels', 'staging')
U = json.load(open(os.path.join(GP, 'data', 'uv-table.json'), encoding='utf-8')); M = json.load(open(os.path.join(GP, 'manifest.json'), encoding='utf-8'))
MAT = json.load(open(os.path.join(GP, 'data', 'material.json'), encoding='utf-8'))
FACES = json.load(open(os.path.join(GA, 'cargo-label-proposal', 'data', 'crate-faces.json'), encoding='utf-8'))
SCENE = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'freight-art-v132', 'work', 'ext5-build', 'scene-after-EXT.blend')
rel = lambda p: os.path.relpath(p, ROOT).replace('\\', '/')
SM = {'contract': {'path': rel(NC), 'sha256': sha(NC)}, 'artRequests': {'path': rel(AR), 'sha256': sha(AR), 'top': heads[0][3:]},
      'identities': S['sources']['identities'], 'gp002': {'dir': rel(GP), 'SHA256SUMS': S['sources']['gp002Sums'], 'installedInUnreal': False,
      'installNote': 'ArtRequests MAIN-164: 清单/接口初核，尚未接入；MAIN374 契约 constraints.physicalArtInstalled=false（CargoLabels163 contract）'},
      'meshes': {k: {'fbx': v['fbx'], 'sha256': v['sha256'], 'size_cm': v['size_cm'], 'slots': v['slots'], 'collision': v['collision'],
                     'face': 'aisle faces ±Y (P2)' if k.endswith('P2') else 'end faces ±X (P3)'} for k, v in M['assets'].items()},
      'material': {'slot': MAT['slot'], 'shared': MAT['shared'], 'params': {k: MAT[k] for k in ('blendMode', 'shadingModel', 'twoSided', 'castShadow', 'roughness', 'metallic', 'specular')},
                   'texture': {'name': U['atlas'], 'sha256': U['atlasSha256'], 'size': U['size_px'], 'sRGB': True, 'pxPerCm': U['pxPerCm'], 'gutter_px': U['gutter_px']},
                   'cellSelection': MAT['baseColor']['cellSelection']},
      'cells': {k: {'rect_px': v['rect_px'], 'uv': v['uv'], 'iconCell_px': v['zones_px']['iconCell'], 'colourBand_px': v['zones_px']['colourBand']} for k, v in U['cells'].items()},
      'colours_sRGB': U['colours_sRGB'], 'iconSources': U['iconSources'],
      'runtime': {'file': 'Starship-Unreal-Lab/Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerCargoLabels.cpp',
                  'mapping': 'WFCargoLabels::Describe(Case) -> Good only when KnownGood(water/food/medicine/ore/parts); IconKey = "good." + Good; blank Good / IconKey -> cell <P2|P3>.neutral; name / units / ownership drawn at run time, never baked'},
      'crateSlotsContext': {k: {'role': v['role'], 'rgb_sRGB01': v['rgb']} for k, v in FACES['materials'].items()},
      'stillScene': {'path': rel(SCENE), 'sha256': sha(SCENE), 'readOnly': True}}
json.dump(SM, open(os.path.join(W, 'source-map.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
KEEP = ['README.md', 'source-map.json', 'n06-01-货签识别对照.png', 'data/sim.json', 'data/verdict.json', 'data/stills-visible.json',
        'stills/N06_hold_F12_1080.png', 'stills/N06_hold_F12_720.png', 'logs/stills.log'] + ['sim/' + f for f in sorted(os.listdir(os.path.join(W, 'sim')))] + \
       ['source/' + f for f in sorted(os.listdir(os.path.join(W, 'source'))) if f.endswith('.py')]
have = sorted(os.path.relpath(os.path.join(dp, f), W).replace('\\', '/') for dp, _, fs in os.walk(W) for f in fs if f != 'SHA256SUMS.txt')
assert sorted(KEEP) == have, set(KEEP) ^ set(have)
open(os.path.join(W, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(W, f)), f) for f in sorted(KEEP)))
print('N06_PACKAGE files', len(KEEP) + 1, 'SHA256SUMS', sha(os.path.join(W, 'SHA256SUMS.txt')))
