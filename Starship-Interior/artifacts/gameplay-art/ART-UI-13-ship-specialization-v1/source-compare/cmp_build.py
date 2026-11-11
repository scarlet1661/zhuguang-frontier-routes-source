# ART-UI-13 operating comparison (Claude, MAIN437 follow-up): one existing contract per configuration, what each configuration gives up for the other,
# from the installed / in-progress rules (each asserted with its line) and from the one native run that measured a cold-chain delivery. No new page, rule,
# picture or check of staging-p0 / staging-p1: those packages are referenced by path and SHA. What was not measured stays null.
# Backup: the last-4-U marking of the frozen staging-p1 cold-chain layout is read back from the SVG and compared with the load-address rule.
# Usage: python cmp_build.py <游戏 root> <package dir>          (builds <package>.building, verifies, renames; refuses to overwrite)
import sys, os, json, hashlib, re, shutil, math
ROOT, PKG = sys.argv[1:3]; HERE = os.path.dirname(os.path.abspath(__file__)); LAB = os.path.join(ROOT, 'Starship-Unreal-Lab'); SRC = 'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/'
lab = lambda rel: os.path.join(LAB, *rel.split('/')); rd = lambda rel: open(lab(rel), encoding='utf-8').read(); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
jd = lambda o, p: json.dump(o, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); A = {}
def need(key, rel, s):
    t = rd(rel); assert s in t, ('the source changed: read it again', key, s); A[key] = {'file': rel, 'line': t[:t.index(s)].count('\n') + 1, 'text': s}
