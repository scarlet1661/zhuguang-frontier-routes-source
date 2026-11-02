# ART-UI-07-REFIT-VOYAGE (Claude, MAIN313 part 2): the first medical run after the refit, 远望 -> 启明港, and an independent sample
# with a real fault. Writes work/voyage.json.
# - Normal run: starts from the Shipping frame Codex took after the refit (Business313 'accepted', 720p: insulation Mk.1, 2,233 CR,
#   医疗专送 accepted, 下一航次故障率 0%) and follows the installed rules: the accept draws the plan from the previous pump fault
#   (chance 0 -> no fault), load 4 U into bay 1 and prepare departure, depart reserves the engineer's wage, the cooled cabinet holds
#   4.0 °C, arrival pays the wage, 交付并卸货 settles BR-004 and the carrier unloads bay 1; the 账本 page then shows 最近结算.
#   The words and layout of every bench / helm state come from the installed code and the Departure310 Shipping frames of the same
#   route (远望 -> 启明港), whose texts are asserted here.
# - Independent fault sample: the real pump fault of RepairResume312 (phase 1 / 2 snapshots of the cross-process run, grade 0) is
#   replayed with WFCold::Advance and must match the recorded temperature and quality; the same fault start and repair moment are
#   then replayed with insulation Mk.1. No fault is forced on the post-refit run.
# Usage: python rv_prep.py <游戏 root> <work dir>
import sys, os, json, re, hashlib, math
ROOT, W = sys.argv[1:3]
LAB = os.path.join(ROOT, 'Starship-Unreal-Lab'); SRC = 'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/'
lab = lambda rel: os.path.join(LAB, *rel.split('/'))
rd = lambda rel: open(lab(rel), encoding='utf-8').read()
sha = lambda b: hashlib.sha256(b).hexdigest()
lineno = lambda text, s: text[:text.index(s)].count('\n') + 1
SOURCE = {}
def need(key, rel, s):
    t = rd(rel); assert s in t, (key, s); SOURCE[key] = [rel, lineno(t, s)]; return t
