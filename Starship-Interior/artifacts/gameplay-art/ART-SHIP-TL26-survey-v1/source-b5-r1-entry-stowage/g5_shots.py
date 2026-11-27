# TL26-BATCH-05 (Claude): shots of the main package. The two engineering cameras with the poses of the capture (base and candidate, material and grey);
# assembled front / oblique views of both stations; every stowed item also taken out and shown alone; where an item hides its holder, the holder is
# shown from the same angle with and without the item.
# Usage: python g5_shots.py <inspection-plan.json> <out json>
import sys, json
plan = json.load(open(sys.argv[1], encoding='utf-8')); SH = {s['name']: s for s in plan['shots']}; L, T = SH['r2-entry-locker'], SH['r2-entry-tools']; xf = {p: [m[0:4], m[4:8], m[8:12], [0.0, 0.0, 0.0, 1.0]] for p, m in L['transforms'].items()}; IC = 'SM_TL26_Interior_Crew'
GE, DE = -1.3, -1.0                                                    # exposure of the grey frames inside the lit room / of the grey detail frames
DET = {'locker': ['suit_', 'deck'], 'cradle': ['suit_locker_cradle', 'suit_locker_niche'], 'cradle_helmet': ['suit_locker_cradle', 'suit_locker_niche', 'suit_helmet'], 'cradle_bare': ['suit_locker_cradle', 'suit_helmet'], 'helmet': ['suit_helmet'],
       'rack': ['tool_', 'deck'], 'rack_frame': ['tool_rack', 'deck'], 'hammer': ['tool_hammer'], 'scoop': ['tool_scoop']}
S = []
for nm, c, hide, note in (('locker_cam', L, [], 'engineering camera r2-entry-locker'), ('tools_cam', T, ['SM_TL26_ServiceDoor'], 'engineering camera r2-entry-tools; the service door leaf is left out as in the client frame')):
    for kind, ex in (('mat', 0.0), ('grey', GE)): S.append({'name': nm, 'kind': kind, 'tags': ['base', 'cand'], 'eye': c['eye'], 'target': c['target'], 'hfov': c['hfov'], 'xf': xf, 'hide': hide, 'exposure': ex, 'note': note + ' (TL26Batch04Scope/before/inspection-plan.json), poses of the capture: ramp down, helm door open'})