assert not os.path.exists(PKG); BLD = PKG + '.building'; assert not os.path.exists(BLD); UI = os.path.dirname(os.path.normpath(PKG)); P1 = os.path.join(UI, 'staging-p1')
assert sha(os.path.join(P1, 'SHA256SUMS.txt')) == '3a0c43db300b79a38132c22027c3cf7692ed4e83438704b8af7d0418881aacc1'
for l in open(os.path.join(P1, 'SHA256SUMS.txt'), encoding='utf-8'): h, f = l.rstrip('\n').split('  ', 1); assert sha(os.path.join(P1, f.replace('/', os.sep))) == h, ('staging-p1 changed', f)
# ---- rules
CAT, ECO, COLD, SP, CG = SRC + 'WayfarerCatalog.cpp', SRC + 'WayfarerEconomy.cpp', SRC + 'WayfarerColdChain.cpp', SRC + 'WayfarerShipProfile.cpp', SRC + 'WayfarerCargo.cpp'
need('contractBulk', CAT, '{TEXT("bulk"),TEXT("工程物资"),{TEXT("结构件"),TEXT("维修组件"),TEXT("管路组件"),TEXT("线缆盘"),TEXT("工程耗材")},1700,false,TEXT("")},')
need('contractColdBulk', CAT, '{TEXT("cold_bulk"),TEXT("整批冷链"),{TEXT("冷藏货物 A"),TEXT("冷藏货物 B"),TEXT("冷藏货物 C")},1900,true,TEXT(""),1,70,75,false},')
need('invoice', ECO, 'const int32 Loss=FMath::FloorToInt(double(C.Gross)*(100-Quality)*C.LossPercent/10000.);'); need('invoiceNet', ECO, '{"net",C.Gross-C.Service-Parts-Loss}});')
need('settleQuality', ECO, 'auto Bill=ContractInvoice(*C,Legacy||!C->Cold?100:FMath::FloorToInt(N(Voyage,"quality")),Legacy?120:I(Voyage,"parts"));')
need('capacity', ECO, 'int32 Capacity(const Map& E){return 24+4*Level(E,TEXT("hold"))+WFShipProfile::CapacityOffset(E);}'); need('capacityOffset', SP, 'int32 CapacityOffset(const Map& E){return Current(E)==TEXT("cold_chain")?-4:0;}')
need('warmRate', COLD, 'double WarmRate(int32 Grade){const double Rates[]={.18,.12,.08};'); need('profileWarm', SP, 'return WFCold::WarmRate(Insulation)*(Current(E)==TEXT("cold_chain")?.5:1.);')
need('faultChance', COLD, 'int32 FaultChance(const FString& Previous,int32 Grade){const int32 Rates[]={40,25,10};return Previous!=TEXT("none")?0:Rates[FMath::Clamp(Grade,0,2)];}')
need('warmTarget', COLD, 'double Target=Emergency?6:Bypassed(D)?8:Broken(D)?22:4,Rate=Emergency?.6:Bypassed(D)?.25:Broken(D)?WFShipProfile::WarmRate('); need('damage', COLD, 'double Damage=FMath::Max(0.,N(V,"temperature")-8)*.08*Delta;')
need('qualityNote', COLD, 'Notes.Add(TEXT("柜温超过 8°C，货物品质开始下降。"));'); need('startTemperature', COLD, '{"temperature",4.},{"quality",100.}'); need('partsAndFee', SP, 'const int Qty=Purchase?4:0,Fee=Purchase?300:0;')
need('loadOrder', CG, 'for(int32 B:{0,1,3,2,4})for(int32 J=0;J<BayCapacity[B];J++)Addresses.Add('); need('bayCapacity', CG, 'const int32 FWayfarerCargo::BayCapacity[5]={8,8,4,8,4};')# ---- the one measured delivery and the one measured temperature comparison (native NullRHI run of MAIN437, synthetic save)
EV = 'Automation/Evidence/Specialization437/native/20261110-201113-930876/'; J = json.load(open(lab(EV + 'journey.json'), encoding='utf-8')); F = J['finalState']; R = F['receipt']; HC = open(lab(EV + 'harness.cpp'), encoding='utf-8').read()
TEMP = 'Check(TEXT("cold actual failure temperature and quality outperform same unmodified run"),FMath::Abs(N(ColdWarm,"temperature")-7.6)<.0001&&FMath::Abs(N(FreightWarm,"temperature")-11.2)<.0001&&N(ColdWarm,"quality")>N(FreightWarm,"quality"));'
assert J['passed'] and TEMP in HC and any(c['name'].startswith('cold actual failure temperature') and c['passed'] for c in J['checks']) and F['order_key'] == 'cold_bulk' and R == {'gross': 1900, 'service': 70, 'parts': 0, 'fuel': 0, 'loss': 28, 'quality': 98, 'net': 1802, 'id': 'BR-006'}
assert '冷链配置已安装。' in F['journal'] and '模块货架 Mk.1 已安装。' in F['journal'] and '冷藏隔热 Mk.1 已安装。' in F['journal'] and '冷链警报：冷却泵异常。可离席维修，巡航继续。' in F['journal'] and J['gpuVerified'] is False and J['personalSaveAccessed'] is False
assert math.floor(1900 * (100 - 98) * 75 / 10000) == 28 and 1900 - 70 - 0 - 28 == 1802
# ---- the comparison
CAP = {'freight': 24, 'cold_chain': 20}; WARM = {'freight': 0.18, 'cold_chain': 0.09}; NAME = {'freight': '通用货运', 'cold_chain': '冷链运输'}
CONTRACTS = [{'id': 'bulk', 'name': '工程物资', 'units': 20, 'cold': False, 'gross': 1700, 'service': 70, 'lossPercent': 50, 'netCeiling': 1630, 'anchor': 'contractBulk'},
             {'id': 'cold_bulk', 'name': '整批冷链', 'units': 12, 'cold': True, 'gross': 1900, 'service': 70, 'lossPercent': 75, 'netCeiling': 1830, 'anchor': 'contractColdBulk'}]
rows = []
for c in CONTRACTS:
    for k in ('freight', 'cold_chain'):
        measured = c['id'] == 'cold_bulk' and k == 'cold_chain'
        rows.append({'contract': c['id'], 'configuration': k, 'usableSlotsU': CAP[k], 'fitsAtHoldLevel0': c['units'] <= CAP[k], 'slotsLeftForOwnTradeU': CAP[k] - c['units'],
                     'faultWarmRateCPerSec': WARM[k] if c['cold'] else None, 'secondsFromFaultTo8C': round(4 / WARM[k], 1) if c['cold'] else None, 'qualityCanDrop': c['cold'],
                     'netCeilingCR': c['netCeiling'], 'measuredNetCR': R['net'] if measured else None, 'measuredQuality': R['quality'] if measured else None, 'measuredLossCR': R['loss'] if measured else None,
                     'measuredOwnTradeProfitCR': None, 'measuredUnder': 'hold Mk.1 and insulation Mk.1 (27th check of the MAIN437 native journey, synthetic save, NullRHI): a pump fault happened' if measured else None})
