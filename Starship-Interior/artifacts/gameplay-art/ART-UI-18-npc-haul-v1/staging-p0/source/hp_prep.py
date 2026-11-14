# ART-UI-18 NPC haul source-p0 (Claude, MAIN507): collect the inputs of the snapshot-bound F2 船坞 > 船队 page. Reads only.
#   - the eight native panel frames (FWayfarerShipyardPanel::Read output) + their state files (dock), checked by the SHAs in snapshots-for-claude.json,
#     which is checked by the contract SHA
#   - the fixed words of the card, each located in the current engineering source (file:line, hashes recorded: the source is in flight)
# Usage: python hp_prep.py <游戏 root> <work dir>
import sys, os, re, json, hashlib
ROOT, W = sys.argv[1:3]; HERE = os.path.dirname(os.path.abspath(__file__)); os.makedirs(W, exist_ok=True); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); rd = lambda p: open(p, encoding='utf-8').read()
LAB = os.path.join(ROOT, 'Starship-Unreal-Lab'); RT = os.path.join(LAB, 'Plugins', 'WayfarerRuntime', 'Source', 'WayfarerRuntime', 'Private')
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-UI-18-npc-haul-main507.json'); CON = json.load(open(CONP, encoding='utf-8'))
SNP = CON['nativeSnapshots']['path']; assert sha(SNP) == CON['nativeSnapshots']['sha256'], 'native snapshot index changed: read it again'
SN = json.load(open(SNP, encoding='utf-8')); frames = {}
for f in SN['frames']:
    assert sha(f['panel']) == f['panelSHA256'] and sha(f['state']) == f['stateSHA256'], f['id']
    st = json.load(open(f['state'], encoding='utf-8')); frames[f['id']] = {'id': f['id'], 'panel': json.load(open(f['panel'], encoding='utf-8')), 'dock': st['flight']['dock'], 'sources': {'panel': f['panel'], 'state': f['state']}}
ORDER = ['idle', 'quote', 'dispatch-refused', 'outbound', 'returning', 'ready', 'collect-refused', 'settled']; assert sorted(ORDER) == sorted(frames), sorted(frames)
cat = rd(os.path.join(RT, 'WayfarerCatalog.cpp')); places = dict(re.findall(r'\{TEXT\("([a-z_]+)"\),TEXT\("([^"]+)"\),FVector3f', cat))
SY = 'WayfarerShipyard463.inl'
WORDS = {'维修': SY, '建造': SY, '船队': SY, '我的飞船': SY, '  当前驾驶': SY, '  代运中': SY, '  待结算': SY, '雪鸮 C-03': SY, '红隼 K-01': SY, '停靠': SY, '当前驾驶': SY,
         '启明港 → 远望站 → 启明港': SY, '已返港，待结算': SY, '返航中': SY, '运输中': SY, '返港还需': SY, '%d 段航程': SY, '返港报酬': SY, '结算代运': SY, '换船': SY, '上趟代运实收': SY,
         '委托货运': SY, '预计净收入': SY, '查看代运报价': SY, '确认派遣': SY, '派遣费': SY, '付款后余额': SY, '完成 2 段航程后返港；期间不能驾驶这艘船。': SY, '确认结算': SY, '本次实收': SY,
         '重试': SY, '取消': SY, '推进系统完好': 'WayfarerWorkbench298.inl', '可用推力': 'WayfarerWorkbench298.inl', '临修后可用推力': 'WayfarerWorkbench298.inl', '推进机组': 'WayfarerWorkbench298.inl',
         '船坞': 'WayfarerWorkbench298.inl', '交易': 'WayfarerWorkbench298.inl', '委托': 'WayfarerWorkbench298.inl', '升级': 'WayfarerWorkbench298.inl', '船员': 'WayfarerWorkbench298.inl', '账本': 'WayfarerWorkbench298.inl', '补给': 'WayfarerWorkbench298.inl',
         '航行   F1': 'WayfarerClientHUD.cpp', '靠港   F2': 'WayfarerClientHUD.cpp', '作业   F3': 'WayfarerClientHUD.cpp',
         '派遣未保存，余额和船队未变。': None, '结算未保存，报酬仍待领取。': None, '存档已保护，当前只能查看。': 'WayfarerShipyardPanel.cpp', '报价已变化，请重新查看。': 'WayfarerShipyardPanel.cpp'}
def locate(w, f):
    files = [f] if f else [x for x in os.listdir(RT) if x.endswith(('.cpp', '.inl', '.h'))]
    for x in files:
        t = rd(os.path.join(RT, x))
        if 'TEXT("' + w + '")' in t or '"' + w + '"' in t or (w.startswith('%') and w in t): i = t.index(w); return '%s:%d' % (x, t[:i].count('\n') + 1)
    raise AssertionError(('word not in the current source: read it again', w, f))
LOC = {w: locate(w, f) for w, f in WORDS.items()}
NEW = {'船况': 'row label for the ship condition the browse state must show (MAIN507); values reuse the installed yard words 推进系统完好 / 左右推进机组 可用推力 N%'}
for w in NEW: assert 'TEXT("' + w + '")' not in rd(os.path.join(RT, SY)), w
DATA = {'contract': {'path': os.path.relpath(CONP, ROOT).replace('\\', '/'), 'sha256': sha(CONP)}, 'snapshots': {'path': SNP, 'sha256': sha(SNP)}, 'order': ORDER, 'frames': frames,
        'names': {'places': {k: places[k] for k in ('haven', 'relay')}, 'vessels': {'snowowl_c03': '雪鸮 C-03', 'kestrel_k01': '红隼 K-01'}}, 'words': LOC, 'newCopy': NEW,
        'sourceHashes': {x: sha(os.path.join(RT, x)) for x in sorted({v.split(':')[0] for v in LOC.values()} | {'WayfarerNpcHaul.cpp'})}}
json.dump(DATA, open(os.path.join(W, 'haul-p0.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('HP_PREP', len(frames), 'frames,', len(LOC), 'located words')
