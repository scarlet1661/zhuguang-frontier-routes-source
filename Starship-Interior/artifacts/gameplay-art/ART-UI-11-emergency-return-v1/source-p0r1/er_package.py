# ART-UI-11 · 带伤紧急返港 p0r1 (Claude, MAIN337): freezes staging-p0r1 - the 去向 list no longer reads as if two of the ports were unsafe
# (caption 可安全停靠, tag 最近) and the shipyard branch gets its hand-back frame. Only changed / new key frames ship (player/, 720p and
# 1080p, unannotated); the other frames are byte-equal to staging-p0 and the sample loads them from there (reuse.json). Also the review
# board, the updated field and button map, data, checks, inputs and source-p0r1. Refuses if a check fails or staging-p0r1 exists.
# Checks: build and browser checks passed; every card the browser showed equals its frame pixel for pixel (the installed e4 frame is the
# ART-UI-04 p0r2 file itself); the frozen packages it leans on are byte-intact; each cited installed fact is still in its source; the
# measured damage is the Drive336 value; the two sizes draw the same controls; player strings carry no annotation words.
# Usage: python er_package.py <游戏 root> <package dir>
import sys, os, json, shutil, hashlib, time
import numpy as np
from PIL import Image
ROOT, K = sys.argv[1:3]; W = os.path.join(K, 'work-p0r1'); SRC = os.path.join(K, 'source-p0r1'); PKG = os.path.join(K, 'staging-p0r1')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
rp = lambda rel: os.path.join(ROOT, *rel.split('/'))
GA = 'Starship-Interior/artifacts/gameplay-art/'; RT = 'Starship-Unreal-Lab/Plugins/WayfarerRuntime/Source/WayfarerRuntime/'; DOC = 'Starship-Unreal-Lab/Docs/'
F = json.load(open(os.path.join(W, 'data', 'frames.json'), encoding='utf-8')); ST = json.load(open(os.path.join(W, 'data', 'sample-states.json'), encoding='utf-8'))
B = json.load(open(os.path.join(W, 'er-build-check.json'), encoding='utf-8')); SH = json.load(open(os.path.join(W, 'shots', 'er-shots.json'), encoding='utf-8'))
run = {'frame build checks (%d) passed' % B['checks']: B['passed'], 'browser checks (%d) passed, no page errors' % SH['checks']: SH['passed']}
# ---- top of ArtRequests is still MAIN336
top = [l for l in open(rp(DOC + 'ArtRequests.md'), encoding='utf-8').read().splitlines() if l.startswith('## MAIN')][0]
run['ArtRequests top is MAIN337 (continues MAIN336)'] = 'MAIN337' in top
# ---- cards equal their frames
eq = {}
for key, v in SH['shots'].items():
    r, sid = key.split('/'); shot = np.asarray(Image.open(os.path.join(W, 'shots', v['file'])).convert('RGB')).astype(int)
    srcp = os.path.normpath(os.path.join(W, v['img'])); ref = np.asarray(Image.open(srcp).convert('RGB')).astype(int)
    eq[key] = int(np.abs(shot - ref).max()) if shot.shape == ref.shape else 999
run['every sample card equals its frame pixel for pixel (%d cards)' % len(eq)] = all(v == 0 for v in eq.values())
# ---- frozen packages it leans on
PKGS = {GA + 'ART-UI-04-first-interception-v1/staging-p0r2': 'a89f176d', GA + 'ART-UI-10-damaged-return-v1/staging-p0': '1218a744', GA + 'ART-UI-10-damaged-return-v1/staging-e325': '6efd3add',
        GA + 'ART-UI-10-damaged-return-v1/staging-main335': '36930b57', GA + 'ART-UI-10-damaged-return-v1/staging-yardquote': '8c521b0f',
        GA + 'ART-UI-11-emergency-return-v1/staging-p0': 'fe64b57f'}
intact = {}
for p, pre in PKGS.items():
    sums = open(rp(p + '/SHA256SUMS.txt'), encoding='utf-8').read().splitlines()
    intact[p] = sha(rp(p + '/SHA256SUMS.txt')).startswith(pre) and all(sha(rp(p + '/' + l.split('  ', 1)[1])) == l.split('  ', 1)[0] for l in sums)
