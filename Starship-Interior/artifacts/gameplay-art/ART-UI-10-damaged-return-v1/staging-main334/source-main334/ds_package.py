# ART-UI-10 MAIN334 (Claude): freezes the 带伤回港至船坞 station / interaction gap list into staging-main334. The list lives in
# dock-gaps.json (hand-written against the installed source); this script checks that every installed-code line it cites still says what the
# list claims, records the SHA of each input, renders dock-gaps.md and README, and writes SHA256SUMS. No images: the flow and its player
# images are ART-UI-10 staging-p0 (referenced, not redrawn). Refuses if a cited line moved, an input is missing, or staging-main334 exists.
# Usage: python ds_package.py <游戏 root> <package dir>
import sys, os, json, shutil, hashlib, time
ROOT, K = sys.argv[1:3]; SRC = os.path.join(K, 'source-main334'); W = os.path.join(K, 'work-main334'); PKG = os.path.join(K, 'staging-main334')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
rp = lambda rel: os.path.join(ROOT, *rel.split('/'))
RT = 'Starship-Unreal-Lab/Plugins/WayfarerRuntime/Source/WayfarerRuntime/'; GA = 'Starship-Interior/artifacts/gameplay-art/'
L = json.load(open(os.path.join(SRC, 'dock-gaps.json'), encoding='utf-8'))
# cited line -> a token that must be on it (the list is only as good as these references)
CITES = [(RT + 'Private/WayfarerWorkbench298.inl', 438, 'Supply332'), (RT + 'Private/WayfarerWorkbench298.inl', 660, 'supply'),
         (RT + 'Private/WayfarerSession.cpp', 119, 'RepairKitQuote'), (RT + 'Private/WayfarerSession.cpp', 131, 'BuyRepairKit'), (RT + 'Private/WayfarerSession.cpp', 191, '"security"'),
         (RT + 'Private/WayfarerInteraction.cpp', 43, 'kit_issue'), (RT + 'Private/WayfarerInteraction.cpp', 65, 'repair_kits'),
         (RT + 'Private/WayfarerEconomy.cpp', 148, 'ApplyKitEntry'), (RT + 'Private/WayfarerEconomy.cpp', 153, 'kit_buy'), (RT + 'Private/WayfarerEconomy.cpp', 160, 'kit_issue'),
         (RT + 'Private/WayfarerFreightSecurity.cpp', 38, 'Grade'), (RT + 'Private/WayfarerSessionStellar.cpp', 70, 'interception'),
         (RT + 'Private/WayfarerSessionStellar.cpp', 82, 'await'), (RT + 'Private/WayfarerSessionStellar.cpp', 107, 'resolved'),
         (RT + 'Private/WayfarerFlightVisuals.cpp', 81, 'DrivePlumes'), (RT + 'Private/WayfarerInterface225.cpp', 84, 'Propulsion'),
         (RT + 'Private/WayfarerInterface225.cpp', 102, 'Propulsion'), (RT + 'Public/WayfarerPursuit.h', 43, 'FTwinDrive'), (RT + 'Public/WayfarerPursuit.h', 69, 'FFieldPatch'),
         (RT + 'Private/WayfarerClientHUD.cpp', 737, '柜内无抢修包'), (RT + 'Private/WayfarerDrivePlumes330.inl', 36, 'DrivePlumes'),
         ('Starship-Unreal-Lab/Docs/舰载武器与防护.md', 60, '领泵芯'), ('Starship-Unreal-Lab/Docs/舰载武器与防护.md', 63, '船坞按检测到的损伤报价'),
         ('Starship-Unreal-Lab/Docs/舰载武器与防护.md', 69, '缺件才提醒'), ('Starship-Unreal-Lab/Docs/舰载武器与防护.md', 75, '启明先提供一次彻修'),
         ('Starship-Unreal-Lab/Docs/舰载武器与防护.md', 77, '独立档验收底线')]
for rel, line, token in CITES:
    text = open(rp(rel), encoding='utf-8').read().splitlines()[line - 1]
    assert token in text, (rel, line, token, text[:120])
