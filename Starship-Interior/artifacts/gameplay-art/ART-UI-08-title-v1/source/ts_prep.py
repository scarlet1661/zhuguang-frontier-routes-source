# ART-UI-08-TITLE (Claude, MAIN315): the desktop title page of 逐光：边境航线 - the Kestrel parked in the hangar, the game name, and only
# the actions the installed client can wire: start or continue (the 'resume' command), the reduced-motion switch, report a problem
# (F8), quit. Writes work/title.json and copies the reused assets into work/:
# - the key art: the engine's own capture of the Kestrel in 启明港's cargo hangar (LightingPreview 2026-10-24 'Current', DX12 /
#   Lumen, no HUD), by SHA;
# - the font: Starship-Interior/Assets/fonts/NotoSansSC.ttf (OFL; the client's startup-error font), referenced, not embedded;
# - the words: installed copy and load results, each asserted with its line - what a load can end in (new / primary / backup /
#   protected newer / protected unverified), the one line a recoverable save carries (LastLoadedSituation, from primary or backup
#   only), and the startup-error modal; the situation shown under 继续航程 is the one the MAIN314 Shipping run recorded at 远望.
# Usage: python ts_prep.py <游戏 root> <work dir>
import sys, os, json, re, hashlib, shutil
ROOT, W = sys.argv[1:3]
LAB = os.path.join(ROOT, 'Starship-Unreal-Lab'); SRC = 'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/'
lab = lambda rel: os.path.join(LAB, *rel.split('/'))
rd = lambda rel: open(lab(rel), encoding='utf-8').read()
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
lineno = lambda text, s: text[:text.index(s)].count('\n') + 1
SOURCE = {}
def need(key, rel, s):
    t = rd(rel); assert s in t, (key, s); SOURCE[key] = [rel, lineno(t, s)]; return t