run['frozen packages byte-intact (%d)' % len(PKGS)] = all(intact.values())
# ---- p0r1: exactly the 去向 frames change and the shipyard hand-back frame is new; everything else is byte-equal to staging-p0
RU = json.load(open(os.path.join(W, 'reuse.json'), encoding='utf-8'))
P0P = GA + 'ART-UI-11-emergency-return-v1/staging-p0/'
own = sorted(n for n in os.listdir(os.path.join(W, 'player')) if 'player/' + n not in RU['byteEqualToP0'])
run['own frames are exactly k2-* (changed) and k4-manual-yard (new)'] = own == sorted('%s-%s.png' % (f_, r_) for f_ in ('k2-contract', 'k2-near', 'k2-yard', 'k4-manual-yard') for r_ in ('720', '1080'))
run['reused frames byte-equal to staging-p0 (%d)' % len(RU['byteEqualToP0'])] = len(RU['byteEqualToP0']) == 10 and all(sha(rp(P0P + k_)) == v and sha(os.path.join(W, *k_.split('/'))) == v for k_, v in RU['byteEqualToP0'].items())
# ---- cited installed facts (searched by snippet: engineering keeps editing these files)
CITES = [(RT + 'Private/WayfarerWorkbench298.inl', 'Line(Body,TEXT("已脱离截击艇"),21);Cmd(Body,TEXT("导航接管   C"),TEXT("travel")', '遭遇框：已脱离截击艇 + 导航接管 C（travel）'),
         (RT + 'Private/WayfarerWorkbench298.inl', 'Padding(0,G.Seated?570:180,0,0)[SNew(SBox).WidthOverride(330)', '遭遇框位置与宽度（入座 570、宽 330）'),
         (RT + 'Private/WayfarerWorkbench298.inl', 'if(UI.Limited&&!ShowDeliveryRetry())return TEXT("限速");', '页签旁「限速」'),
         (RT + 'Private/WayfarerWorkbench298.inl', 'Stat(TEXT("目的地"),[this](){return UI.Destination;});', '停靠条「目的地」'),
         (RT + 'Private/WayfarerWorkbench298.inl', 'Stat(TEXT("货舱"),', '停靠条「货舱」'),
         (RT + 'Private/WayfarerWorkbench298.inl', 'UI.Docked?(Ready?TEXT("启航   C")', '停靠条「启航　C」'),
         (RT + 'Private/WayfarerWorkbench298.inl', 'Padding(32,86)[BenchButton(TEXT("travel"),UI.TravelCaption+TEXT("   C")', '手动时右上「导航接管　C」'),
         (RT + 'Private/WayfarerInterface225.cpp', 'R.EncounterOwnsHelm=In(WFSecurity::Phase(G.Session.Data()),{"decision","escape"});', '遭遇占用航行台时不画 C 接管'),
         (RT + 'Private/WayfarerInterface225.cpp', 'R.Limited=R.Limit<180', '上限 < 180 即限速'),
         (RT + 'Private/WayfarerInstrument225.h', 'Text(540,50,S.Destination,56,Main,310)', '航行台目的地大字'),
         (RT + 'Private/WayfarerInstrument225.h', 'Text(1004,50,S.DestinationType,26,Sub,140,true)', '航行台目的地类型'),
         (RT + 'Private/WayfarerInstrument225.h', 'Chip(540,92,220,44,S.Auto?TEXT("导航接管"):TEXT("C 接管")', '航行台接管标'),
         (RT + 'Private/WayfarerInstrument225.h', 'Text(540,172,S.Distance,38,Sub,464)', '航行台直线距离'),
         (RT + 'Private/WayfarerInstrument225.h', 'if(S.Limit<180)Text(300,136,FString::Printf(TEXT("上限 %.0f"),S.Limit),26,Warn,188)', '航行台「上限 N」'),
         (RT + 'Private/WayfarerGameplay.cpp', 'float(180.*FMath::Lerp(2./3.,1.,Health))', '航速上限 = 180 × lerp(2/3, 1, 两侧平均可用度)'),
         (RT + 'Private/WayfarerDriveReadout326.h', 'TEXT("%s %.0f%%%s")', '推进百分比取整'),
         (RT + 'Private/WayfarerDriveDamage.cpp', 'I(Risk,"tier")!=3', '正式中弹只在 Ⅲ'),
         (RT + 'Private/WayfarerDriveDamage.cpp', 'Aim through the forward half of the starboard engine core', '炮口瞄右舷'),
         (RT + 'Private/WayfarerInterfaceCopy225.inl', '{TEXT("notice.docked"),TEXT("已停靠，可一键卸货结算。"),TEXT("已停靠 · 可卸货结算")}', '停靠通知（任何港同一句）'),
         (RT + 'Private/WayfarerInterfaceCopy225.inl', '{TEXT("notice.manual_back"),TEXT("已切回手动驾驶；按 C 可让导航重新接管。")', '切回手动通知'),
         (RT + 'Private/WayfarerSessionStellar.cpp', 'Journal(D,TEXT("进近航段发现截击艇。"));', '首版截击点：合同目的地进近边界'),
         (RT + 'Private/WayfarerSession.cpp', 'return Failure(TEXT("停靠后选择航线。"))', '现装只在停港时改目的地'),
         (RT + 'Private/WayfarerFreightSecurity.cpp', 'Plan.Route.Destination!=S(Terms,"destination"))return false;', '截击存档校验签约航线'),
         (RT + 'Private/WayfarerFreightSecurity.cpp', '{TEXT("agri_surface"),TEXT("mine_surface"),2}', '青禾—石脊航道经过无人区'),
         (RT + 'Private/WayfarerCatalog.cpp', '{TEXT("mine_food"),TEXT("青禾至石脊食品直运")', '委托'),
         (RT + 'Private/WayfarerCatalog.cpp', '{TEXT("relay"),TEXT("远望站"),FVector3f(0,0,-6000),true}', '港口坐标'),
         (RT + 'Private/WayfarerInterfaceCopy226.inl', '青禾地表港 → 石脊矿港 · 将农业食品直接运至矿区。', '委托航线'),
         (RT + 'Public/WayfarerCatalog.h', 'int32 Units() const { return Batches.Num()*4; }', '两批 = 8 U'),
         (DOC + '舰载武器与防护.md', '启明先提供一次彻修', '首个彻修港'),
         (DOC + '舰载武器与防护.md', '「就近返港」', '零备件给就近返港')]