DATA = {'task': 'ART-UI-13 operating comparison (MAIN437 follow-up)', 'levels': 'hold 0, insulation 0, reliability 0 unless a row says otherwise', 'contracts': [{k: v for k, v in c.items() if k != 'anchor'} | {'source': '%s:%d' % (A[c['anchor']]['file'].split('/')[-1], A[c['anchor']]['line'])} for c in CONTRACTS],
        'configurations': {k: {'label': NAME[k], 'usableSlotsU': CAP[k], 'faultWarmRateCPerSec': WARM[k], 'firstInstall': {'ownPartsU': 4, 'feeCR': 300} if k == 'cold_chain' else {'ownPartsU': 0, 'feeCR': 0}} for k in CAP},
        'rules': {'loss': 'loss = floor(gross × (100 − quality) × lossPercent / 10000); a contract that is not cold always settles at quality 100', 'quality': 'while the cabinet is above 8 °C, quality falls by (temperature − 8) × 0.08 per second; a fault warms the cabinet from 4 °C towards 22 °C at the fault warm rate',
                  'faultChance': 'chance of a fault on a voyage: 40 / 25 / 10 % by reliability level; the configuration does not change it', 'net': 'net = gross − service − pump part − loss'},
        'rows': rows, 'measured': {'receipt': dict(R, contract='整批冷链', configuration='cold_chain', upgrades='模块货架 Mk.1, 冷藏隔热 Mk.1', path='Starship-Unreal-Lab/' + EV + 'journey.json', sha256=sha(lab(EV + 'journey.json'))),
                                    'sameFaultTemperatureC': {'cold_chain': 7.6, 'freight': 11.2, 'what': 'the native harness lets the same fault run on both configurations and asserts these two temperatures and "cold quality > freight quality"; the two quality values are not recorded',
                                                              'path': 'Starship-Unreal-Lab/' + EV + 'harness.cpp', 'sha256': sha(lab(EV + 'harness.cpp'))}},
        'notMeasured': ['工程物资 settled on either configuration', '整批冷链 settled on 通用货运 with a fault', 'profit of own trade cargo in the slots left over', 'any Shipping / GPU run of either configuration'],
        'references': {'stagingP1': {'path': 'Starship-Interior/artifacts/gameplay-art/ART-UI-13-ship-specialization-v1/staging-p1/SHA256SUMS.txt', 'sha256': sha(os.path.join(P1, 'SHA256SUMS.txt')), 'use': 'upgrade page states and the two hold layouts, by path; nothing copied'}},
        'sourceFilesAtBuild': {rel: sha(lab(rel)) for rel in sorted({v['file'] for v in A.values()})}, 'anchors': A, 'gameplayEnabled': False, 'installed': False, 'unrealVerified': False, 'gpuVerified': False}