assert 'propulsion' not in open(rp(RT + 'Private/WayfarerEngineer.cpp'), encoding='utf-8').read().lower(), 'the engineer now has a propulsion job: revise the list'
INPUTS = sorted({c[0] for c in CITES} | {RT + 'Private/WayfarerEngineer.cpp', 'Starship-Unreal-Lab/Docs/ArtRequests.md', 'Starship-Unreal-Lab/Docs/文案评审/玩家界面文案必读.md',
                 GA + 'ART-UI-10-damaged-return-v1/staging-p0/SHA256SUMS.txt', GA + 'ART-UI-10-damaged-return-v1/staging-p0/dr-fields.md',
                 GA + 'ART-COMBAT-07-drive-pod-damage-v1/staging-p0/SHA256SUMS.txt', GA + 'ART-COMBAT-07-drive-pod-damage-v1/staging-p0/data/drive-breach-decal.json',
                 GA + 'ART-COMBAT-07-drive-pod-damage-v1/staging-p0/dd-gaps-带伤回港.md'})
FP = {rel: sha(rp(rel)) for rel in INPUTS}
cell = lambda xs: '<br>'.join(x.replace('|', '\\|') for x in xs) if xs else '—'
md = ['# %s（ART-UI-10 · staging-main334）' % L['title'], '', L['basis'], '',
      '没有改 Unreal、存档或任何冻结包；不出新图，流程和玩家图沿用 ART-UI-10 staging-p0。', '',
      '## 已具备（不再列）', ''] + ['- %s（%s）' % (i['item'], '、'.join('`%s`' % s for s in i['source'])) for i in L['installed']] + [
      '', '## 根缺口 %s · %s' % (L['root']['id'], L['root']['gap']), ''] + ['- %s' % f for f in L['root']['facts']] + ['- **需要的数据**：%s。' % L['root']['data'], '',
      '## 逐步缺项', '', '| # | 步骤（ART-UI-10 状态） | 工位 / 交互 | 缺：挂点 | 缺：显示条件 | 缺：数据来源 |', '|---|---|---|---|---|---|'] + [
      '| %d | %s（%s） | %s | %s | %s | %s |' % (s['id'], s['step'], s['ui'], s['station'], cell(s['hooks']), cell(s['display']), cell(s['data'])) for s in L['steps']] + [
      '', '## 还缺的工程事务（非美术）', ''] + ['- %s' % e for e in L['engineering']] + [
      '', '## 不缺（不再做）', '', '、'.join(L['notNeeded']) + '。', '', '## 待定数值（留空）', '', '、'.join(L['undecided']) + '；抢修包单价已按港口现价。', '',
      '## 文件', '', '- `dock-gaps.json`：同一份清单的字段版（installed / root / steps / engineering / notNeeded / undecided）。', '- `inputs.json`：引用的源码、文档与冻结包的 SHA256；`ds_package.py` 冻结前逐条核对引用行。']
os.makedirs(W, exist_ok=True)
open(os.path.join(W, 'dock-gaps.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join(md))
open(os.path.join(W, 'README-package.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join([
    '# ART-UI-10 · 带伤回港至船坞：工位与交互缺项（staging-main334）', '',
    '沿用 ART-UI-10 带伤回港流程，对照现装逐步列出仍缺的挂点、显示条件与数据来源。根缺口是正式航次没有伤情来源；船坞页、就近返港、彻修写盘与每侧破口状态都还没有。', '',
    '详见 `dock-gaps.md`；字段版 `dock-gaps.json`。']))
json.dump({'inputs': FP, 'citedLines': [{'file': r, 'line': n, 'token': t} for r, n, t in CITES], 'generator': 'ds_package.py'},
          open(os.path.join(W, 'inputs.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
files = {'README.md': os.path.join(W, 'README-package.md'), 'dock-gaps.md': os.path.join(W, 'dock-gaps.md'), 'dock-gaps.json': os.path.join(SRC, 'dock-gaps.json'),
         'inputs.json': os.path.join(W, 'inputs.json'), 'source-main334/ds_package.py': os.path.join(SRC, 'ds_package.py'), 'source-main334/dock-gaps.json': os.path.join(SRC, 'dock-gaps.json')}
assert not os.path.exists(PKG), 'staging-main334 exists'
tmp = PKG + '.partial'; shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
for rel, src in files.items():
    dst = os.path.join(tmp, *rel.split('/')); os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copyfile(src, dst)
open(os.path.join(tmp, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(tmp, *r.split('/'))), r) for r in sorted(files)))
for i in range(6):
    try: os.rename(tmp, PKG); break
    except OSError: time.sleep(3)
for line in open(os.path.join(PKG, 'SHA256SUMS.txt'), encoding='utf-8').read().splitlines():
    hh, rel = line.split('  ', 1); assert sha(os.path.join(PKG, *rel.split('/'))) == hh, rel
print('PACKAGE', PKG, 'files', len(files) + 1, 'cited lines', len(CITES), 'SHA256SUMS', sha(os.path.join(PKG, 'SHA256SUMS.txt')))