FOUND = []
for f_, tok, what in CITES:
    lines = open(rp(f_), encoding='utf-8').read().split('\n'); hits = [i + 1 for i, l in enumerate(lines) if tok in l]
    FOUND.append({'file': f_, 'line': hits[0] if hits else None, 'token': tok, 'fact': what})
run['every cited installed fact is in its source (%d)' % len(CITES)] = all(x['line'] for x in FOUND)
# ---- measured damage and the limit
J = json.load(open(rp('Starship-Unreal-Lab/Automation/Evidence/Drive336/20261103-185418-318383/journey.json'), encoding='utf-8'))
run['starboard capacity is the Drive336 measurement'] = abs(J['metrics']['starboardCapacity'] - F['data']['starboard']) < 1e-12 and J['finalState']['ship_drive']['port_drive']['capacity'] == 1
run['shown values: 67% and 170 m/s'] = round(F['data']['starboard'] * 100) == 67 and round(F['data']['limit']) == 170
# ---- the two sizes draw the same controls; player strings
for fid in F['frames']['1080']:
    run['%s: 720p and 1080p draw the same controls' % fid] = sorted(F['frames']['720'][fid]['ink']) == sorted(F['frames']['1080'][fid]['ink'])
SHOWN = ['已脱离截击艇', '右推进受损，出力 67%', '可安全停靠', '远望站', '最近', '启明港', '石脊矿港', '交付地', '无船坞', '有船坞', '直线', '导航前往远望站   C', '导航前往启明港   C', '继续前往石脊矿港   C',
         '交付地 石脊矿港', '上限 170', '地表港', '委托未交付', '8 / 24 U']