# ---- backup: read the marking back from the frozen cold-chain layout
svg = open(os.path.join(P1, 'layouts', 'hold-cold-chain.svg'), encoding='utf-8').read(); CAPS = [8, 8, 4, 8, 4]; NEEDL = [0, 0, 1, 0, 2]; ORDER = [0, 1, 3, 2, 4]; CELL, GAP = 26, 5
xs, x = [], 190
for c in CAPS: w = (c // 2) * (CELL + GAP) + GAP; xs.append((x, w)); x += w + 22
hat = [(int(m.group(1)), int(m.group(2))) for m in re.finditer(r'<rect x="(\d+)" y="(\d+)" width="26" height="26" rx="3" fill="url\(#h\)"', svg)]; chk = {}
for lv in (0, 1, 2):
    y0 = 112 + lv * 86; drawn = sorted({(j, ((px - xs[j][0] - GAP) // (CELL + GAP)) * 2 + (py - y0 - GAP) // (CELL + GAP)) for px, py in hat if y0 <= py < y0 + 86 for j in range(5) if xs[j][0] <= px < xs[j][0] + xs[j][1]})
    addr = [(b, k) for b in ORDER for k in range(CAPS[b])]; cap_f = 24 + 4 * lv; rule = sorted(addr[cap_f - 4:cap_f]); usable = re.search(r'货舱等级 %d</text><text[^>]*>可用 (\d+) U' % lv, svg)
    chk[str(lv)] = {'holdLevel': lv, 'freightCapacityU': cap_f, 'coldCapacityU': cap_f - 4, 'ruleLast4Addresses': [[b + 1, k] for b, k in rule], 'drawnHatchedCells': [[b + 1, k] for b, k in drawn], 'bay': sorted({b + 1 for b, k in rule}), 'labelUsableU': int(usable.group(1)),
                    'passed': drawn == rule and int(usable.group(1)) == cap_f - 4 and all(NEEDL[b] <= lv for b, k in rule)}
assert all(v['passed'] for v in chk.values()), chk
HOLD = {'file': 'staging-p1/layouts/hold-cold-chain.svg', 'sha256': sha(os.path.join(P1, 'layouts', 'hold-cold-chain.svg')), 'rule': 'cargo addresses run through the bays in the order 1, 2, 4, 3, 5 (%s:%d); the cold-chain capacity is 4 U less, so the 4 addresses just below the freight capacity are the ones given up' % (A['loadOrder']['file'].split('/')[-1], A['loadOrder']['line']),
        'levels': chk, 'result': 'the marking of the frozen layout matches the rule at hold level 0, 1 and 2 (bay 4, 3, 5); no change needed', 'limit': 'which cell inside a bay is drawn hatched is schematic; the rule fixes the bay and the count, not a physical shelf'}
os.makedirs(os.path.join(BLD, 'source')); jd(DATA, os.path.join(BLD, 'compare.json')); jd(HOLD, os.path.join(BLD, 'hold-marking-check.json'))
for f in ('cmp_build.py', 'README-compare.md'): shutil.copyfile(os.path.join(HERE, f), os.path.join(BLD, 'source', f))
md = open(os.path.join(HERE, 'README-compare.md'), encoding='utf-8').read().replace('\r\n', '\n')
for token, val in (('@BULK_F@', rows[0]), ('@BULK_C@', rows[1]), ('@COLD_F@', rows[2]), ('@COLD_C@', rows[3])):
    for key in ('usableSlotsU', 'slotsLeftForOwnTradeU', 'secondsFromFaultTo8C', 'faultWarmRateCPerSec'): md = md.replace(token[:-1] + '.' + key + '@', '' if val[key] is None else ('%g' % val[key]))
assert '@' not in md, re.findall(r'@[A-Z_.a-zA-Z0-9]+@', md)[:5]
for n in ('1,630', '1,830', '1,802', '98%', '28 CR', '7.6', '11.2'): assert n in md, n
open(os.path.join(BLD, 'README.md'), 'w', encoding='utf-8', newline='\n').write(md)
jd({'package': 'ART-UI-13-ship-specialization-v1/staging-compare', 'task': 'MAIN437 follow-up: operating comparison of 通用货运 and 冷链运输 on two existing contracts; backup: last-4-U marking at three hold levels read back', 'newPictures': 0, 'newPages': 0, 'newRules': 0,
    'files': ['README.md', 'compare.json', 'hold-marking-check.json'], 'references': DATA['references'], 'measuredEvidence': DATA['measured'], 'sourceFilesAtBuild': DATA['sourceFilesAtBuild'], 'gameplayEnabled': False, 'installed': False, 'unrealVerified': False, 'gpuVerified': False}, os.path.join(BLD, 'manifest.json'))
files = sorted(os.path.relpath(os.path.join(d, f), BLD).replace(os.sep, '/') for d, _, fs in os.walk(BLD) for f in fs)
open(os.path.join(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(BLD, f.replace('/', os.sep))), f) for f in files))
os.rename(BLD, PKG); print('CMP_OK', len(files) + 1, 'files', 'SHA256SUMS', sha(os.path.join(PKG, 'SHA256SUMS.txt')), '| hold marking', {k: v['bay'] for k, v in chk.items()})