# ---------- installed rules (asserted) ----------
need('acceptPlan', SRC + 'WayfarerSession.cpp', 'Set(D,"stage","loading");auto V=M(State,"voyage");if(!B(V,"legacy"))ResetVoyage(D,N(V,"elapsed")>0?S(V,"event"):S(V,"previous_event"));')
need('resetVoyage', SRC + 'WayfarerSession.cpp', 'Set(V,"plan",WFCold::Plan(DrawRandom(0,100),Previous,WFEconomy::Level(M(D,"economy"),TEXT("reliability"))));')
need('plan', SRC + 'WayfarerColdChain.cpp', 'FString Plan(int32 Roll,const FString& Previous,int32 Grade){return Roll<100-FaultChance(Previous,Grade)?TEXT("none"):Roll%2==0?TEXT("fan"):TEXT("pump");}')
need('chance', SRC + 'WayfarerColdChain.cpp', 'const int32 Rates[]={40,25,10};return Previous!=TEXT("none")?0:Rates[FMath::Clamp(Grade,0,2)];')
need('warm', SRC + 'WayfarerColdChain.cpp', 'double WarmRate(int32 Grade){const double Rates[]={.18,.12,.08};')
need('trigger', SRC + 'WayfarerColdChain.cpp', 'if(S(V,"event")==TEXT("none")&&S(V,"plan")!=TEXT("none")&&N(V,"elapsed")>=N(V,"trigger_at")){Set(V,"event",Get(V,"plan"));')
need('faultNote', SRC + 'WayfarerColdChain.cpp', 'TEXT("冷链警报：冷却泵异常。可离席维修，巡航继续。")')
need('target', SRC + 'WayfarerColdChain.cpp', 'double Target=Emergency?6:Bypassed(D)?8:Broken(D)?22:4,Rate=Emergency?.6:Bypassed(D)?.25:Broken(D)?WarmRate(WFEconomy::Level(M(D,"economy"),TEXT("insulation"))):.4;')
need('damage', SRC + 'WayfarerColdChain.cpp', 'double Damage=FMath::Max(0.,N(V,"temperature")-8)*.08*Delta;')
need('warnNote', SRC + 'WayfarerColdChain.cpp', 'Notes.Add(TEXT("柜温超过 8°C，货物品质开始下降。"));')
need('load', SRC + 'WayfarerSession.cpp', 'else if(Action==TEXT("load")){Set(D,"loaded",BatchCount());if(B(M(State,"voyage"),"legacy"))Set(D,"stage","checks");else PrepareDeparture(D);Message=TEXT("货物已装载并固定。");}')
need('prepare', SRC + 'WayfarerSession.cpp', 'void FWayfarerSession::PrepareDeparture(const Map& D){for(auto K:{"secured","life","power"})Set(D,K,true);if(WFCold::HasCargo(D))Set(M(D,"voyage"),"prepared",true);Set(D,"stage","rendezvous");}')
need('deliver', SRC + 'WayfarerSession.cpp', 'Message=TEXT("交付完成 · +")+FString::FromInt(I(M(D,"receipt"),"net"))+TEXT(" CR");')
need('wageReserve', SRC + 'WayfarerEngineer.cpp', 'Set(C,"leg",I(C,"leg")+1);Set(C,"origin",Origin);Set(C,"escrow",Wage);Set(C,"job",Job());auto E=Row(C,"crew_reserve",-Wage);')
need('wagePaid', SRC + 'WayfarerEngineer.cpp', 'auto E=Row(C,"crew_paid",0);Set(E,"port",Port);Ledger(D,E);')
need('invoice', SRC + 'WayfarerEconomy.cpp', 'return ContractInvoice(*C,Legacy||!C->Cold?100:FMath::FloorToInt(N(Voyage,"quality")),Legacy?120:I(Voyage,"parts"));')
need('loss', SRC + 'WayfarerEconomy.cpp', 'const int32 Loss=FMath::FloorToInt(double(C.Gross)*(100-Quality)*C.LossPercent/10000.);')
need('bayCapacity', SRC + 'WayfarerCargo.cpp', 'const int32 FWayfarerCargo::BayCapacity[5]={8,8,4,8,4};')
need('bayOrder', SRC + 'WayfarerCargo.cpp', 'for(int32 B:{0,1,3,2,4})for(int32 J=0;J<BayCapacity[B];J++)Addresses.Add(FIntPoint(B,J));')
need('workDevices', SRC + 'WayfarerWorkbench298.inl', 'Line(Mid,TEXT("设备"),30);Row298(Mid,TEXT("冷却泵组"),UI.Pump,UI.Fault?Ink298(TEXT("ff927d")):Ink298(TEXT("5ed3c5")));Row298(Mid,TEXT("推进"),UI.Propulsion);')
need('workCold', SRC + 'WayfarerWorkbench298.inl', 'if(UI.Cold)Row298(Mid,TEXT("冷藏货柜"),FString::Printf(TEXT("%.1f °C"),UI.Temperature));')
need('workEntry', SRC + 'WayfarerWorkbench298.inl', 'if(UI.Fault)BenchAction(TEXT("interact"),G.External?TEXT("进舱检修"):TEXT("离座检修")')
need('holdLine', SRC + 'WayfarerWorkbench298.inl', 'return FString::Printf(TEXT("在船   %d / %d U"),Units,UI.Capacity);},22)];')
need('unloadLine', SRC + 'WayfarerWorkbench298.inl', 'return Pending?FString::Printf(TEXT("还要卸 %d U  ·  %d 个货位"),Pending,Bays):')
need('bayLine', SRC + 'WayfarerWorkbench298.inl', 'return FString::Printf(TEXT("%s   货位 %d     %d U"),Mark,Slot+1,Units);},20)];')
need('loadLine', SRC + 'WayfarerWorkbench298.inl', 'FString::Printf(TEXT("还要%s %d U"),C.TransferOutbound()?TEXT("卸"):TEXT("装"),C.PendingUnits()):FString(TEXT("已归位"));},24)];')
need('travel', SRC + 'WayfarerWorkbench298.inl', 'BenchButton(TEXT("travel"),RetryWorkDeparture()?TEXT("重试启航   C"):TEXT("启航   C"),[this](){Depart298();},true,false,Ready&&!BenchEnter,!Ready)')
need('helmControls', SRC + 'WayfarerWorkbench298.inl', 'Controls->AddSlot().AutoWidth()[BenchButton(TEXT("services:show"),TEXT("航线与船务"),')
need('helmBrake', SRC + 'WayfarerWorkbench298.inl', 'if(!UI.Docked&&ShowBrake())Controls->AddSlot().AutoWidth()[BenchButton(TEXT("stop"),TEXT("制动 · X"),[this](){Command(TEXT("stop"));})];')
need('plateDock', SRC + 'WayfarerWorkbench298.inl', 'if(UI.Docked)Stat(TEXT("停靠"),[this](){return WFEconomy::PortName(Runtime->Game->Flight.State.Dock);});')
need('plateHold', SRC + 'WayfarerWorkbench298.inl', 'if(UI.Docked)Stat(TEXT("货舱"),[this](){return FString::Printf(TEXT("%d / %d U"),UI.Units,UI.Capacity);});')
need('plateDeliver', SRC + 'WayfarerWorkbench298.inl', 'BenchButton(TEXT("helm:deliver"),ShowDeliveryRetry()?TEXT("重试交付"):TEXT("交付并卸货"),[this](){DeliverFromHelm();},true,false,true)')
need('badge', SRC + 'WayfarerWorkbench298.inl', 'if(UI.Fault)return TEXT("⚠");')
need('docked', SRC + 'WayfarerInterfaceCopy225.inl', '{TEXT("notice.docked"),TEXT("已停靠，可一键卸货结算。"),TEXT("已停靠 · 可卸货结算")},')
need('ledgerJustPaid', SRC + 'WayfarerWorkbench298.inl', 'const bool JustPaid=Runtime->Game->Session.Stage()==TEXT("settled")&&B(Summary,"hasSettlement")&&I(Current,"begin")>I(Current,"end");')
need('ledgerInvestment', SRC + 'WayfarerWorkbench298.inl', 'if(I(Window,"investment")>0)Row298(Right,TEXT("改装投入"),CR298(-I(Window,"investment")),FLinearColor::White,true);')
need('ordersActive', SRC + 'WayfarerWorkbench298.inl', 'Line(Detail,TEXT("已接单"),22);')
# ---------- the start: Codex's Shipping frame after the refit (Business313, 720p = insulation) ----------
B313 = 'Automation/Evidence/Business313/review.json'
b313raw = open(lab(B313), 'rb').read(); b313 = json.loads(b313raw)
acc = b313['views']['720']['frames']['accepted']; inst = b313['views']['720']['frames']['installed']
assert b313['passed'] and acc['kit'] == 'insulation' and acc['grade'] == 1 and acc['cash'] == 2233 and acc['nextRisk'] == 0 and abs(acc['warmRate'] - .12) < 1e-9
T = acc['texts']; i = T.index('去向') - 1
assert T[i:i + 14] == ['医疗专送', '去向', '启明港', '货量', '4 U', '储运', '冷藏', '报酬', '900 CR', '服务费', '-70 CR', '净收入上限', '830 CR', '已接单'] and T[i + 14] == '一键装货', T[i:]
offers = []
j = T.index('货量 / 上限 CR') + 1
for _ in range(11):
    u, net = re.fullmatch(r'(\d+) U\s+(\d+)', T[j + 1]).groups(); offers.append({'name': T[j], 'units': int(u), 'net': int(net)}); j += 2