run['the pane opens on the delivery destination (C twice keeps the route)'] = ST['states']['k1-await'] is not None and SH['run'].get('doubleCKeepsRoute:720') and SH['run'].get('doubleCKeepsRoute:1080')
FP = json.load(open(rp('Starship-Unreal-Lab/Automation/Evidence/FieldPatch337/20261103-191223-409063/journey.json'), encoding='utf-8'))
run['MAIN337 field patch example: 66.66% -> 83.33%, shown 83%, limit 175'] = abs(FP['metrics']['patched'] - F['data']['patched']) < 1e-12 and round(F['data']['patched'] * 100) == 83 and round(F['data']['limitPatched']) == 175
BANNED = ['样板', '建议', '现装', '提案', '未定', '待定', '占位', 'TODO', '方案', '设计']
run['player strings carry no annotation words'] = not any(b in s_ for s_ in SHOWN for b in BANNED)
res = {'checks': len(run), 'passed': all(run.values()), 'run': run, 'cardsEqualFrames': eq, 'packages': intact}
assert res['passed'], [k_ for k_, v in run.items() if not v]
json.dump(res, open(os.path.join(W, 'er-check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
# ---- inputs
srcs = {v['path']: v['sha256'] for r in F['sources'] for v in F['sources'][r].values()}
INPUTS = sorted(set(x['file'] for x in FOUND) | {DOC + 'ArtRequests.md', DOC + '文案评审/玩家界面文案必读.md', DOC + 'ArtContracts/ART-UI-10-dock-acceptance-main336-review.json',
                'Starship-Unreal-Lab/Automation/Evidence/Drive336/20261103-185418-318383/journey.json', GA + 'ART-UI-04-first-interception-v1/staging-p0r2/p0r2.json',
                'Starship-Unreal-Lab/Automation/Evidence/FieldPatch337/20261103-191223-409063/journey.json'} |
                {p + '/SHA256SUMS.txt' for p in PKGS} | {GA + 'ART-UI-04-first-interception-v1/staging-p0r2/frames/%s/e4-clear.png' % r for r in ('720', '1080')} |
                {'Starship-Interior/artifacts/freight-art-v132/fonts/HarmonyOS_Sans_SC/HarmonyOS_Sans_SC_%s.ttf' % w for w in ('Regular', 'Medium', 'Bold')})
json.dump({'inputs': {p: sha(rp(p)) for p in INPUTS}, 'baseCaptures': srcs, 'citedFacts': FOUND, 'generator': 'er_package.py'},
          open(os.path.join(W, 'inputs.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
cite = {x['fact']: '`%s:%d`' % (x['file'].split('/')[-1], x['line']) for x in FOUND}
P0R2F = GA + 'ART-UI-04-first-interception-v1/staging-p0r2/frames/'
md = ['# 带伤紧急返港 · 字段与按钮映射（ART-UI-11 · staging-p0）', '',
      '依据 ArtRequests MAIN336「给 Claude」、MAIN337「给 Claude」（继续本短样）与回执 `ART-UI-10-dock-acceptance-main336-review.json`；开工和冻结前读过《玩家界面文案必读》。可点样板是 `emergency-sample.html`。本包 `player/` 只放 p0r1 改过或补画的关键帧（720p / 1080p，无标注）；其余 10 张与 staging-p0 逐字节相同，样板按原路径 `../staging-p0/player/` 读取，清单见 `reuse.json`。审阅板是 `er-p0r1-对照.png`，staging-p0 的三段审阅板仍有效。没有改 Unreal、存档或任何冻结包。', '',
      '## p0r1 改了什么', '',
      '- **去向框不再暗示两港不安全**：staging-p0 把「最近安全港」写在远望站行内，读起来像启明港和石脊矿港不安全，玩家可能因此不敢去有船坞的港或交付地。现在列表标题写「可安全停靠」（三港都满足 E335-01），远望站行内只写「最近」。换了 `k2-contract`、`k2-near`、`k2-yard` 三帧。',
      '- **补画启明港线的交回手动**：`k4-manual-yard`。航行台大字是启明港，交付地一行仍在；选有船坞的港之后也能 X 交回手动、C 重新接管，导航目的地保持启明港。重新接管的画面就是 `k3-yard`。',
      '- 其余未改：默认选中交付地、主动作只有一个、航行台交付地一行、停靠条与「已停靠 · 委托未交付」。', '',
      '## 情境', '',
      '- **伤情（实测起点）**：右推进可用度 0.6666（Drive336 `journey.json`），显示为 67%%（%s）；左推进 100%%。航速上限 = 180 × lerp(2/3, 1, 两侧平均) = 170 m/s（%s），所以页签旁出现「限速」（%s），航行台写「上限 170」（%s）。' % (cite['推进百分比取整'], cite['航速上限 = 180 × lerp(2/3, 1, 两侧平均可用度)'], cite['页签旁「限速」'], cite['航行台「上限 N」']),
      '- **临修后（字段映射示例，MAIN337）**：FieldPatch337 实测 0.6666 → 0.8333，显示 83%，上限按同一公式为 175 m/s。去向框伤情行随之写「右推进限功，出力 83%」；画面不另出图。',
      '- **委托**：青禾至石脊食品直运，青禾地表港 → 石脊矿港，8 U（%s、%s、%s）。这条航道经过无人区，属于 Ⅲ 级（%s），正式中弹只在 Ⅲ 级出现（%s）。' % (cite['委托'], cite['委托航线'], cite['两批 = 8 U'], cite['青禾—石脊航道经过无人区'], cite['正式中弹只在 Ⅲ']),
      '- **截击点（设计例）**：现装首版在交付地的进近边界发现截击艇（%s）。那时最近的安全港通常就是交付地，用不上「停靠近港后再继续委托」。所以本样板把截击点放在无人区中途，这与 ART-UI-09 route-helm 待定项 4 是同一个问题。按目录坐标，航路中点离远望站最近，其次是启明港，再次是石脊矿港（%s）；直线距离仍然留空。' % (cite['首版截击点：合同目的地进近边界'], cite['港口坐标']),
      '- **港口**：远望站是空间站，没有船坞；启明港有船坞，是首个彻修港（%s）；石脊矿港是交付地，没有船坞。' % cite['首个彻修港'], '',
      '## 防止选错港（MAIN337 先修）', '',
      '- **同一组词**：船坞一列只写「有船坞」或「无船坞」。初稿写的是「可彻修 / 无船坞」，两边用词不同，读不出是同一件事。',
      '- **都是安全港**：列表标题「可安全停靠」，远望站行内只写「最近」，「交付地」紧跟石脊矿港；用实际地点名，三行按距离由近到远（p0r1 改）。',
      '- **默认不改航**：去向框打开时选中交付地。现装里 C 的意思是「沿原航线继续」，连按两次 C 仍是这个结果。改去最近安全港或有船坞的港，必须先选中那一行。初稿默认选中最近安全港，连按两次 C 就会直接改航去远望站。',
      '- **两个目的地分开**：航行台大字只写导航目的地；导航去别处时，「导航接管」旁另起一行写「交付地 石脊矿港」。两者相同时只写一个。',
      '- **停靠近港不说可卸货**：现装停靠通知在任何港都写「可卸货结算」，在近港会让人以为已经到了交付地；这里改为「已停靠 · 委托未交付」。', '',
      '## 各刻', '', '| 刻 | 画面 | 底图（实拍） | 主动作 | 本刻画了什么 |', '|---|---|---|---|---|',
      '| 1 已脱离截击艇 | 原图引用 `%s720/e4-clear.png` 与 `1080/e4-clear.png` | ART-UI-04 p0r2 | 导航接管　C | 不改；推进受损时，C 打开去向框 |' % P0R2F,
      '| 2 去向 | `k2-contract`（打开时）/ `k2-near` / `k2-yard`（p0r1 换） | p0r2 e1（停船驾驶座） | 随选中行：继续前往石脊矿港　C / 导航前往远望站　C / 导航前往启明港　C | 去向框（新），列表标题「可安全停靠」；截击艇目标框去掉；航行台目的地为石脊矿港，直线距离留空，「上限 170」，「限速」 |',
      '| 3 导航前往远望站 | `k3-near`（启明港线：`k3-yard`） | flight274 28-01（量子巡航去远望站） | —（X 可交回手动） | 航行台「交付地 石脊矿港」（新）；航时和直线距离留空；「限速」 |',
      '| 4 交回手动 | `k4-manual` | p0r2 e2b（手动 120 m/s） | 导航接管　C | 脱离框去掉；航行台「C 接管」（取自 29-00，像素同位）、右上按钮行（e5）与「导航接管　C」（29-00）；交付地一行；「上限 170」 |',
      '| 5 导航重新接管 | 同 `k3-near` | — | — | 仍去远望站，不再问去向 |',
      '| 4′ 交回手动（启明港线） | `k4-manual-yard`（p0r1 补画） | p0r2 e2b（手动 120 m/s） | 导航接管　C | 同第 4 刻，航行台大字为启明港，交付地一行 |',
      '| 5′ 重新接管（启明港线） | 同 `k3-yard` | — | — | 仍去启明港；到港后的彻修报价见 ART-UI-10 船坞报价 |',
      '| 6 停靠远望站 | `k6-docked` | flight274 29-05（停靠远望站） | 启航　C | 停靠条：目的地为石脊矿港，货舱 8 / 24 U；条宽随港名加宽；通知「已停靠 · 委托未交付」（新）；航行台目的地为石脊矿港 |',
      '| 7 继续前往石脊矿港 | `k7-contract` | flight274 28-01 | — | 导航目的地即交付地，只写一个；航时和直线距离留空 |', '',
      '## 字段映射', '', '| 画面元素 | 读什么 | 状态 |', '|---|---|---|',
      '| 去向框标题「已脱离截击艇」 | 截击阶段 await（遭遇框同句，%s） | 现装 |' % cite['遭遇框：已脱离截击艇 + 导航接管 C（travel）'],
      '| 「右推进受损，出力 67%」 | `ship_drive.<侧>.capacity` < 1 的一侧，取整同 F3 读数；临修后（`patched`）写「右推进限功，出力 83%」 | 新（显示） |',
      '| 去向行：港名 | 候选港：可安全抵达且可停靠（E335-01），由近到远；只列三项：最近安全港、最近的有船坞港、交付地，重合时合并；其余港口仍在「航线与船务」 | 新 |',
      '| 列表标题「可安全停靠」 | 说明列出的港都满足 E335-01，可安全抵达且可停靠 | 新（p0r1） |',
      '| 行内「最近」「交付地」 | 候选第一项；`contract_terms.destination` | 新 |',
      '| 行内「有船坞」「无船坞」 | 港口服务能力表（现装没有；启明先提供彻修） | 新 |',
      '| 行内「直线 ＿」 | 从当前位置到该港的直线距离，算法同航行台 `S.Distance`；本样板留空 | 新，待接 |',
      '| 主动作「导航前往〈港〉　C」/「继续前往石脊矿港　C」 | 选中行；打开时选中交付地 | 新 |',
      '| 航行台目的地大字 | `S.Destination` = 导航目的地（%s） | 现装 |' % cite['航行台目的地大字'],
      '| 航行台「交付地 石脊矿港」 | `contract_terms.destination`，只在与导航目的地不同时出现；位置在接管标右侧，字号和颜色同目的地类型（%s） | 新 |' % cite['航行台目的地类型'],
      '| 航行台接管标「C 接管 / 导航接管」 | 现装（%s）；去向框打开时与遭遇框一样不画（%s） | 现装 + 新（隐藏条件） |' % (cite['航行台接管标'], cite['遭遇占用航行台时不画 C 接管']),
      '| 航行台「至进近点 约 ＿ 秒」「直线 ＿」 | 新航线的计划时长与直线距离；本样板留空 | 现装字段，值待接 |',
      '| 航行台「上限 170」、页签旁「限速」 | `PropulsionLimit` < 180 | 现装 |',
      '| 停靠条「停靠 / 目的地 / 货舱」 | `Dock`、`UI.Destination`（去向清除后回到交付地）、货舱在位 / 容量（%s、%s） | 现装 |' % (cite['停靠条「目的地」'], cite['停靠条「货舱」']),
      '| 通知「已停靠 · 委托未交付」 | 停靠港不是交付地时替代 `notice.docked`（现装在任何港都写「可卸货结算」，%s） | 新 |' % cite['停靠通知（任何港同一句）'], '',
      '## 按钮与命令', '', '| 控件 | 键 | 何时 | 命令 | 结果 |', '|---|---|---|---|---|',
      '| 遭遇框「导航接管　C」 | C | 截击 await、推进受损 | `travel` → 打开去向框（新），选中交付地；推进完好时照旧续航 | 进入第 2 刻 |',
      '| 去向行 | 鼠标、Tab + Enter | 去向框 | `divert:select:<港>`（新，只改选中） | 主动作文字随之变化 |',
      '| 去向框主动作 | C、鼠标、Enter | 去向框 | `divert:<港>`（新）：写 `voyage.diversion.port`，导航目的地改为该港，`travel`；选交付地时不写 diversion，直接续航 | 第 3 刻或第 7 刻 |',
      '| 右上「制动 · X」 | X | 导航中 | `stop`（现装），切回手动，并给出 `notice.manual_back`（%s） | 第 4 刻；diversion 不变 |' % cite['切回手动通知'],
      '| 右上「导航接管　C」 | C | 手动 | `travel`（现装，%s）：有 diversion 时去 diversion 港，不再问去向 | 第 5 刻（启明港线 5′） |' % cite['手动时右上「导航接管　C」'],
      '| 停靠条「启航　C」 | C | 停靠在 diversion 港 | `travel`（现装，%s）：停靠时清除 diversion，导航目的地回到交付地 | 第 7 刻；到交付地才结算 |' % cite['停靠条「启航　C」'], '',
      '## 留空（还没有来源）', '', '- 去向行的直线距离；第 3、7 刻航行台的「至进近点 约 ＿ 秒」和「直线 ＿」（新航线的计划时长、距离）；没有费用项，彻修报价仍在 ART-UI-10 船坞报价页。', '',
      '## 给 Codex 的接口与待定', '',
      '1. **去向框触发**：截击 await 时，若任一侧 `capacity` < 1 或 `breached`，C 打开去向框，选中交付地，不直接 `travel`。框打开时航行台不画接管标，与遭遇框同理。',
      '2. **候选港**：按 E335-01，可安全抵达且可停靠，由近到远；只列三项，重合时合并。安全判据和可达性由工程定。',
      '3. **港口服务能力**：「有船坞 / 无船坞」需要港口表字段，首版只有启明港有船坞。',
      '4. **存档**：新增 `voyage.diversion {port}`（名称由工程定）。`contract_terms` 不变，结算只在交付地。截击存档目前校验签约航线（%s），改航后的航线需要被接受。现装只在停港时改目的地（%s）。' % (cite['截击存档校验签约航线'], cite['现装只在停港时改目的地']),
      '5. **清除时机**：在 diversion 港停靠即清除；途中交回手动、读档都不清。',
      '6. **航行台交付地行**：新增 `S.ContractDestination`，与 `S.Destination` 不同时才画。',
      '7. **停靠通知**：停靠港不是交付地时用「已停靠 · 委托未交付」。',
      '8. **截击点**：首版在交付地进近边界；要让「近港停靠后继续委托」成立，需要中途出量子的相遇点，与 ART-UI-09 route-helm 待定项 4 一并定。',
      '9. **距离与航时**：去向行的直线距离可用航行台同一算法；航时等航线规划后再给。',
      '10. **临修**：MAIN337 已接手动临修（手中件优先、装上才消耗、恢复一半损失、破口保留）。去向框只读结果（出力与是否临修），不提供临修入口；临修仍在检修台，现有机器人与备件柜照用。', '',
      '## 已有画面（直接引用，不重画）', '', '| 文件 | SHA256 | 用途 |', '|---|---|---|'] + [
      '| `%s%s/e4-clear.png` | `%s` | 第 1 刻已脱离截击艇 |' % (P0R2F, r, sha(rp(P0R2F + r + '/e4-clear.png'))) for r in ('720', '1080')] + [
      '| `%sART-UI-10-damaged-return-v1/staging-yardquote/` | SHA256SUMS `%s` | 去启明港后的彻修报价 |' % (GA, sha(rp(GA + 'ART-UI-10-damaged-return-v1/staging-yardquote/SHA256SUMS.txt'))),
      '| `%sART-UI-11-emergency-return-v1/staging-p0/player/` 中 10 张 | SHA256SUMS `%s`；逐张见 `reuse.json` | 第 3、4、6、7 刻与启明港线第 3 刻，未改 |' % (GA, sha(rp(GA + 'ART-UI-11-emergency-return-v1/staging-p0/SHA256SUMS.txt'))), '',
      '底图来源与 SHA 见 `inputs.json`（`baseCaptures`），每帧逐项修改见 `data/frames.json`（`edits`）。', '',
      '## 核对', '',
      '`er-check.json` %d 项全过，其中出帧检查与浏览器检查各算一项。' % len(run),
      '- 出帧检查（`data/er-build-check.json`，%d 项）：修改框外像素与实拍相同；航行台字形重绘偏差不超过 2 px；去向框位置同现装遭遇框。' % B['checks'],
      '- 浏览器检查（`data/er-shots.json`，%d 项）：720p / 1080p 用真实按键和鼠标走完三段；连按两次 C 不改航；Tab 顺序正确。' % SH['checks'],
      '- 其余各项：每张卡片与关键帧逐像素相同；本包自有帧恰为 p0r1 改过或补画的 8 张，复用的 10 张与 staging-p0 逐字节相同；引用的冻结包逐字节完好；%d 处现装事实仍在源码中；玩家图不含说明词。' % len(CITES)]
open(os.path.join(W, 'er-fields.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join(md))
open(os.path.join(W, 'README-package.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join([
    '# ART-UI-11 · 带伤紧急返港驾驶交互（staging-p0r1）', '',
    'p0r1：去向框加列表标题「可安全停靠」，远望站行内只写「最近」，不再暗示另外两港不安全；补画启明港线的交回手动。只放改过或补画的关键帧，其余从 staging-p0 原路径读取（`reuse.json`）。', '',
    '截击结束后按 C：右推进受损时先选去向。最近安全港、有船坞的港和交付地用实名并列，船坞写在同一列；打开时选中交付地，连按 C 不会误改航。航行台把导航目的地与交付地分开写。途中交回手动再接管，去向保留；在没有船坞的最近安全港停靠后，委托和货物仍在，启航继续前往交付地。', '',
    '- `emergency-sample.html`：可点短样，与 `player/` 放在一起打开；第 1 刻按原路径读取 ART-UI-04 p0r2 的 e4 图。键：C、X、Tab / Enter、鼠标。`?r=720|1080&card=1` 只显示画面。',
    '- `player/`：p0r1 自有 4 张关键帧 × 720p / 1080p（去向框三张、启明港线交回手动一张），无标注；其余 10 张在 `../staging-p0/player/`。`er-p0r1-对照.png`：p0 / p0r1 对照与启明港线，审阅板。',
    '- `er-fields.md`：情境、七刻、字段与按钮映射、留空项、给 Codex 的接口。`data/`、`er-check.json`、`inputs.json`、`source/`。', '',
    '没有改 Unreal、存档或任何冻结包。']))
files = {'README.md': os.path.join(W, 'README-package.md'), 'er-fields.md': os.path.join(W, 'er-fields.md'), 'emergency-sample.html': os.path.join(W, 'emergency-sample.html'),
         'er-p0r1-对照.png': os.path.join(W, 'er-p0r1-对照.png'), 'reuse.json': os.path.join(W, 'reuse.json'), 'er-check.json': os.path.join(W, 'er-check.json'), 'inputs.json': os.path.join(W, 'inputs.json'),
         'data/frames.json': os.path.join(W, 'data', 'frames.json'), 'data/sample-states.json': os.path.join(W, 'data', 'sample-states.json'),
         'data/er-build-check.json': os.path.join(W, 'er-build-check.json'), 'data/er-shots.json': os.path.join(W, 'shots', 'er-shots.json')}
for n in own: files['player/' + n] = os.path.join(W, 'player', n)
for n in sorted(os.listdir(SRC)): files['source-p0r1/' + n] = os.path.join(SRC, n)
assert len([f_ for f_ in files if f_.startswith('player/')]) == 8
assert not os.path.exists(PKG), 'staging-p0r1 exists'
tmp = PKG + '.partial'; shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
for rel_, s_ in files.items():
    dst = os.path.join(tmp, *rel_.split('/')); os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copyfile(s_, dst)
open(os.path.join(tmp, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(tmp, *r_.split('/'))), r_) for r_ in sorted(files)))
for i in range(6):
    try: os.rename(tmp, PKG); break
    except OSError: time.sleep(3)
for line in open(os.path.join(PKG, 'SHA256SUMS.txt'), encoding='utf-8').read().splitlines():
    hh, rel_ = line.split('  ', 1); assert sha(os.path.join(PKG, *rel_.split('/'))) == hh, rel_
size = sum(os.path.getsize(os.path.join(dp, f_)) for dp, _, fs in os.walk(PKG) for f_ in fs)
print('PACKAGE', PKG, 'files', len(files) + 1, '%.1f MB' % (size / 1e6), 'checks', len(run), 'SHA256SUMS', sha(os.path.join(PKG, 'SHA256SUMS.txt')))
