# ART-UI-09-RISK-LEDGER (Claude): 遭遇脱离后正常交货，风险津贴只结算一次 - the F2 账本 page at 远望 after the MAIN317 Shipping run
# (encounter720 24d70514): 精密仪器转运 BR-007 signed at 启明 as Ⅲ 高危 (premium 560), intercepted, escaped, saved and reopened mid-escape,
# resumed with C and delivered. The settled save the run wrote is the source: its ledger has one contract row (+2,090, with the signed
# security terms), its receipt, 8,150 CR from 6,060. The page before delivery is that save without the BR-007 row (derived, said so).
# Every rule the page uses is asserted against the installed source; a changed rule stops this script.
# Usage: python lg_prep.py <游戏 root> <work dir>
import sys, os, json, hashlib
ROOT, W = sys.argv[1:3]
LAB = os.path.join(ROOT, 'Starship-Unreal-Lab'); SRC = 'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/'
lab = lambda rel: os.path.join(LAB, *rel.split('/'))
rd = lambda rel: open(lab(rel), encoding='utf-8').read()
sha = lambda b: hashlib.sha256(b).hexdigest()
lineno = lambda text, s: text[:text.index(s)].count('\n') + 1
SOURCE = {}
def need(key, rel, s):
    t = rd(rel); assert s in t, (key, s); SOURCE[key] = [rel, lineno(t, s)]; return t