# ---------- the installed title page and what a load can end in ----------
need('menu', SRC + 'WayfarerClientHUD.cpp', 'if(G.Paused){Line(Body,TEXT("逐光：边境航线"),30);if(!G.LastLoadedSituation.IsEmpty())Line(Body,TEXT("上次：")+G.LastLoadedSituation,17);')
need('menuResume', SRC + 'WayfarerClientHUD.cpp', 'Cmd(Body,G.Started?TEXT("继续游戏"):TEXT("进入游戏"),TEXT("resume"));')
need('menuMotion', SRC + 'WayfarerClientHUD.cpp', 'Button(Motion->Reduced?TEXT("减少动态效果：开"):TEXT("减少动态效果：关"),[this](){SetReducedMotion(!Motion->Reduced,true);Rebuild();})')
need('menuQuit', SRC + 'WayfarerClientHUD.cpp', 'Cmd(Body,TEXT("保存并退出"),TEXT("quit"));Cmd(Body,TEXT("报告问题 · F8"),TEXT("report"));')
need('menuFont', SRC + 'WayfarerInterfaceCopy225.inl', '{TEXT("menu.font"),TEXT("本游戏使用 HarmonyOS Sans 字体\\nCopyright 2021 Huawei Device Co., Ltd."),')
need('lastLine', SRC + 'WayfarerInterfaceCopy225.inl', '{TEXT("menu.last"),TEXT(""),TEXT("上次：{situation}")},')
need('situation', SRC + 'WayfarerGameRuntime.cpp', 'Game->LoadedResumeNoticePending=Save->LoadKind==TEXT("primary")||Save->LoadKind==TEXT("backup");if(Game->LoadedResumeNoticePending)Game->LastLoadedSituation=WFUI225::Read(*Game).Situation;Game->Message=Save->Warning;')
need('docked', SRC + 'WayfarerInterfaceCopy225.inl', '{TEXT("hud.sit.docked"),TEXT("K / 01 · "),TEXT("{port} · 已停靠")},')
need('loadNew', SRC + 'WayfarerSaveStore.cpp', 'LoadKind=TEXT("new");')
need('loadPrimary', SRC + 'WayfarerSaveStore.cpp', 'if(auto D=Decode(Text)){LoadKind=TEXT("primary");return D;}')
need('loadBackup', SRC + 'WayfarerSaveStore.cpp', 'if(auto D=Decode(Text)){LoadKind=TEXT("backup");StatusCode=TEXT("backup");Warning=TEXT("已载入最近一份完整备份，原文件保留。");return D;}')
need('loadNewer', SRC + 'WayfarerSaveStore.cpp', 'ReadOnly=true;StatusCode=TEXT("newer");LoadKind=TEXT("protected");Warning=TEXT("存档来自较新版本，原文件已保护。");return FWayfarerSession::Initial();')
need('loadUnverified', SRC + 'WayfarerSaveStore.cpp', 'ReadOnly=true;StatusCode=TEXT("unverified");LoadKind=TEXT("protected");Warning=TEXT("存档无法校验，已停止写入。");return FWayfarerSession::Initial();')
need('readOnlyResume', SRC + 'WayfarerGameplay.cpp', 'if(Session.ReadOnly)Message=TEXT("存档已保护，当前只能查看，进度不会保存。");')
need('startupModal', SRC + 'WayfarerClientHUD.cpp', 'TEXT("无法启动游戏\\n")+WFUI226::Copy(TEXT("modal.startup.generic"),{{TEXT("code"),WFUI226::ErrorCode(Message,true)}})+TEXT("\\n")+WFUI226::Copy(TEXT("modal.startup.keep_save"))')
need('startupGeneric', SRC + 'WayfarerInterfaceCopy226.inl', '{TEXT("modal.startup.generic"),TEXT(""),TEXT("游戏数据不完整（代码 {code}）")},')
need('startupKeep', SRC + 'WayfarerInterfaceCopy226.inl', '{TEXT("modal.startup.keep_save"),TEXT("\\n已有存档未被覆盖。"),TEXT("已有存档未被覆盖")},')
need('startupCode', SRC + 'WayfarerInterface226.cpp', 'return (Startup?FString::Printf(TEXT("S%02d"),J):FString::Printf(TEXT("R%02d"),J));')
need('startupFirst', SRC + 'WayfarerInterfaceCopy226.inl', '{TEXT("modal.startup.binding_ship"),TEXT("运行场景缺少船体或空间站绑定。"),TEXT("")},')
need('interfaceFont', SRC + 'WayfarerClientHUD.cpp', 'InterfaceFont=LoadObject<UFont>(nullptr,TEXT("/Game/Wayfarer/Runtime/FreightArt132/HarmonyOSSans.HarmonyOSSans"));')
need('errorFont', SRC + 'WayfarerClientHUD.cpp', 'LoadObject<UFont>(nullptr,TEXT("/Game/Wayfarer/Runtime/UI/NotoSansSCRegular.NotoSansSCRegular"))')
# the MAIN316 entry contract (protected saves: quit, or a read-only preview named as such; backup: one line; credits viewable)
CON = 'Docs/ArtContracts/ART-UI-08-start-menu-main316.md'
need('contractProtected', CON, '| 存档受保护 | 退出；如沿用只读预览，需明确为「只读预览」 | 使用真实保护原因；缺少有效航程时不展示虚构地点、余额或进度 |')
need('contractBackup', CON, '| 已读取有效备份 | 继续航程 | 备份恢复提示一行 |')
need('contractNormal', CON, '| 正常续玩 | 继续航程 | 一行实际停靠港或在途状态 |')
need('contractFields', CON, '以 `FWayfarerSaveStore::LoadKind`（new / primary / backup / protected）、`ReadOnly`、`Warning` 和已加载的会话为准，首页只读这些字段。')
need('contractCredits', CON, '字体声明留在可查看的制作信息里。')
# the startup code of the first modal row: S01 (rows counted from modal.startup.*: title, generic, keep_save, binding_ship ...)
rows = re.findall(r'\{TEXT\("(modal\.startup\.[a-z_]+)"\)', rd(SRC + 'WayfarerInterfaceCopy226.inl'))
code = 'S%02d' % (rows.index('modal.startup.binding_ship') + 1)
# ---------- the situation a recoverable save carries: MAIN314 Shipping, 远望 docked ----------
F314 = 'Automation/Evidence/Flight314/review.json'
f314 = json.load(open(lab(F314), encoding='utf-8'))
loaded = [t for t in f314['views']['1080']['frames']['ledger']['texts'] if t.startswith('已载入 · ')]
assert loaded == ['已载入 · 远望站 · 已停靠'], loaded
situation = loaded[0][len('已载入 · '):]
# ---------- reused assets ----------
ART = 'Automation/Evidence/LightingPreview/20261024-163256-796-Current/'
pv = json.load(open(lab(ART + 'preview.json'), encoding='utf-8'))
assert pv['engineGenerated'] and pv['station'] == 'haven' and (pv['width'], pv['height']) == (1600, 900) and pv['images'][0]['view'] == 'hangar-overview'
os.makedirs(os.path.join(W, 'img'), exist_ok=True)
shutil.copyfile(lab(ART + 'hangar-overview.png'), os.path.join(W, 'img', 'hangar-overview.png'))
FONT = os.path.join(ROOT, 'Starship-Interior', 'Assets', 'fonts')     # referenced by the page as ../../../../Assets/fonts/NotoSansSC.ttf
assert os.path.samefile(os.path.join(W, '..', '..', '..', '..', 'Assets', 'fonts'), FONT)
out = {'source': SOURCE, 'sourceSha256': {rel: sha(lab(rel)) for rel in sorted({v[0] for v in SOURCE.values()})},
       'keyArt': {'file': ART + 'hangar-overview.png', 'sha256': sha(lab(ART + 'hangar-overview.png')), 'preview': ART + 'preview.json', 'renderer': pv['renderer'],
                  'station': pv['station'], 'size': [pv['width'], pv['height']], 'eyeCm': pv['images'][0]['eyeCm'], 'fov': pv['images'][0]['fov'], 'limitation': pv['limitation']},
       'font': {'file': 'Starship-Interior/Assets/fonts/NotoSansSC.ttf', 'sha256': sha(os.path.join(FONT, 'NotoSansSC.ttf')), 'license': 'SIL OFL 1.1 (NotoSansSC-OFL.txt)',
                'installed': 'HarmonyOS Sans (uasset only; no TTF in the repository)'},
       'flight314': F314, 'flight314Sha256': sha(lab(F314)),
       'copy': {'title': '逐光：边境航线', 'start': '开始游戏', 'continue': '继续航程', 'installedEnter': '进入游戏', 'installedContinue': '继续游戏',
                'motionOff': '减少动态效果：关', 'motionOn': '减少动态效果：开', 'report': '报告问题', 'reportKey': 'F8', 'quit': '退出游戏', 'readonlyPreview': '只读预览',
                'credits': '制作信息', 'close': '关闭',
                'fontNotice': ['本游戏使用 HarmonyOS Sans 字体', 'Copyright 2021 Huawei Device Co., Ltd.'],
                'situation': situation, 'backup': '已载入最近一份完整备份，原文件保留。', 'newer': '存档来自较新版本，原文件已保护。', 'unverified': '存档无法校验，已停止写入。',
                'readOnlyResume': '存档已保护，当前只能查看，进度不会保存。', 'startup': '无法启动：游戏数据不完整（代码 %s）。已有存档未被覆盖。' % code, 'startupCode': code}}
json.dump(out, open(os.path.join(W, 'title.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('TS_PREP sources', len(SOURCE), 'situation', situation, 'startup code', code, 'key art', out['keyArt']['sha256'][:12])