assert offers[2] == {'name': '医疗专送', 'units': 4, 'net': 830}
b1080 = b313['views']['1080']['frames']['accepted']
assert b1080['kit'] == 'reliability' and b1080['cash'] == 2133 and b1080['nextRisk'] == 0
# ---------- the same route in Shipping (Departure310): the words of the bench and helm states ----------
D310 = 'Automation/Evidence/Departure310/review.json'
d310raw = open(lab(D310), 'rb').read(); d310 = json.loads(d310raw)
F = d310['views']['720']['frames']
assert F['departed']['texts'] == ['航行   F1', '靠港   F2', '作业   F3', '航线与船务', '离座 · E', '制动 · X'] and F['departed']['cruise'] and abs(F['departed']['speedMps'] - 6) < .01
assert F['work-in-flight']['texts'][3:10] == ['作业', '维修', '设备', '冷却泵组 C-02', '正常', '推进', '正常']
assert F['arrived']['texts'][3:11] == ['航线与船务', '离座 · E', '停靠', '启明港', '货舱', '24 / 24 U', '交付并卸货', '已停靠 · 可卸货结算'] and F['arrived']['dock'] == 'haven'
assert F['ready']['texts'][3:11] == ['作业', '装卸', '维修', '货舱', '在船   24 / 24 U', '装卸', '已归位', '启航   C']
assert F['loading']['texts'][3:12] == ['作业', '装卸', '维修', '货舱', '在船   4 / 24 U', '本次装货', '还要装 20 U', '启航   C', '还要装 20 U。']
assert F['paid']['texts'][8:17] == ['本次卸货', '空车取货', '还要卸 20 U  ·  3 个货位', '●   货位 1     8 U', '○   货位 2     8 U', '○   货位 4     4 U', '查看新订单', '启航   C', '结算 +1630 CR · 卸货中']
assert F['complete']['texts'][8:15] == ['装卸', '已归位', '已入库 20 U', '✓   货位 1     8 U', '✓   货位 2     8 U', '✓   货位 4     4 U', '查看新订单']
# ---------- normal run, by the installed rules ----------
CAP = [8, 8, 4, 8, 4]; ORDER = [0, 1, 3, 2, 4]
addresses = [b for b in ORDER for _ in range(CAP[b])]
bays = sorted({addresses[k] for k in range(4)}); assert bays == [0], 'the 4 U medical batch fills bay 1'
assert [addresses[k] for k in range(20)].count(0) == 8 and [addresses[k] for k in range(20)].count(1) == 8 and [addresses[k] for k in range(20)].count(3) == 4, 'Departure310 bays 1 / 2 / 4 explained'
occupied, capacity = 8, 24                      # ore 4 + parts 4 kept from MAIN312; the refit was insulation, so the hold stays 24 U
wage, gross, service = 80, 900, 70
chance_next = 0                                 # previous_event pump (Fresh) -> FaultChance 0 -> Plan('none') for every roll
plan_next = 'none'
cash = {'accepted': 2233, 'departed': 2233 - wage, 'settled': 2233 - wage + (gross - service)}
receipt = {'id': 'BR-004', 'gross': gross, 'service': service, 'parts': 0, 'fuel': 0, 'loss': 0, 'quality': 100, 'net': gross - service}
completed = {'opening': 2933, 'freightNet': 830, 'tradeProfit': 0, 'maintenance': 0, 'investment': 700, 'realized': 830, 'cashDelta': -700 - wage + 830}
completed['closing'] = completed['opening'] + completed['cashDelta']; assert completed['closing'] == cash['settled'] == 2983
normal = {'start': {'cash': 2233, 'insulation': 1, 'reliability': 0, 'nextRisk': 0, 'warmRate': .12, 'offers': offers},
          'order': {'id': 'BR-004', 'name': '医疗专送', 'dest': '启明港', 'units': 4, 'cold': True, 'gross': gross, 'service': service, 'net': 830},
          'plan': plan_next, 'chance': chance_next, 'occupied': occupied, 'loaded': occupied + 4, 'capacity': capacity, 'bay': 1,
          'cash': cash, 'wage': wage, 'temperature': 4.0, 'receipt': receipt, 'completed': completed, 'inventoryCost': 572}
