# ART-UI-14 quantum chain staging-p0 (Claude, MAIN438): data step. Checks the source hashes of the contract, anchors the installed presentation facts the
# sample redraws (phase keys, mode words, the helm instrument's transit layout, the exterior readout, FSnapshot / FCursor), reads the frozen references
# and fixture.json, and writes <work>/quantum.json. Nothing is invented: installed facts carry their line; the planned read-only fields stay planned.
# Usage: python qc_prep.py <游戏 root> <work dir>
import sys, os, json, hashlib
ROOT, W = sys.argv[1:3]; HERE = os.path.dirname(os.path.abspath(__file__)); LAB = os.path.join(ROOT, 'Starship-Unreal-Lab'); SRC = 'Plugins/WayfarerRuntime/Source/WayfarerRuntime/'
lab = lambda rel: os.path.join(LAB, *rel.split('/')); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
CONP = 'Docs/ArtContracts/ART-UI-14-quantum-chain-main438.json'; CON = json.load(open(lab(CONP), encoding='utf-8')); A = {}
# The contract names its source by SHA. Engineering started MAIN439 on three of those files while this sample was built and kept the contract's
# versions in Automation/Evidence/Quantum439/source-before: the sample is anchored on the contract's version (by SHA) and records what moved since.
BASE, MOVED = {}, {}
for rel, h in CON['sourceHashes'].items():
    cur = lab(rel); alt = lab('Automation/Evidence/Quantum439/source-before/' + '/'.join(rel.split('/')[-2:]))
    if sha(cur) == h: BASE[rel] = cur
    else: assert os.path.exists(alt) and sha(alt) == h, ('no file with the SHA of the contract', rel); BASE[rel] = alt; MOVED[rel] = {'contractSha256': h, 'currentSha256': sha(cur), 'anchoredOn': os.path.relpath(alt, LAB).replace(os.sep, '/')}
rd = lambda rel: open(BASE.get(rel, lab(rel)), encoding='utf-8').read(); NOW = lambda rel: open(lab(rel), encoding='utf-8').read()
for r in CON['references']: assert sha(os.path.join(ROOT, *r['path'].split('/'))) == r['sha256'], ('reference changed', r['path'])
def need(key, rel, s):
    t = rd(rel); assert s in t, (key, s); A[key] = {'file': rel, 'line': t[:t.index(s)].count('\n') + 1, 'text': s}