# ---------- the Shipping run and the save it wrote ----------
RUN = 'Automation/Evidence/ShippingAcceptance/20261102-195428-playable273-encounter720-24d70514'
SAVE = 'Builds/Wayfarer-Playable-317-r3/Windows/WayfarerCandidate/Automation/Verification/save_package_24d70514bfe145209ebd7af22daed17e/campaign-unreal.json'
EVIDENCE = 'Automation/Evidence/Interception317-r3/normal/encounter720.json'
ev = json.load(open(lab(EVIDENCE), encoding='utf-8'))
assert ev['passed'] and ev['phases'] == [73, 74] and not ev['personalSaveAccessed'] and ev['output'].replace('\\', '/').endswith(RUN.split('/')[-1])
p73 = json.load(open(lab(RUN + '/phase-73.json'), encoding='utf-8')); p74 = json.load(open(lab(RUN + '/phase-74.json'), encoding='utf-8'))
assert p73['passed'] and p74['passed'] and p74['stage'] == 'settled' and p74['credits'] == 8150
F = {f['event']: f for f in p73['presentationMetrics']['frames'] + p74['presentationMetrics']['frames']}
assert [*F] == ['offer', 'contact', 'escaping', 'reopened', 'clear', 'delivered']
epoch = F['contact']['epoch']
assert all(F[e]['epoch'] == epoch for e in ('escaping', 'reopened', 'clear', 'delivered')), 'one interception, never re-drawn'
assert [F[e]['balance'] for e in F] == [6060] * 5 + [8150], 'nothing paid before delivery, once at delivery'
assert (F['escaping']['state'], F['reopened']['state'], F['clear']['state'], F['delivered']['state']) == ('escape', 'escape', 'await', 'resolved')
assert F['reopened']['seconds'] == F['escaping']['seconds'], 'the reopened save continues the escape where it was saved'
raw = open(lab(SAVE), 'rb').read(); wrap = json.loads(raw); D = json.loads(wrap['payload'])
E = D['economy']; L = E['ledger']; R = D['receipt']; T = D['contract_terms']; S = T['security']; X = D['voyage']['interception']
assert wrap['engine'] == 'unreal' and D['stage'] == 'settled' and D['flight']['dock'] == 'relay' and D['credits'] == 8150 and E['opening'] == 6060
contracts = [r for r in L if r['kind'] == 'contract']
assert len(contracts) == 1 and contracts[0]['id'] == 'BR-007' == R['id'] and D['paid'].count('BR-007') == 1
row = contracts[0]; RS = row['terms']['security']
assert RS == S and (S['tier'], S['premium'], S['chance'], S['declared'], S['exposure']) == (3, 560, 100, 7200, 0)
assert R == F['delivered']['bill'] and R['gross'] == T['gross'] + S['premium'] == 2160 and R['net'] == R['gross'] - R['service'] - R['parts'] - R['loss'] == 2090 == row['delta']
assert D['credits'] == E['opening'] + sum(r.get('delta', 0) for r in L), 'the balance is the opening plus the ledger'
assert X['epoch'] == epoch and X['phase'] == 'resolved' and X['roll'] < S['chance']
assert '已脱离截击艇。' in D['journal'] and D['journal'][-1] == '交付完成 · +2090 CR'
# ---------- installed rules (asserted) ----------
need('settle', SRC + 'WayfarerEconomy.cpp', 'auto Bill=Invoice(D);Set(D,"credits",I(D,"credits")+I(Bill,"net"));Add(D,"paid",Id);')
need('invoicePremium', SRC + 'WayfarerEconomy.cpp', 'const int Bonus=WFSecurity::Premium(M(D,"contract_terms"));')
need('invoiceOnce', SRC + 'WayfarerEconomy.cpp', 'if(Bonus){Set(Bill,"gross",I(Bill,"gross")+Bonus);Set(Bill,"net",I(Bill,"net")+Bonus);}')
need('ledgerTerms', SRC + 'WayfarerEconomy.cpp', 'if(Has(D,"contract_terms"))Set(Entry,"terms",Clone(M(D,"contract_terms")));')
need('deliverOnce', SRC + 'WayfarerSession.cpp', 'Arrived()&&!Contains(A(State,"paid"),ContractId());')
need('deliverMessage', SRC + 'WayfarerSession.cpp', 'Message=TEXT("交付完成 · +")+FString::FromInt(I(M(D,"receipt"),"net"))+TEXT(" CR");')
need('premium', SRC + 'WayfarerFreightSecurity.cpp', 'int32 Premium(const Map& Terms){return I(M(Terms,"security"),"premium");}')
need('billGross', SRC + 'WayfarerBusiness.cpp', '{"gross",C->Gross+WFSecurity::Premium(Terms)}')
need('window', SRC + 'WayfarerBusiness.cpp', '{"freightNet",Freight},{"purchases",Buys},{"sales",Sales},{"soldCost",Cost},{"tradeProfit",Sales-Cost},')
need('realized', SRC + 'WayfarerBusiness.cpp', '{"maintenance",Maintenance},{"investment",Investment},{"realized",Freight+Sales-Cost-Maintenance},{"trades",Trades}});')
need('summary', SRC + 'WayfarerBusiness.cpp', 'auto Ongoing=Window(Rows,Last+1,Rows.Num()-1,Last<0?N(E,"opening"):N(Completed,"closing"));')
need('justPaid', SRC + 'WayfarerWorkbench298.inl', 'const bool JustPaid=Runtime->Game->Session.Stage()==TEXT("settled")&&B(Summary,"hasSettlement")&&I(Current,"begin")>I(Current,"end");')
need('ledgerTitle', SRC + 'WayfarerWorkbench298.inl', 'Line(Mid,JustPaid?TEXT("最近结算"):Industrial?TEXT("首趟工业运输"):TEXT("本期账本"),30);')
need('ledgerRows', SRC + 'WayfarerWorkbench298.inl', 'Row298(Mid,TEXT("委托净收"),CR298(I(Window,"freightNet")),Ink298(TEXT("5ed3c5")),true);')
need('cashRows', SRC + 'WayfarerWorkbench298.inl', 'Line(Right,TEXT("现金"),30);Row298(Right,TEXT("期间净变动"),CR298(I(Window,"cashDelta")),FLinearColor::White,true);')
need('inventory', SRC + 'WayfarerWorkbench298.inl', 'Row298(Right,TEXT("当前在船成本"),CR298(I(Summary,"inventoryCost")),FLinearColor::White,true);')
need('billShown', SRC + 'WayfarerWorkbench298.inl', 'if(B(Summary,"hasSettlement")&&Has(Bill,"gross")&&S(Bill,"id")==S(M(Summary,"latest"),"id")){')
need('billLines', SRC + 'WayfarerWorkbench298.inl', 'Deduction("service",TEXT("服务费"));Deduction("parts",TEXT("泵芯"));Deduction("fuel",TEXT("燃料"));Deduction("loss",TEXT("货损"));')
need('billNetHidden', SRC + 'WayfarerWorkbench298.inl', 'if(!JustPaid)Lines.Add(TEXT("实收　")+CR298(I(Bill,"net")));')
need('billFold', SRC + 'WayfarerWorkbench298.inl', 'Disclosure(Mid,TEXT("paid-freight"),S(Bill,"id")+TEXT(" 结算单"),FString::Join(Lines,TEXT("\\n")));')
need('history', SRC + 'WayfarerClientHUD.cpp', 'const FString Key=TEXT("ledger"),Name=TEXT("历史流水");')
need('historyAmount', SRC + 'WayfarerClientHUD.cpp', 'Label(FString::Printf(TEXT("%+d CR"),Entry.CashDelta.GetValue()),15)')
need('historySkip', SRC + 'WayfarerClientHUD.cpp', 'if(Entry.Caption.IsEmpty())continue;')
need('fold', SRC + 'WayfarerClientHUD.cpp', 'Button((Open?TEXT("收起"):TEXT("展开"))+Name,')
need('captionContract', SRC + 'WayfarerUILayout.cpp', 'if(Kind==TEXT("contract"))return S(E,"id")+TEXT(" · 运输");')
need('captionTick', SRC + 'WayfarerUILayout.cpp', 'if(Kind==TEXT("market_tick"))return TEXT("抵达 ")+WFEconomy::PortName(S(E,"port"));')
need('captionId', SRC + 'WayfarerUILayout.cpp', '    return S(E,"id");\n}')
need('newestFirst', SRC + 'WayfarerUILayout.cpp', 'for(int32 Index=Entries.Num()-1;Index>=Entries.Num()-Count;--Index){')
need('auditOnce', SRC + 'WayfarerInterception317Audit.inl', 'I(G.Session.Data(),"credits")==8150&&!G.Session.Allowed(TEXT("deliver"))')
need('auditEpoch', SRC + 'WayfarerInterception317Audit.inl', 'Epoch==S(Enc(),"epoch")')
CONTRACT = 'Docs/ArtContracts/货运分级与航区-main317.md'
need('contractOnce', CONTRACT, '津贴已经包含在合同总报酬里，仅在交货时结算一次；货损仍按原基础运费规则结算。')
need('contractLock', CONTRACT, '签约锁定本单条款及遭遇抽签，读档、掉头和换视角不能重抽。')
need('contractHistory', CONTRACT, '未签旧单和纯历史账单不补写假设的风险。')
need('contractFields', CONTRACT, '界面读取订单投影的 `security`，合同落款读取 `contract_terms.security`。')
PORT = {'haven': '启明港', 'relay': '远望站', 'meadow': '麦穗站', 'agri_surface': '青禾地表港', 'mine_surface': '石脊矿港'}
def caption(r):
    k = r['kind']
    if k == 'contract': return r['id'] + ' · 运输'
    if k == 'market_tick': return '抵达 ' + PORT[r['port']]
    assert k in ('market_open', 'frontier_open'), k
    return r.get('id', '')