# ---------- independent fault sample: RepairResume312's real pump fault, replayed ----------
RR = 'Automation/Evidence/RepairResume312/164517-896843/'
p1 = json.loads(open(lab(RR + 'phase-1.json'), 'rb').read()); p2 = json.loads(open(lab(RR + 'phase-2.json'), 'rb').read())
v1, v2 = p1['start']['voyage'], p2['end']['voyage']
assert v1['plan'] == v1['event'] == 'pump' and v1['previous_event'] == 'none' and v1['risk'] == {'version': 1, 'reliability': 0, 'chance': 40} and v1['trigger_at'] == 18
assert not v1['backup_on'] and v1['response'] is None if 'response' in v1 else True
assert v2['resolved'] and v2['temperature'] == 4 and p2['end']['receipt']['quality'] == 81 and p2['end']['receipt']['loss'] == 85
def move(x, t, step): return min(t, x + step) if x < t else max(t, x - step)
def run(grade, t_fix, until, dt=0.01):
    """WFCold::Advance with no backup / bypass: 4 °C target at .4 until the plan triggers, then 22 °C at WarmRate(grade) until the
    retest resolves the fault at t_fix, then 4 °C at .4 again; damage (T - 8) * .08 per second above 8 °C."""
    t, temp, q, ev, out = 0., 4., 100., False, []
    rate = [.18, .12, .08][grade]
    while t < until - 1e-9:
        d = min(dt, until - t); t += d
        if not ev and t >= 18: ev = True
        broken = ev and t <= t_fix
        temp = move(temp, 22 if broken else 4, (rate if broken else .4) * d)
        q = max(0., q - max(0., temp - 8) * .08 * d)
        out.append((t, temp, q))
    return out
