# ART-UI-18 NPC haul source-p1 (Claude, MAIN508 backup; from p0): read-only cause ownership - damaged drive, issued spares, other port, insufficient
# credit, read-only save / cargo handling - who decides it (engine source, lines computed, build stops if a literal moved), which panel field could
# show it, where the card shows it, and what cannot be judged from the existing fields (explicit gap). Produces only causes-p1.json.
# Usage: python hp_reasons.py <游戏 root> <work dir>
import sys, os, json, hashlib
ROOT, W = sys.argv[1:3]; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); RT = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Plugins', 'WayfarerRuntime', 'Source', 'WayfarerRuntime', 'Private')
def at(f, s):
    t = open(os.path.join(RT, f), encoding='utf-8').read(); assert s in t, ('anchor moved: read it again', f, s); return '%s:%d' % (f, t[:t.index(s)].count('\n') + 1)
D = json.load(open(os.path.join(W, 'haul-p1.json'), encoding='utf-8')); idle = D['frames']['idle']['panel']; ship = idle['fleet']['ships']['commissioned-1']
NH, SY, SP = 'WayfarerNpcHaul.cpp', 'WayfarerShipyard463.inl', 'WayfarerShipyardPanel.cpp'
A = {'healthy': at(NH, 'bool Healthy(const Map& Ship)'), 'fieldJob': at(NH, 'if(WFDriveDamage::HasFieldJob(D)||WFDriveDamage::CrewAssigned(D))return false;'),
     'breach': at(NH, 'if(B(M(Hull,Side),"breached")||B(M(Hull,Side),"patched"))return false;'), 'spares': at(NH, '!B(M(Ship,"supplies"),"kit_issued")&&!B(M(Ship,"supplies"),"pump_issued");'),
     'damagedMsg': at(NH, 'Reject("请先修复这艘船并归还已领备件。")'), 'otherPortMsg': at(NH, 'Reject("这艘船停在其他港口。")'), 'dockMsg': at(NH, 'Reject("请到启明港办理代运。")'),
     'creditMsg': at(NH, 'Reject("派遣费不足，需要 150 CR。")'), 'readOnly': at(SP, 'TEXT("存档已保护，当前只能查看。")'), 'busy': at(SP, 'TEXT("搬运车归位后可操作。")'), 'notDocked': at(SP, 'TEXT("请停靠后操作。")'),
     'haulReasonLine': at(SY, 'const FString HaulReason=S(View,"reason").IsEmpty()?S(HaulOffer,"message"):S(View,"reason");'), 'switchReasonLine': at(SY, 'if(Reason.IsEmpty())Reason=S(Offer,"message");\n                if(!Reason.IsEmpty())Line(BenchActions.ToSharedRef(),Reason,18);\n                BenchAction(TEXT("fleet:quote")')}
present = lambda *keys: all(k in idle or k in ship for k in keys)
CAUSES = [
 {'cause': '受损（推进舱破损 / 临修）', 'decidedBy': 'Healthy %s / %s' % (A['healthy'], A['breach']), 'message': '请先修复这艘船并归还已领备件。 (%s)' % A['damagedMsg'],
  'panelField': 'fleet.ships[ship].condition.ship_drive.{port_drive,starboard_drive}.{capacity,breached,patched}', 'judgeable': True,
  'card': '船况 row: 推进系统完好 / 左右推进机组 可用推力 N% / 临修后可用推力 N% (shown on browse)', 'gap': 'field job / crew assigned (%s) is part of Healthy but not in the panel - cannot be shown' % A['fieldJob']},
 {'cause': '已领备件（抢修包 / 泵芯未归还）', 'decidedBy': 'Healthy %s' % A['spares'], 'message': 'same sentence as damage: 请先修复这艘船并归还已领备件。',
  'panelField': 'fleet.ships[ship].supplies.{kit_issued,pump_issued}', 'judgeable': True, 'card': 'not shown in this version (no installed wording for an issued-spares row)',
  'gap': 'one engine sentence covers repair AND spares; the card can tell them apart from the fields but has no approved words for the spares state - engineering decides a split sentence or a row'},
 {'cause': '异港', 'decidedBy': 'Quote %s (ship) and %s (player dock, checked first)' % (A['otherPortMsg'], A['dockMsg']), 'message': '这艘船停在其他港口。 / 请到启明港办理代运。',
  'panelField': 'fleet.ships[ship].port (ship); the player dock is NOT in the panel (state.json flight.dock)', 'judgeable': 'ship port yes, player dock no', 'card': '停靠 row shows the ship port',
  'gap': 'the panel needs the player dock (or the quote message) to explain 请到启明港办理代运。'},
 {'cause': '余额不足', 'decidedBy': 'Quote %s' % A['creditMsg'], 'message': '派遣费不足，需要 150 CR。', 'panelField': 'credits + haul.fee are present, but the comparison is the engine rule',
  'judgeable': False, 'card': 'not inferred (computing credits < fee would be a rule stand-in)', 'gap': 'needs HaulQuote(haul_dispatch).ok + message in the panel'},
 {'cause': '只读存档 / 搬运车装卸中 / 未停靠', 'decidedBy': 'Guard %s / %s / %s' % (A['readOnly'], A['busy'], A['notDocked']), 'message': 'one of the three guard sentences in panel.reason',
  'panelField': 'panel.reason (string only, no type)', 'judgeable': 'as a sentence only', 'card': 'shown ONCE as the single cause line above the actions; every action disabled',
  'gap': 'engineering prints it twice in the idle view (above 换船 %s and above 查看代运报价 %s); a typed guard id would let the page tell read-only from cargo handling without reading the message' % (A['switchReasonLine'], A['haulReasonLine'])}]
assert present('condition', 'supplies', 'port', 'credits')
OUT = {'schema': 'ui18-causes/2', 'readOnly': True, 'sourceHashes': {f: sha(os.path.join(RT, f)) for f in (NH, SY, SP)}, 'anchors': A, 'causes': CAUSES,
       'actionFields': D['actionFields'], 'rule': 'a button is enabled only by its own executable field; none of 换船 / 查看代运报价 / 结算代运 has one in the panel, so they are disabled and listed - the empty shared reason is never taken as permission',
       'noNativeFrames': 'none of the five causes has a native frame; this is source and field reading only'}
json.dump(OUT, open(os.path.join(W, 'causes-p1.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('HP_CAUSES', len(CAUSES), 'causes')
