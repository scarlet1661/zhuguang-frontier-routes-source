# ART-UI-18 NPC haul source-p0 (Claude, MAIN507 backup): read-only difference table - the five blocked-action causes (occupied, other port, damaged,
# insufficient credit, read-only save) and double-click / reopen ownership, each anchored to the current engineering source (lines computed; the build
# stops if a literal moved) and to the native checks. Produces only reasons-diff.json. Usage: python hp_reasons.py <游戏 root> <work dir>
import sys, os, json, hashlib
ROOT, W = sys.argv[1:3]; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); RT = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Plugins', 'WayfarerRuntime', 'Source', 'WayfarerRuntime', 'Private')
def at(f, s):
    t = open(os.path.join(RT, f), encoding='utf-8').read(); assert s in t, ('anchor moved: read it again', f, s); return '%s:%d' % (f, t[:t.index(s)].count('\n') + 1)
D = json.load(open(os.path.join(W, 'haul-p0.json'), encoding='utf-8')); RUN = os.path.dirname(D['frames']['idle']['sources']['panel'])
NAT = {f: [c['name'] for c in json.load(open(os.path.join(RUN, f), encoding='utf-8'))['checks']] for f in ('start-result.json', 'continue-result.json', 'finish-result.json')}
NH, SY, SP = 'WayfarerNpcHaul.cpp', 'WayfarerShipyard463.inl', 'WayfarerShipyardPanel.cpp'
A = {'occupied': at(NH, 'Reject("请先结清上一趟代运。")'), 'activeShip': at(NH, 'Reject("请选择闲置飞船。")'), 'otherPort': at(NH, 'Reject("这艘船停在其他港口。")'), 'dockFirst': at(NH, 'Reject("请到启明港办理代运。")'),
     'damaged': at(NH, 'Reject("请先修复这艘船并归还已领备件。")'), 'credit': at(NH, 'Reject("派遣费不足，需要 150 CR。")'), 'readOnly': at(SP, 'TEXT("存档已保护，当前只能查看。")'),
     'busy': at(SP, 'TEXT("搬运车归位后可操作。")'), 'notDocked': at(SP, 'TEXT("请停靠后操作。")'), 'switchReasonLine': at(SY, 'if(!Reason.IsEmpty())Line(BenchActions.ToSharedRef(),Reason,18);\n                BenchAction(TEXT("fleet:quote")'),
     'haulReasonLine': at(SY, 'const FString HaulReason=S(View,"reason").IsEmpty()?S(HaulOffer,"message"):S(View,"reason");'), 'activeBranch': at(SY, 'if(Active)Line(Detail,TEXT("当前驾驶"),22);'),
     'assignedBranch': at(SY, 'const bool Assigned=B(Haul,"active")&&S(Haul,"target")==FleetSelection463;'), 'confirmRead': at(SP, 'const auto View=Read(G);if(!Quote||!B(View,"canConfirm"))return false;'),
     'confirmCancel': at(SP, 'Cancel();Context=G.Flight.State.Dock+TEXT("|")+Json(G.Session.Data());return true;'), 'refusalKeepsQuote': at(SP, 'if(!OK){Feedback=G.Message;return false;}'),
     'synchronize': at(SP, 'if(Context!=Next){Cancel();Context=Next;}'), 'quoteChanged': at(SP, 'Set(Result,"feedback","报价已变化，请重新查看。");'), 'retryLabel': at(SY, 'S(View,"feedback").IsEmpty()?Label:TEXT("重试")'),
     'healthy': at(NH, 'bool Healthy(const Map& Ship)')}
