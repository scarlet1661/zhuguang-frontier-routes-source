# p0r1: one main prompt per moment - while escaping, the threat strip is not drawn; the red target frame with its distance and the
# intent dock's progress tell the situation. Every state is asserted to carry at most one prompt (strip, dock label, toast).
# ART-UI-04-FIRST-INTERCEPTION (Claude, MAIN316): the first interception as a clickable chain - 发现来船 -> 选择脱离 -> 脱离中 -> 已脱离
# -> 遭遇结束、等 C -> 按 C 恢复原航线 - on the MAIN314 client's own 720p frames, with the frozen ART-UI-04 P1-fix2 kit (copied read-only to
# source/enckit): its reference model gives each state's surfaces and places (threat strip, target frame and tag, intent dock, toast),
# its painters draw them with the GP009 textures, its interceptor sprite is the GP007-P2 render. Writes work/frames/*.png (720p) and
# work/interception.json (states, boxes, event mapping).
# - Seated base: Flight314 flight-28/29 run, frame 29-03 (orbital approach to 远望站, navigation running, clean HUD). The ship after C
#   gets the installed toast 导航接管 cut from frame 29-02 of the same run.
# - Chase base: frame 28-08 of the same run (external view, manual after braking, the installed plate with 导航接管 C).
# - The live client has no encounter source (WFEncounterUI::Read(G) reads an empty FSource: available = false), so every encounter
#   surface here is simulated from the MAIN241 contract fields; only C (travel), the plate and the 导航接管 toast are installed.
# - The interceptor is drawn at its physical size: GP007 is 12.0 m long; horizontal FOV 90 deg (Unreal default, assumed).
# Usage: python ip_prep.py <游戏 root> <work dir>
import sys, os, json, hashlib, math
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); KIT = os.path.join(HERE, 'enckit'); sys.path.insert(0, KIT)
from PIL import Image
import enc_model as M, enc_build as B, ui_dl as D, ui_common as U, ui_screens as S
ROOT, W = sys.argv[1:3]
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
LAB = os.path.join(ROOT, 'Starship-Unreal-Lab'); SA = 'Automation/Evidence/ShippingAcceptance/20261102-175855-flight274-720-745a49b9/'
lab = lambda rel: os.path.join(LAB, *rel.split('/'))
RUN = json.load(open(lab(SA + 'phase-29.json'), encoding='utf-8'))['presentationMetrics']['images'] + json.load(open(lab(SA + 'phase-28.json'), encoding='utf-8'))['presentationMetrics']['images']
def frame(name, phase, view, texts):
    f = next(i for i in RUN if i['file'] == name); t = [x['text'] for x in f['hud']['texts']]
    assert f['phase'] == phase and f['view'] == view and all(x in t for x in texts), (name, f['phase'], f['view'], t)
    assert not f['hud']['alert'], name
    return {'file': SA + name, 'sha256': sha(lab(SA + name)), 'phase': phase, 'view': view, 'toast': f['hud']['toast'], 'texts': t}
SEAT = frame('flight-29-03-off.png', 'orbital_arrive', 'cockpit', ['航线与船务', '离座 · E', '制动 · X'])
CHASE = frame('flight-28-08-off.png', 'braking', 'external', ['目的地', '远望站', '模式', '手动', '导航接管   C', '进入船内 · E'])
TOASTSRC = frame('flight-29-02-off.png', 'exit', 'cockpit', ['导航接管'])
assert not SEAT['toast'] and not CHASE['toast'] and TOASTSRC['toast'] == '导航接管'
# ---------- the encounter boundary as installed: no live source ----------
ENC = 'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerEncounterUI.cpp'
enc = open(lab(ENC), encoding='utf-8').read()
NEEDLES = {'liveRead': 'FSnapshot Read(const FWayfarerGameplay& G){return Read(FSource{},Context(G));}',
           'bindingNoKeys': '{"keys",Null()}', 'commands': '{"escape","encounter:escape"},{"defend","encounter:defend"}',
           'intentEvent': 'if(E.Kind==TEXT("intent"))return In(S(E.Args,"intent"),{"escape","defend","none"});',
           'endedEvent': 'if(E.Kind==TEXT("ended"))return In(S(E.Args,"outcome"),{"escaped","retreated","disabled","unconfirmed"});',
           'resumedEvent': 'if(E.Kind==TEXT("resumed"))return !S(E.Args,"destination").IsEmpty()&&S(E.Args,"actor")==TEXT("player")&&S(E.Args,"commandId")==TEXT("travel");',
           'navResume': 'Enum(Result,A0.Result,"navResume",{"await_player","blocked","resumed_by_player"});',
           'escapeState': 'Enum(Escape,A0.Escape,"escapeState",{"available","inProgress","blocked","escaped"});'}