def window(rows, opening):
    fr = sum(r.get('delta', 0) for r in rows if r['kind'] == 'contract'); cash = sum(r.get('delta', 0) for r in rows)
    assert all(r['kind'] in ('contract', 'market_open', 'frontier_open', 'market_tick') for r in rows)
    return {'freightNet': fr, 'tradeProfit': 0, 'maintenance': 0, 'realized': fr, 'cashDelta': cash, 'closing': opening + cash}
hist = lambda rows: [{'caption': caption(r), 'delta': r.get('delta', 0)} for r in reversed(rows[-20:]) if caption(r)]
after = window(L, E['opening']); assert after['closing'] == 8150 and after['freightNet'] == 2090
before_rows = [r for r in L if r['kind'] != 'contract']; before = window(before_rows, E['opening']); assert before['closing'] == 6060 and before['cashDelta'] == 0
held = sum(v['cost'] for v in E['hold'].values()); assert held == 0
out = {'run': RUN, 'evidence': EVIDENCE, 'save': SAVE, 'saveSha256': sha(raw), 'shot': RUN + '/intercept-delivered.png', 'shotSha256': sha(open(lab(RUN + '/intercept-delivered.png'), 'rb').read()),
       'source': SOURCE, 'sourceSha256': {rel: sha(open(lab(rel), 'rb').read()) for rel in sorted({v[0] for v in SOURCE.values()})},
       'dock': 'relay', 'dockName': PORT['relay'], 'origin': PORT[T['origin']], 'contract': {'id': R['id'], 'name': T['name'], 'base': T['gross'], 'units': 4 * len(T['batches'])},
       'security': S, 'receipt': R, 'epoch': epoch, 'roll': X['roll'], 'frames': {e: {'state': F[e]['state'], 'balance': F[e]['balance'], 'seconds': F[e]['seconds']} for e in F},
       'opening': E['opening'], 'inventoryCost': held, 'journal': D['journal'],
       'before': {'title': '本期账本', 'window': before, 'credits': before['closing'], 'history': hist(before_rows), 'bill': None},
       'after': {'title': '最近结算', 'window': after, 'credits': D['credits'], 'history': hist(L),
                 'bill': {'id': R['id'], 'lines': [['报酬', R['gross']], ['含风险津贴', S['premium']]] + [[k, -R[f]] for k, f in (('服务费', 'service'), ('泵芯', 'parts'), ('燃料', 'fuel'), ('货损', 'loss')) if R[f] > 0]}},
       'messages': {'delivered': D['journal'][-1]}}
json.dump(out, open(os.path.join(W, 'ledger.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('before', before, out['before']['history']); print('after', after, out['after']['history'], out['after']['bill'])
print('LG_PREP sources', len(SOURCE), 'save', out['saveSha256'][:16])
