# ART-UI-16 module manufacturing staging-p2 (Claude): data and build step. The rule stand-in of p0 / p1 is gone: the page shows the panel
# snapshots the engineering NullRHI run wrote, through panel-adapter.js. This step reads those snapshots and the engineering page source by SHA,
# asserts every fixed word of the adapter as a line of that source, and takes the preview parameters and mesh of the frozen p1 / model packages.
# Usage: python mf_prep.py <游戏 root> <work dir>
import sys, os, json, hashlib, math, re
ROOT, W = sys.argv[1:3]; HERE = os.path.dirname(os.path.abspath(__file__)); LAB = os.path.join(ROOT, 'Starship-Unreal-Lab'); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
rd = lambda p: open(p, encoding='utf-8').read(); jl = lambda p: json.load(open(p, encoding='utf-8')); UI16 = os.path.dirname(HERE)
def frozen(name, want):
    d = os.path.join(UI16, name); assert sha(os.path.join(d, 'SHA256SUMS.txt')) == want, name
    for l in open(os.path.join(d, 'SHA256SUMS.txt'), encoding='utf-8'): h, f = l.rstrip('\n').split('  ', 1); assert sha(os.path.join(d, f.replace('/', os.sep))) == h, (name, f)
    return d
SHAS = {'staging-p0': '98cbed8dfcf0baef9a9bf157140960d7c4852767a14e8c99203bc2ab66f3b068', 'staging-p1': '1304b5d1b30b2fdf4b1aaf148e10d83ee45db226f008cb006aef8873474bb475', 'candidate-preview-p0': '5d3690135912b773f611e836814703ce71d71faa04fd4252f56efa9f94f5c0b7'}
P1 = frozen('staging-p1', SHAS['staging-p1']); MOD = frozen('candidate-preview-p0', SHAS['candidate-preview-p0']); frozen('staging-p0', SHAS['staging-p0'])
T446 = os.path.join(LAB, 'Tools', 'Manufacturing446'); A = {}
def need(key, f, s):
    t = rd(os.path.join(T446, f)); assert s in t, ('source line not found: read it again', key, s); A[key] = {'file': 'Tools/Manufacturing446/' + f, 'line': t[:t.index(s)].count('\n') + 1, 'text': s}