def g(name, eye, target, hfov, show, note, kind='grey', ex=DE): S.append({'name': name, 'kind': kind, 'tags': ['cand'], 'eye': eye, 'target': target, 'hfov': hfov, 'show': show, 'noGround': True, 'exposure': ex if kind == 'grey' else 0.0, 'note': note})
# ---- suit locker, assembled
g('01_locker_front', [718, -120, 100], [718, -400, 93], 62, ['locker'], 'the locker from the room, square on: niche with the helmet on its cradle, suit bay with shoulder rest and strap, dust tray, feet')
g('01_locker_oblique', [905, -195, 152], [718, -412, 92], 62, ['locker'], 'from the room towards the door-side corner: both mouths, the lip turning the corner, panel thickness at the cut edges')
g('01_locker_oblique_mat', [905, -195, 152], [718, -412, 92], 62, ['locker'], 'the same view, material preview', kind='mat')
g('01_mouth_corner', [802, -328, 138], [731, -392, 151], 40, ['locker'], 'close on the open corner of the niche, looking up under the header: lip 3.5 cm deep turning the corner, shelf edge, cut edge of the side panel, the niche stepped back behind the lip')
g('04_bay', [738, -298, 122], [716, -402, 97], 42, ['locker'], 'into the suit bay: shoulder rest on its two gussets from the back of the tub, strap across the bay between the two staples')
g('04_strap', [726, -350, 101], [708, -394, 87], 30, ['locker'], 'close on the bulkhead-side staple: the strap goes round the bar, the tail comes back and is held by the buckle (soft over hard, two layers)')
g('05_base', [772, -318, 44], [718, -396, 7], 40, ['locker'], 'low at the foot of the locker: dust tray set back behind the lip, its rim above the sill with the finger notch, foot pads on the deck')
g('03_cradle_assembled', [762, -328, 152], [719.5, -398, 143], 42, ['cradle_helmet'], 'helmet on the cradle: neck ring in the soft seat, keeper nose over the ring with its paddle in front, rear stop behind')
g('03_cradle_alone', [762, -328, 152], [719.5, -398, 143], 42, ['cradle'], 'the same angle with the helmet taken away: seat ring with the soft seat, rear stop, keeper')
g('03_cradle_rear', [668, -470, 158], [719.5, -400, 143], 42, ['cradle_bare'], 'from behind with the locker left out: the rear stop round the back half of the neck ring')
# ---- helmet alone
g('02_helmet_front', [740, -320, 152], [719.5, -400, 146.5], 38, ['helmet'], 'the helmet alone, three-quarter front: recessed visor in its rim, lamp, pivot, collar and neck ring')
g('02_helmet_side', [800, -400, 148], [719.5, -400, 146.5], 38, ['helmet'], 'the helmet alone from the side: dome, visor rim, pivot disc, collar, neck ring')
g('02_helmet_under', [752, -340, 108], [719.5, -400, 143], 34, ['helmet'], 'the helmet alone from below: underside of the neck ring that sits on the soft seat')
# ---- tool rack, assembled
g('06_rack_front', [718, -360, 88], [718, -126, 76], 56, ['rack'], 'the rack from the room, square on: hammer high on the fork, scoop low in the boot, both in front of open space; spine on the bulkhead side')
g('06_rack_oblique', [930, -350, 150], [716, -128, 74], 50, ['rack'], 'from the room and the service-door side: the spine with the windows its four arms were folded out of, the arms, both tools standing clear of the spine')
g('06_rack_oblique_mat', [930, -350, 150], [716, -128, 74], 50, ['rack'], 'the same view, material preview', kind='mat')
g('06_rack_empty', [930, -350, 150], [716, -128, 74], 50, ['rack_frame'], 'the same angle with both tools taken out: fork with its slot and turned-up tips, two clips with keepers, boot with its soft block')
g('06_rack_side', [1000, -126, 90], [700, -126, 76], 54, ['rack'], 'from the service door, square on to the spine: tools edge-on in front of it, drip tray on the deck')
g('09_fork', [790, -220, 146], [716, -144, 114], 40, ['rack'], 'close on the hammer: head on the soft rests of the two tines, shank in the slot, keeper across the grip with its tab on the open side')
g('09_fork_empty', [790, -220, 146], [716, -144, 114], 40, ['rack_frame'], 'the same angle without the hammer: slot open to the room, turned-up tips, soft rests, clip and keeper')
g('10_boot', [795, -225, 84], [724, -144, 60], 40, ['rack'], 'close on the scoop: blade in the boot behind the low lip, keeper across the grip')
g('10_boot_empty', [795, -225, 84], [724, -144, 60], 40, ['rack_frame'], 'the same angle without the scoop: boot bottom, cheeks, low front lip and soft block, all folded from the boot arm')
# ---- tools alone
g('07_hammer_front', [716, -260, 112], [716, -144, 111.5], 36, ['hammer'], 'the hammer alone from the room: square face, eye, pick, shank, ribbed grip with flared end')
g('07_hammer_oblique', [790, -220, 130], [716, -144, 111.5], 36, ['hammer'], 'the hammer alone, oblique from above')
g('08_scoop_front', [725, -270, 63], [725, -144, 62], 44, ['scoop'], 'the scoop alone from the room: dished blade with turned edges, shoulder, shank, short grip')
g('08_scoop_oblique', [800, -220, 90], [725, -144, 61], 44, ['scoop'], 'the scoop alone, oblique from above: depth of the dish and the turned edge')
g('08_scoop_back', [680, -50, 82], [725, -144, 61], 50, ['scoop'], 'the scoop alone from behind: the convex back of the blade')
json.dump({'placements': 'poses of the engineering capture, given per shot', 'details': {k: {'select': [{'part': IC, 'pieces': v}]} for k, v in DET.items()}, 'shots': S}, open(sys.argv[2], 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('shots', len(S), 'cand', sum('cand' in s['tags'] for s in S), 'base', sum('base' in s['tags'] for s in S))