SOURCE = {}
for k, s in NEEDLES.items():
    assert s in enc, (k, s); SOURCE[k] = [ENC, enc[:enc.index(s)].count('\n') + 1]
WB = 'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerWorkbench298.inl'; wb = open(lab(WB), encoding='utf-8').read()
s = 'if(UI.Docked||!UI.Auto){'; assert s in wb; SOURCE['plateTravel'] = [WB, wb[:wb.index(s)].count('\n') + 1]
# ---------- the kit ----------
spec_ui, icons, _, _ = U.load(KIT, ROOT)
icons['enc_intent_defend'] = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'gameplay-art', 'ART-UI-04-encounter-guidance-v1', 'staging-p1', 'textures', 'icons', '48', 'enc_intent_defend.png')
C = S.Ctx(spec_ui['tokens'], icons)
A = B.assets(ROOT, W)
FOV, LEN = 90.0, 12.0
px = lambda km: LEN / (km * 1000) * (960 / math.tan(math.radians(FOV / 2)))           # apparent length at 1080p (Slate units)
NONE5 = {k: None for k in M.COMPONENTS}
def st(sid, view, **enc):
    return M.state(sid, view=view, enc=dict({'components': NONE5}, **enc))
def target(cx, cy, km):
    L = px(km); return {'target': {'projectedCentre': {'x': cx, 'y': cy}, 'projectedSize': {'x': max(1.0, round(L, 1)), 'y': max(1.0, round(L * .45, 1))}, 'distanceText': '%.1f km' % km}}
# the decision dock: the MAIN241 commands as two click targets inside the installed intent dock (C01-I01: one click, no new key)
def choice_dock(r):
    x0, y0, x1, y1 = r; dl = B.plate(r, A); w = (x1 - x0 - 24) / 2
    dl += B.button(C, x0 + 8, y0 + 8, w, y1 - y0 - 16, M.COPY['enc.page.btn_escape'], None, 'primary')
    dl += B.button(C, x0 + 16 + w, y0 + 8, w, y1 - y0 - 16, M.COPY['enc.page.btn_defend'], None, 'secondary')
    return dl, {'escape': [x0 + 8, y0 + 8, x0 + 8 + w, y1 - 8], 'defend': [x0 + 16 + w, y0 + 8, x1 - 8, y1 - 8]}
STATES = [
    # id, model state, view, base, overrides, sprite (cx, cy, km), dock, toast rect (Slate), what the player decides here
    ('e1-spotted', 'A5', 'seated', SEAT, target(1240, 250, 2.4), (1240, 250, 2.4), 'choice', None, '脱离或自卫'),
    ('e2-escaping', 'B2', 'seated', SEAT, target(1150, 300, 1.1), (1150, 300, 1.1), 'model', None, '—（脱离进行中）'),
    ('e3-escaped', 'R1', 'seated', SEAT, {}, None, None, None, '—'),
    ('e4-await-c', 'R2', 'external', CHASE, {}, None, None, [660, 858, 1260, 907], '按 C 恢复原航线'),
    ('e5-resumed', 'R3', 'seated', SEAT, {}, None, None, 'installed', '—（正常航行，留给窗外）')]