PC, IN = 'WayfarerManufacturingPanel.cpp', 'WayfarerManufacturing446.inl'
need('viewBase', PC, 'auto View=Make({{"owned",Owned},{"active",Active},{"quoted",false},{"canAct",false},'); need('viewParts', PC, '{"parts",I(M(M(E,"hold"),"parts"),"units")},{"feedback",Feedback}});')
need('viewWorking', PC, 'Set(View,"remaining",I(Job,"remaining"));Set(View,"factoryCost",I(Job,"cost"));'); need('viewInstall', PC, 'Set(View,"caption",Feedback.IsEmpty()?"安装组件":"重试安装");')
need('viewBrowse', PC, 'Set(View,"inputUnits",WFManufacturing::Input);Set(View,"fee",WFManufacturing::Fee);'); need('viewArrivals', PC, 'Set(View,"arrivals",WFManufacturing::Cycles);')
need('viewCaption', PC, 'Set(View,"caption",Quoted?(Feedback.IsEmpty()?"确认制造":"重试制造"):"查看价格");'); need('viewAfterCredits', PC, 'if(Quoted)Set(View,"afterCredits",I(D,"credits")-I(Quote,"price"));')
need('guardReadOnly', PC, 'if(G.Session.ReadOnly)return TEXT("只读存档无法制造或安装。");'); need('guardBusy', PC, 'if(G.Cargo.Busy())return TEXT("搬运车归位后可操作。");'); need('guardRemote', PC, 'if(!G.RemoteServices())return TEXT("请在停靠后操作。");')
need('retryKeepsQuote', PC, 'if(!G.StartManufacturing(Quote)){Feedback=G.Message;return false;}'); need('retryKeepsJob', PC, 'if(!G.InstallManufacturedModule(ExpectedJob)){Feedback=G.Message;return false;}')
need('pageTitle', IN, 'Line(Mid,TEXT("委托加工"),30);'); need('productButtons', IN, 'Id==TEXT("parts")?TEXT("工程配件"):TEXT("冷链组件")'); need('heading', IN, 'Line(Detail,TEXT("冷链组件"),30);'); need('owned', IN, 'Line(Detail,TEXT("已拥有"),22);')
need('ownedAction', IN, 'BenchAction(TEXT("module:profile"),TEXT("查看船舶专长"),'); need('stateLine', IN, 'Phase==TEXT("ready")?TEXT("已完工"):FString::Printf(TEXT("还需完成 %d 段航程"),I(View,"remaining"))')
need('rowParts', IN, 'Row298(Mid,TEXT("自营工程配件"),FString::Printf(TEXT("%d U"),I(View,"parts")));'); need('rowInput', IN, 'Row298(Detail,TEXT("自备配件"),FString::Printf(TEXT("%d U"),I(View,"inputUnits")));'); need('rowFee', IN, 'Row298(Detail,TEXT("制造费"),CR298(I(View,"fee"))')
need('termSentence', IN, 'Line(Detail,TEXT("完成两段航程后，回启明港空舱安装。"),18);'); need('rowAfter', IN, 'if(B(View,"quoted"))Row298(Detail,TEXT("付款后余额"),CR298(I(View,"afterCredits"))')
need('oneCause', IN, 'const FString Cause=Feedback.IsEmpty()?Reason:Feedback;'); need('causeRule', IN, 'if(!Cause.IsEmpty()&&!(Phase==TEXT("working")&&Cause==TEXT("组件制造中。")))Line(BenchActions.ToSharedRef(),Cause,18);')
need('cancel', IN, 'if(B(View,"quoted"))BenchAction(TEXT("module:cancel"),TEXT("取消报价"),'); need('previewAsset', IN, '.AssetPath(TEXT("/Game/Wayfarer/Runtime/Manufacturing/SM_ColdChainComponent.SM_ColdChainComponent"))'); need('previewBoxInMid', IN, '[SNew(SBox).WidthOverride(256).HeightOverride(192)[FactoryPreview446.ToSharedRef()]]')
need('noToast', IN, '// One local failure/guard beside the action, no repeated rules or toast.')
t298 = rd(os.path.join(T446, 'candidate', 'Private', 'WayfarerWorkbench298.inl')); s = 'static FString CR298(int Value){return FString::Printf(TEXT("%d CR"),Value);}'; assert s in t298; A['cr298'] = {'file': 'Tools/Manufacturing446/candidate/Private/WayfarerWorkbench298.inl', 'line': t298[:t298.index(s)].count('\n') + 1, 'text': s}
AD = rd(os.path.join(HERE, 'panel-adapter.js')); words = set(re.findall(r"'([^']*[一-鿿][^']*)'", AD)); allowed = {'冷链组件', '已拥有', '查看船舶专长', '已完工', '还需完成 ', ' 段航程', '自营工程配件', '自备配件', '制造费', '完成两段航程后，回启明港空舱安装。', '付款后余额', '组件制造中。', '取消报价'}
assert words == allowed, ('the adapter carries a word that is not a literal of the engineering page, or misses one', words ^ allowed)
RUN = os.path.join(LAB, 'Automation', 'Evidence', 'Manufacturing446', 'native', '20261111-094539-352293'); RP = jl(os.path.join(HERE, 'replay.json')); SNAP = {}
for n in RP['snapshots']: p = os.path.join(RUN, n + '.json'); SNAP[n] = {'sha256': sha(p), 'view': jl(p)}
PJ = jl(os.path.join(RUN, 'panel.json')); assert PJ['passed'] is True and all(c['passed'] for c in PJ['checks']) and PJ['personalSaveAccessed'] is False
for m in RP['moves'] + RP['steps']: assert m['from'] in SNAP and m['to'] in SNAP, m
J = PJ['finalState']['journal']; i0 = J.index('冷链组件已开始制造。'); AWAY = next(x for x in J[i0:] if x.startswith('自由航次：前往'))[len('自由航次：前往'):]; assert AWAY == '麦穗站' and J.index('冷链配置已安装。') > i0
D1 = jl(os.path.join(P1, 'manufacturing.json')); MAN = jl(os.path.join(MOD, 'manifest.json')); MESH = jl(os.path.join(MOD, 'data', 'preview-mesh.json')); B = MAN['boundsCm']
D = {'task': 'ART-UI-16 module manufacturing staging-p2 (display adapter over the engineering panel snapshot)', 'gameplayEnabled': False, 'installed': False,
     'engineering': {'tools': 'Starship-Unreal-Lab/Tools/Manufacturing446', 'files': {f: sha(os.path.join(T446, f)) for f in ('WayfarerManufacturingPanel.cpp', 'WayfarerManufacturingPanel.h', 'WayfarerManufacturing446.inl')},
                     'run': 'Starship-Unreal-Lab/Automation/Evidence/Manufacturing446/' + RP['run'], 'panelJson': {'sha256': sha(os.path.join(RUN, 'panel.json')), 'checks': len(PJ['checks']), 'passed': True, 'limits': PJ['limits']}, 'isolated': True, 'note': 'controller and page are an isolated candidate; NullRHI, synthetic saves; not installed'},
     'snapshots': SNAP, 'replay': RP, 'previous': {k: {'package': 'ART-UI-16-module-manufacturing-v1/' + k, 'sha256': v} for k, v in SHAS.items()},
     'preview': D1['preview'], 'model': D1['model'], 'nav': D1['nav'], 'dockNames': {'haven': D1['ports']['haven'], 'away': AWAY, 'from': 'the port name is not in the panel snapshot; the away port is read from finalState.journal of panel.json (the leg flown after the order)'},
     'ledgerRows': [r for r in PJ['finalState']['economy']['ledger'] if r['kind'] in ('module_start', 'module_fit')], 'finalCredits': PJ['finalState']['credits'], 'anchors': A}
D['mesh'] = {'vertices': MESH['vertices'], 'triangles': MESH['triangles'], 'radius': round(math.sqrt(sum(max(abs(B['min'][i]), abs(B['max'][i])) ** 2 for i in range(3))), 3), 'facing': 1}
os.makedirs(W, exist_ok=True); json.dump({k: v for k, v in D.items() if k != 'mesh'}, open(os.path.join(W, 'manufacturing.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
T = rd(os.path.join(HERE, 'manufacturing.template.html'))
for mk, v in (('/*@ADAPTER@*/', AD), ('/*@DATA@*/{}', json.dumps(D, ensure_ascii=False, separators=(',', ':')))): assert T.count(mk) == 1, mk; T = T.replace(mk, v)
open(os.path.join(W, 'manufacturing-sample.html'), 'w', encoding='utf-8', newline='\n').write(T)
print('MF_PREP p2 | snapshots', len(SNAP), '| anchors', len(A), '| native panel checks', len(PJ['checks']), '| html', len(T))