ROWS = [
 {'cause': '船被占用', 'engine': '请先结清上一趟代运。 (%s)' % A['occupied'], 'shownAt': 'line above 查看代运报价 (%s)' % A['haulReasonLine'],
  'actual': 'not reachable with the current fleet: the reserved ship takes the assigned branch (%s) with no dispatch action, the only other ship is the current one, which shows only 当前驾驶 (%s), so neither 请先结清上一趟代运。 nor 请选择闲置飞船。 (%s) can appear' % (A['assignedBranch'], A['activeBranch'], A['activeShip']),
  'near': 'n/a', 'difference': 'none today; with a third ship the line sits right above its 查看代运报价 - fine'},
 {'cause': '船在异港', 'engine': '这艘船停在其他港口。 (%s)' % A['otherPort'], 'shownAt': 'line directly above the disabled 查看代运报价 (%s)' % A['haulReasonLine'], 'near': 'yes',
  'difference': 'while the player is not at 启明港, 请到启明港办理代运。 (%s) is returned first for every ship - correct, and also directly above the button'},
 {'cause': '船体受损', 'engine': '请先修复这艘船并归还已领备件。 (%s; Healthy %s)' % (A['damaged'], A['healthy']), 'shownAt': 'line above 查看代运报价', 'near': 'yes',
  'difference': 'one sentence covers repair and returned spares, but the engineering fleet detail shows no condition rows, so the player cannot see which applies; this sample adds 船况 (推进系统完好 / 左右推进机组 可用推力 N%) from the panel - spares (kit_issued / pump_issued) and field jobs are still not shown (panel has the supplies flags, not the field-job / crew state)'},
 {'cause': '余额不足', 'engine': '派遣费不足，需要 150 CR。 (%s)' % A['credit'], 'shownAt': 'line above 查看代运报价', 'near': 'yes',
  'difference': 'the browse view shows no balance; fine because the sentence names the fee. If credits fall after a quote, Read() drops it with 报价已变化，请重新查看。 (%s)' % A['quoteChanged']},
 {'cause': '只读存档', 'engine': '存档已保护，当前只能查看。 (%s)' % A['readOnly'], 'shownAt': 'Read.reason -> BOTH the line above 换船 (%s) and the HaulReason line above 查看代运报价 (%s)' % (A['switchReasonLine'], A['haulReasonLine']), 'near': 'yes',
  'difference': 'DIFFERENCE: in the idle fleet view the same guard sentence is printed twice (once per action); the same happens for 搬运车归位后可操作。 (%s) and 请停靠后操作。 (%s). Expected: the guard once, above the first action, when it blocks both' % (A['busy'], A['notDocked'])}]
OWN = [
 {'case': '双击确认', 'source': 'Confirm reads the panel again and needs a live quote and canConfirm (%s); success clears the quote (%s), so the second click finds none' % (A['confirmRead'], A['confirmCancel']),
  'native': [c for c in NAT['start-result.json'] if 'second click' in c] + [c for c in NAT['finish-result.json'] if 'second confirmation' in c], 'difference': 'none'},
 {'case': '拒写后重试', 'source': 'a refused write keeps the quote and sets the feedback (%s); the same button becomes 重试 (%s)' % (A['refusalKeepsQuote'], A['retryLabel']),
  'native': [c for c in NAT['start-result.json'] if 'refusal' in c] + [c for c in NAT['continue-result.json'] if 'refusal' in c], 'difference': 'wording only: the generic 重试 could name the action (重试派遣 / 重试结算) as the 玩家界面文案必读 example 重试安装 does'},
 {'case': '重进 / 换港', 'source': 'Synchronize drops any quote when dock or saved state changed (%s); the job lives in the save, not in the panel' % A['synchronize'],
  'native': [c for c in NAT['start-result.json'] if 'reopen' in c] + [c for c in NAT['continue-result.json'] if 'reopen' in c or 'process' in c] + [c for c in NAT['finish-result.json'] if 'reopen' in c or 'process' in c], 'difference': 'none'}]
OUT = {'schema': 'ui18-reasons-diff/1', 'readOnly': True, 'sourceHashes': {f: sha(os.path.join(RT, f)) for f in (NH, SY, SP)}, 'anchors': A, 'causes': ROWS, 'repeatAndReopen': OWN,
       'panelGap': 'the dispatch / collect / switch reasons come from Session.HaulQuote / VesselQuote, which the panel snapshot does not carry; none of the five causes has a native frame, so this table is source reading, not capture'}
json.dump(OUT, open(os.path.join(W, 'reasons-diff.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('HP_REASONS', len(ROWS), 'causes', len(OWN), 'repeat cases', sum('DIFFERENCE' in r['difference'] for r in ROWS), 'difference')