NOSTRIP = {'e2-escaping'}                                                # p0r1: the dock's progress is the one prompt while escaping
COPYFIX = {'遭遇结束 · 已脱离': '已脱离截击艇。'}                               # enc.toast.ended '遭遇结束 · {outcome}' with outcome escaped
os.makedirs(os.path.join(W, 'frames'), exist_ok=True)
out = {'source': SOURCE, 'copyChanges': [{'id': 'enc.toast.ended', 'from': '遭遇结束 · 已脱离', 'to': '已脱离截击艇。'}], 'seat': SEAT, 'chase': CHASE, 'toastSource': TOASTSRC, 'kit': {n: sha(os.path.join(KIT, n)) for n in sorted(os.listdir(KIT)) if n.endswith(('.py', '.json'))},
       'kitFrom': 'Starship-Interior/artifacts/gameplay-art/ART-UI-04-encounter-guidance-v1/source-p1-fix2', 'interceptor': {'lengthM': LEN, 'fovDeg': FOV, 'sprite': os.path.relpath(A['interceptor'], W).replace('\\', '/')},
       'states': []}
k = 2 / 3
for sid, model, view, base, over, sprite, dock, toast, decide in STATES:
    s0 = st(model, view, **over); o = M.surfaces(s0); R = M.layout(s0); boxes = {}
    if o['toast'] and o['toast']['text'] in COPYFIX:                     # 玩家界面文案必读: a natural sentence, not fragments joined by ·
        o['toast'] = dict(o['toast'], text=COPYFIX[o['toast']['text']])
    dl = []
    if sprite:
        cx, cy, km = sprite; w = px(km); im = Image.open(A['interceptor']); h = w * im.height / im.width
        dl.append(D.image(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2, A['interceptor'], id='world.target'))
    strip = o['strip'] if sid not in NOSTRIP else None                   # the model's strip still tints the target frame
    if strip:
        dl += B.strip_dl(C, A, strip, R['threat_strip']); boxes['strip'] = R['threat_strip']
    if o['target']:
        dl += B.target_dl(C, A, o, R); boxes.update({k2: R[k2] for k2 in ('target_frame', 'target_tag') if k2 in R})
    if dock == 'choice':
        dd, hot = choice_dock(R['intent_dock']); dl += dd; boxes['intent_dock'] = R['intent_dock']; boxes.update({'hot_' + a: r for a, r in hot.items()})
    elif dock == 'model' and o['intentDock']:
        dl += B.intent_dl(C, A, o['intentDock'], R['intent_dock']); boxes['intent_dock'] = R['intent_dock']
    if isinstance(toast, list) and o['toast']:
        dl += B.toast_dl(C, o['toast']['text'], toast); boxes['toast'] = toast
    bg = Image.open(lab(base['file'])).convert('RGB')
    if toast == 'installed':                                             # the installed 导航接管 toast, cut from frame 29-02 of the same run
        src = Image.open(lab(TOASTSRC['file'])).convert('RGB'); box = (564, 20, 716, 56); bg.paste(src.crop(box), box[:2]); boxes['toast'] = [v / k for v in box]
    f720 = B.render_pair(bg, dl)[1]
    p = os.path.join(W, 'frames', sid + '.png'); f720.save(p)
    texts = [x['text'] for x in dl if x.get('kind') == 'text'] if dl and isinstance(dl[0], dict) else []
    out['states'].append({'id': sid, 'model': model, 'view': view, 'base': base['file'], 'decide': decide, 'surfaces': {
        'strip': (M.COPY[strip['phrase']] + ' · ' + strip['name']) if strip else None, 'target': o['target']['tag']['distance'] if o['target'] else None,
        'intent': ('脱离 / 自卫' if dock == 'choice' else M.COPY[o['intentDock']['label']] + (' %d%%' % round(100 * o['intentDock']['progress']) if o['intentDock']['progress'] is not None else '')) if dock else None,
        'toast': o['toast']['text'] if o['toast'] else None}, 'boxes720': {a: [round(v * k, 1) for v in r] for a, r in boxes.items()},
        'sprite': {'centre': sprite[:2], 'km': sprite[2], 'lengthPx1080': round(px(sprite[2]), 1)} if sprite else None, 'file': 'frames/%s.png' % sid, 'sha256': sha(p)})
    sf = out['states'][-1]['surfaces']
    prompts = [x for x in (sf['strip'], sf['intent'] if dock == 'model' else None, sf['toast']) if x]    # the choice dock holds actions, not a prompt
    assert len(prompts) <= 1, ('one main prompt per moment', sid, prompts)
    print(sid, model, view, json.dumps(sf, ensure_ascii=False))
json.dump(out, open(os.path.join(W, 'interception.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('IP_PREP states', len(out['states']), 'sources', len(SOURCE))