H, TP, ST, I225, UI, INS, CP = SRC + 'Public/WayfarerTransitPresentation.h', SRC + 'Private/WayfarerTransitPresentation.cpp', SRC + 'Private/WayfarerStellarTransit.cpp', SRC + 'Private/WayfarerInterface225.cpp', SRC + 'Private/WayfarerUIPresentation.h', SRC + 'Private/WayfarerInstrument225.h', SRC + 'Private/WayfarerInterfaceCopy225.inl'
need('cues', H, 'enum class ECue : uint8 { None, ChargeStarted, CruiseStarted, ExitStarted, Interrupted, ExitCompleted };'); need('snapshotFields', H, 'bool HasTransit=false,Valid=true,Suspended=false,ShowQuantum=false,Animate=false,AllowCues=false;')
need('snapshotPhase', H, 'FString Phase=TEXT("inactive"),Control=TEXT("none"),View=TEXT("external"),BlockReason;'); need('snapshotProgress', H, 'double ElapsedSeconds=0,PhaseSeconds=0,PhaseDurationSeconds=0,PhaseProgress=0;')
need('cursorPoll', TP, 'const bool Deliver=Epoch==S.Epoch&&View==S.View&&Sequence!=S.Sequence&&S.AllowCues;'); need('views', TP, 'R.View=External?TEXT("external"):Seated?TEXT("cockpit"):TEXT("interior");')
need('quantumPhases', TP, 'bool Quantum(const FString& Phase){return Phase==TEXT("charge")||Phase==TEXT("cruise")||Phase==TEXT("exit");}'); need('showQuantum', TP, 'R.ShowQuantum=Healthy&&Quantum(R.Phase);'); need('animate', TP, 'R.Animate=R.ShowQuantum&&!R.Suspended;')
need('allowCues', TP, 'R.AllowCues=Healthy&&!R.Suspended;'); need('suspended', TP, 'R.Suspended=Blocked()||!Panel.IsEmpty();'); need('blockReasons', TP, 'else if(R.Suspended)R.BlockReason=ReportOpen?TEXT("report"):Paused?TEXT("paused"):TEXT("panel");')
need('cueEdges', TP, 'else if(Before.Phase==TEXT("exit")&&After.Phase==TEXT("orbital_arrive"))EmitPresentationCue(ECue::ExitCompleted);'); need('noCueOnLoad', TP, '// continuous state silently. No synthetic charge/exit event on load.'); need('viewChangeClears', TP, 'if(External!=IsExternal||Seated!=IsSeated)ClearPresentationCue();')
need('phaseKeys', ST, 'if(!Valid(P,S))return TEXT("invalid");if(!S.Running&&S.Elapsed!=P.Duration())return TEXT("manual");if(!S.Offset.IsNearlyZero(.001))return TEXT("rejoin");if(S.Elapsed==P.Duration())return TEXT("local_approach_ready");')
need('oldEscapeSeconds', ST, 'P.EscapeSeconds=Surface?45.:20.;P.ApproachSeconds=WFCatalog::IsSurface(Destination)?45.:20.;')
need('segment', I225, 'R.Segment=S0.Elapsed<P.EscapeSeconds?TEXT("depart"):S0.Elapsed<P.EscapeSeconds+P.Route.Duration()?TEXT("quantum"):TEXT("approach");'); need('eta', I225, 'R.Eta=FMath::Max(0.,FMath::CeilToDouble(P.Duration()-S0.Elapsed));R.Progress=FMath::Clamp(S0.Elapsed/FMath::Max(.001,P.Duration()),0.,1.);')
need('modeQuantum', I225, 'if(R.ModeId==TEXT("quantum_charge"))R.Mode=TEXT("量子充能");if(R.ModeId==TEXT("quantum_cruise"))R.Mode=TEXT("量子航行");if(R.ModeId==TEXT("quantum_exit"))R.Mode=TEXT("量子退出");')
need('modeWords', I225, 'R.ModeId==TEXT("orbital_depart")?TEXT("离港爬升"):R.ModeId==TEXT("orbital_approach")?TEXT("轨道进近"):R.ModeId==TEXT("local_approach_ready")?TEXT("当地进近"):R.ModeId==TEXT("terminal_hold")?TEXT("终端暂缓"):R.ModeId==TEXT("paused")?TEXT("暂停"):TEXT("手动待命");')
need('modeSave', I225, 'if(R.ModeId==TEXT("save_failed"))R.Mode=TEXT("保存暂停");'); need('pauseHidesEta', I225, 'Check(TEXT("pause removes advancing ETA"),R.Eta<0&&!R.Quantum&&R.ModeId==TEXT("paused"));')
need('exteriorReadout', UI, 'FString Result=S.Destination+TEXT("  ·  ")+S.Mode+TEXT("\\n");'); need('exteriorEta', UI, 'if(S.DynamicVisible && S.Eta>=0)Result+=TEXT("至进近点 ");'); need('compactFlight', UI, 'return InstrumentFirst && Pilot && !S.Docked;')
need('instrumentDesign', INS, '// Three real Slate layouts at the author\'s 1024 x 512 design resolution.'); need('instrumentChip', INS, 'Line(516,20,516,492,Rule);Chip(20,18,250,60,S.Mode,38,')
need('instrumentEta', INS, 'Text(20,104,TEXT("至进近点 约"),28,Dim,260);Text(20,164,FString::Printf(TEXT("%.0f 秒"),S.Eta),96,Main,270);Text(300,104,TEXT("全程"),28,Dim,188);Box(300,146,188,14,Rule);Box(300,146,188*S.Progress,14,Teal);')
need('instrumentDestination', INS, 'Text(540,50,S.Destination,56,Main,310);Text(1004,50,S.DestinationType,26,Sub,140,true);'); need('instrumentTakeover', INS, 'Chip(540,92,220,44,S.Auto?TEXT("导航接管"):TEXT("C 接管"),28,S.Auto,false);')
need('instrumentLegs', INS, 'const TCHAR* Legs[]={TEXT("离港"),TEXT("量子"),TEXT("进近")};'); need('instrumentLegBoxes', INS, 'if(!S.Docked)for(int I=0;I<3;I++){Box(540+I*156,240,150,48,I==Current?Teal:Rule);Text(551+I*156,264,Legs[I],28,I==Current?Bg:Sub,128);}')
need('instrumentColours', INS, 'const auto Bg=Ink(TEXT("08141A")),Rule=Ink(TEXT("24404A")),Dim=Ink(TEXT("5E777C")),Main=Ink(TEXT("E8EFEC")),Sub=Ink(TEXT("A9BCBA")),Teal=Ink(TEXT("5ED3C5")),Warn=Ink(TEXT("FF9A4D")),Error=Ink(TEXT("FF625A"));')
need('instrumentDocked', INS, 'if(S.Docked)Text(540,112,TEXT("下一程"),30,Dim,464);'); need('copySaveFailed', CP, '{TEXT("hud.alert.save_failed"),TEXT("保存未成功，航行已暂停；按 C 重试保存并继续。"),TEXT("保存失败 · 航行已暂停")},')
need('copyTakeover', CP, '{TEXT("page.route.btn_takeover"),TEXT("导航接管 · C"),TEXT("导航接管")},'); need('copyDepart', CP, '{TEXT("page.route.btn_depart"),TEXT("导航接管 · C"),TEXT("启航")},'); need('copyRetry', CP, 'TEXT("重试保存")},'); need('copyStop', CP, '{TEXT("page.route.btn_stop"),TEXT("制动 · X"),TEXT("制动")},')
# ---- frozen references the sample points at (never copied)
GA = 'Starship-Interior/artifacts/gameplay-art/'; FL = GA + 'ART-FLIGHT-01-flight-visuals-v1/staging-p1/'; HP = GA + 'ART-UI-07-helm-projection-v1/staging-p0/'; EFF = json.load(open(os.path.join(ROOT, *(FL + 'effects.json').split('/')), encoding='utf-8')); VW = json.load(open(os.path.join(ROOT, *(HP + 'backdrops/views.json').split('/')), encoding='utf-8'))
def res(rel): p = os.path.join(ROOT, *rel.split('/')); return {'path': rel, 'sha256': sha(p), 'bytes': os.path.getsize(p)}
TEX = {k: res(FL + 'textures/' + k + '.png') for k in ('T_FX_SheathFlow', 'T_FX_Streak', 'T_FX_Ring', 'T_FX_Mote', 'T_FX_ExitBurst', 'T_FX_InterruptBurst')}; FBX = {os.path.basename(v['fbx'])[:-4]: res(FL + v['fbx']) for v in EFF['effects'].values()}
FX = json.load(open(os.path.join(HERE, 'fixture.json'), encoding='utf-8')); PL = list(CON['adapter']['planned'])
for r in FX['routes'].values(): assert set(r['planned']) <= set(PL) and r['sampleClockSeconds']['depart'] + r['sampleClockSeconds']['charge'] < 10, 'fixture: planned fields only, quantum under 10 s after leaving'
# what engineering has added since the contract (MAIN439, in progress): read-only leg fields on the snapshot
hdr = NOW(H); ENG = {k: (k in hdr) for k in ('QuantumLegIndex', 'QuantumLegCount', 'QuantumLegProgress', 'QuantumLegRemainingSeconds')}
D = {'task': 'ART-UI-14 quantum chain staging-p0 (MAIN438)', 'contract': {'path': 'Starship-Unreal-Lab/' + CONP, 'sha256': sha(lab(CONP))}, 'gameplayEnabled': False,
     'installed': {'design': [1024, 512], 'colours': {'bg': '#08141A', 'rule': '#24404A', 'dim': '#5E777C', 'main': '#E8EFEC', 'sub': '#A9BCBA', 'teal': '#5ED3C5', 'warn': '#FF9A4D', 'error': '#FF625A'},
                   'modes': {'docked': '停靠', 'orbital_depart': '离港爬升', 'quantum_charge': '量子充能', 'quantum_cruise': '量子航行', 'quantum_exit': '量子退出', 'orbital_approach': '轨道进近', 'local_approach_ready': '当地进近', 'manual': '手动待命', 'paused': '暂停', 'terminal_hold': '终端暂缓', 'save_failed': '保存暂停'},
                   'legs': ['离港', '量子', '进近'], 'copy': {'etaLabel': '至进近点 约', 'etaUnit': '秒', 'whole': '全程', 'auto': '导航接管', 'takeover': 'C 接管', 'depart': '启航', 'retry': '重试保存', 'stop': '制动', 'next': '下一程', 'saveAlert': '保存失败 · 航行已暂停', 'exteriorEta': '至进近点 '},
                   'seatScreen1080': VW['seat-1080.jpg']['screenPolygon'], 'seatPanes1080': VW['seat-1080-obj.png']['panes1080'], 'chasePlate1080': VW['chase-1080.jpg']['filledRects'][2], 'tints': EFF['colors'], 'oldRulesNotUsed': CON['legacyOverrides']},
     'plannedFields': CON['adapter']['planned'], 'fixture': FX['routes'], 'textures': TEX, 'meshes': FBX, 'effects': {k: {'kind': v['kind'], 'fbx': v['fbx'], 'emissive': v.get('emissive'), 'tint': v.get('tint')} for k, v in EFF['effects'].items()}, 'oneShotsFrozen': EFF['stateMapping']['oneShots'], 'levelsFrozen': EFF['levels'],
     'references': CON['references'] + [res(HP + 'backdrops/views.json')], 'sourceFiles': CON['sourceHashes'], 'sourceMovedSinceContract': MOVED, 'engineeringFieldsSeenNow': ENG, 'clockNote': json.load(open(os.path.join(HERE, 'fixture.json'), encoding='utf-8'))['clockNote'], 'source': A}
os.makedirs(W, exist_ok=True); json.dump(D, open(os.path.join(W, 'quantum.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('QC_PREP anchors', len(A), 'textures', len(TEX), 'meshes', len(FBX))
