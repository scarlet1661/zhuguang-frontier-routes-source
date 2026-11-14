# ART-UI-17 supply agreement source-p1 (Claude, MAIN505): collect the inputs of the snapshot-bound page. Reads only.
#   - the native frames Codex wrote for this task (snapshots-for-claude.json) and the initial offers (initial-offers.json), checked by the contract SHAs
#   - place names and the fixed origin / destination of belt_supply_1..3 from the current WayfarerCatalog.cpp (contract: names from catalog)
#   - the fixed words the card uses, each located in the current engineering source (file:line); the source is in flight, so its hashes are recorded
# Usage: python sa1_prep.py <游戏 root> <work dir>
import sys, os, re, json, hashlib
ROOT, W = sys.argv[1:3]; HERE = os.path.dirname(os.path.abspath(__file__)); os.makedirs(W, exist_ok=True); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); rd = lambda p: open(p, encoding='utf-8').read()
LAB = os.path.join(ROOT, 'Starship-Unreal-Lab'); RT = os.path.join(LAB, 'Plugins', 'WayfarerRuntime', 'Source', 'WayfarerRuntime', 'Private'); UI17 = os.path.dirname(HERE)
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-UI-17-supply-agreement-main505.json'); CON = json.load(open(CONP, encoding='utf-8'))
assert sha(os.path.join(UI17, 'staging-p0', 'SHA256SUMS.txt')) == CON['authorBase']['sha256sums'], 'P0 must stay frozen'
SNP = CON['inputs']['nativeSnapshots']['path']; INP = CON['inputs']['initialOffers']['path']
assert sha(SNP) == CON['inputs']['nativeSnapshots']['sha256'] and sha(INP) == CON['inputs']['initialOffers']['sha256'], 'native inputs changed: read them again'
SN = json.load(open(SNP, encoding='utf-8')); IO = json.load(open(INP, encoding='utf-8'))
cat = rd(os.path.join(RT, 'WayfarerCatalog.cpp'))
places = dict(re.findall(r'\{TEXT\("([a-z_]+)"\),TEXT\("([^"]+)"\),FVector3f', cat))
contracts = {m[0]: {'name': m[1], 'destination': m[2], 'origin': m[3]} for m in re.findall(r'\{TEXT\("(belt_supply_\d)"\),TEXT\("([^"]+)"\),\{[^}]*\},\d+,(?:true|false),TEXT\("([a-z_]*)"\),\d+,\d+,\d+,(?:true|false),TEXT\("([a-z_]*)"\)', cat)}
assert sorted(contracts) == ['belt_supply_1', 'belt_supply_2', 'belt_supply_3'] and all(c['origin'] == 'outer_hub' and c['destination'] == 'belt_mine' for c in contracts.values()), contracts
assert places['outer_hub'] == '北辰补给站' and places['belt_mine'] == '砾环采掘点'
for f in SN['frames']: assert f['originName'] == places[f['origin']] and f['destinationName'] == places[f['offer']['destination']], f['state']
# fixed words of the card and where they are in the current source
WORDS = {'供货批次': 'WayfarerWorkbench298.inl', '第 %d / 3 批': 'WayfarerWorkbench298.inl', '其中履约奖励': 'WayfarerWorkbench298.inl', '完成三批奖励': 'WayfarerWorkbench298.inl',
         '本批净收入上限': 'WayfarerWorkbench298.inl', '已结算净收入': 'WayfarerWorkbench298.inl', '查看交付   F1': 'WayfarerWorkbench298.inl', '已接单': 'WayfarerWorkbench298.inl',
         '重试接单': 'WayfarerWorkbench298.inl', '接单未保存，委托未生效。': 'WayfarerWorkbench298.inl', '看装货   F3': 'WayfarerWorkbench298.inl', '本港委托': 'WayfarerWorkbench298.inl', '异地机会': 'WayfarerWorkbench298.inl',
         '委托': 'WayfarerWorkbench298.inl', '本趟委托': 'WayfarerWorkbench298.inl', '货量': 'WayfarerWorkbench298.inl', '接取委托': 'WayfarerView.cpp', '一键装货': 'WayfarerView.cpp', '查看新订单': 'WayfarerView.cpp',
         '三批供货已完成。': 'WayfarerContractProgression.cpp', '交付并卸货': 'WayfarerWorkbench298.inl', '重试交付': 'WayfarerWorkbench298.inl', '交付保存失败，货物和余额未变。': 'WayfarerClientHUD.cpp',
         '航行   F1': 'WayfarerClientHUD.cpp', '靠港   F2': 'WayfarerClientHUD.cpp', '作业   F3': 'WayfarerClientHUD.cpp'}
LOC = {}
for w, f in WORDS.items():
    t = rd(os.path.join(RT, f)); assert 'TEXT("' + w + '")' in t or '"' + w + '"' in t, ('word not in the current source: read it again', w, f); i = t.index(w); LOC[w] = '%s:%d' % (f, t[:i].count('\n') + 1)
# words of the MAIN505 copy that the engineering F2 source does not have (shown, and reported as differences)
CONTRACT_ONLY = {'三批已完成': CON['copy']['done'], '本批实收': CON['copy']['finalNet'], '路线': 'P0 row (engineering F2 shows 去向 only)'}
for w in CONTRACT_ONLY: assert w not in rd(os.path.join(RT, 'WayfarerWorkbench298.inl')), w
frames = {f['state']: f for f in SN['frames']}
for k, n in (('first', 'browse-batch1'), ('second', 'browse-batch2-hidden'), ('third', 'browse-batch3-hidden')):
    frames[n] = {'state': n, 'source': INP + '#' + k, 'stage': 'available', 'dock': None, 'offer': IO[k], 'origin': None, 'originName': None, 'destinationName': None,
                 'canAccept': None, 'canLoad': None, 'canDeliver': None, 'canNext': None, 'completedDeliveries': None, 'business': None, 'partial': 'offer only (initial-offers.json): no frame-level fields'}
DATA = {'contract': {'path': os.path.relpath(CONP, ROOT).replace('\\', '/'), 'sha256': sha(CONP)}, 'inputs': {'snapshots': {'path': SNP, 'sha256': sha(SNP)}, 'initialOffers': {'path': INP, 'sha256': sha(INP)}},
        'names': {'places': {k: places[k] for k in ('outer_hub', 'belt_mine')}, 'contracts': contracts}, 'words': LOC, 'contractOnly': CONTRACT_ONLY,
        'sourceHashes': {f: sha(os.path.join(RT, f)) for f in sorted(set(WORDS.values()) | {'WayfarerCatalog.cpp'})}, 'copy': CON['copy'], 'order': ['browse-batch1', 'first-arrived', 'first-settled', 'final-offer-state', 'final-arrived', 'final-refused', 'final-settled', 'completed-at-origin'],
        'frames': frames}
json.dump(DATA, open(os.path.join(W, 'supply-p1.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('SA1_PREP', len(frames), 'frames,', len(LOC), 'located words')