def at(series, t): return min(series, key=lambda s: abs(s[0] - t))
t1, t2 = v1['elapsed'], v2['elapsed']
g0 = run(0, 1e9, t1); s1 = at(g0, t1)
assert abs(s1[1] - v1['temperature']) < .03 and abs(s1[2] - v1['quality']) < .1, ('grade 0 replay vs record at %.2f s' % t1, s1, v1['temperature'], v1['quality'])
# the retest moment: the one fix time that ends the recorded run at its recorded quality
lo, hi = t1, t2
for _ in range(60):
    mid = (lo + hi) / 2; q = run(0, mid, t2, .02)[-1][2]
    lo, hi = (mid, hi) if q > v2['quality'] else (lo, mid)
t_fix = (lo + hi) / 2
g0full = run(0, t_fix, t2); g1full = run(1, t_fix, t2)
assert abs(g0full[-1][2] - v2['quality']) < .02 and abs(g0full[-1][1] - 4) < 1e-6
cross = lambda s: next(x[0] for x in s if x[1] > 8)
peak = lambda s: max(x[1] for x in s)
LOSSPCT = 50
assert math.floor(900 * (100 - 81) * LOSSPCT / 10000) == 85 and math.floor(900 * (100 - 72) * LOSSPCT / 10000) == 126, 'medical LossPercent 50 explains both BR-003 bills'
q1 = math.floor(g1full[-1][2]); loss1 = math.floor(900 * (100 - q1) * LOSSPCT / 10000)
fault = {'record': RR, 'phase1Sha256': sha(open(lab(RR + 'phase-1.json'), 'rb').read()), 'phase2Sha256': sha(open(lab(RR + 'phase-2.json'), 'rb').read()),
         'trigger': 18, 'snapshot': {'elapsed': t1, 'temperature': v1['temperature'], 'quality': v1['quality']}, 'end': {'elapsed': t2, 'quality': v2['quality']},
         'retestAt': round(t_fix, 2),
         'grade0': {'at': [round(s1[1], 3), round(s1[2], 3)], 'cross8': round(cross(g0full), 2), 'peak': round(peak(g0full), 2), 'quality': round(g0full[-1][2], 3), 'loss': 85},
         'grade1': {'at': [round(at(g1full, t1)[1], 3), round(at(g1full, t1)[2], 3)], 'cross8': round(cross(g1full), 2), 'peak': round(peak(g1full), 2),
                    'quality': round(g1full[-1][2], 3), 'qualityInt': q1, 'loss': loss1, 'net': 900 - 70 - 120 - loss1}}
# the moments shown: the alarm (fault start), when grade 0 would cross 8 °C, when Mk.1 crosses 8 °C
show = {'alarm': round(at(g1full, 18.01)[1], 1), 'at0cross': round(at(g1full, cross(g0full))[1], 1), 'at1cross': round(at(g1full, cross(g1full))[1], 1)}
fault['show'] = show
out = {'business313': B313, 'business313Sha256': sha(b313raw), 'departure310': D310, 'departure310Sha256': sha(d310raw), 'source': SOURCE,
       'sourceSha256': {rel: sha(open(lab(rel), 'rb').read()) for rel in sorted({v[0] for v in SOURCE.values()})}, 'normal': normal, 'fault': fault}
json.dump(out, open(os.path.join(W, 'voyage.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('NORMAL cash', cash, 'receipt', receipt['net'], 'completed', completed)
print('FAULT retest at %.2f s' % t_fix, 'grade0', fault['grade0'], 'grade1', fault['grade1'], 'show', show)
print('RV_PREP sources', len(SOURCE))
