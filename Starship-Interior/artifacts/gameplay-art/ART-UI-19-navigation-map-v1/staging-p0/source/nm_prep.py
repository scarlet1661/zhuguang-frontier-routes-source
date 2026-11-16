# ART-UI-19 navigation map staging-p0 (Claude, MAIN573): data preparation for the clickable F1 route map sample.
# Reads only locked sources (SHA-checked against the contract): the nine nodes and their system-metre positions (contract staticNodes = direct evaluation of
# WFStellar::Locations), place kinds from WayfarerCatalog.cpp Places() (surface flag -> the installed words 地表港 / 空间站), contract names / pickup / delivery
# ports from WayfarerCatalog.cpp History() rows, the UI15 colours and marks (reused, not copied into the player card), and the installed copy this sample uses.
# Writes nav.json: systems, nodes, the top-down projection (screen right = +X, screen up = +Z, Y dropped), clusters (single link < 1e9 m) with their local zoom
# insets, catalog contracts, colours and the vocabulary (installed words with source anchors + the few new words). Usage: python nm_prep.py <out dir>
import sys, os, json, hashlib, re, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig')); rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/')
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-UI-19-navigation-map-main573.json'); CT = jl(CONP)
src_ok = []
for s in CT['sourceOwnership']:
    assert sha(s['path']) == s['sha256'], s['path']; txt = open(s['path'], encoding='utf-8').read().split('\n')
    for a in s['anchors']:
        for ln in a['lines']: assert a['text'] in txt[ln - 1], (s['path'], a['text'], ln)
    src_ok.append({'path': rel(s['path']), 'sha256': s['sha256'], 'anchors': len(s['anchors'])})
for r in CT['reuse']: assert sha(r['path']) == r['sha256'], r['path']
P = {s['path'].rsplit('\\', 1)[1]: s['path'] for s in CT['sourceOwnership']}
cat = open(P['WayfarerCatalog.cpp'], encoding='utf-8').read()
places = {m.group(1): {'name': m.group(2), 'surface': m.group(3) == 'true'} for m in re.finditer(r'\{TEXT\("(\w+)"\),TEXT\("([^"]+)"\),FVector3f\([^)]*\),(?:true|false)(?:,(true|false))?', cat)}
contracts = []
for m in re.finditer(r'\{TEXT\("(\w+)"\),TEXT\("([^"]+)"\),\{[^}]*\},(\d+),(true|false),TEXT\("(\w*)"\)(?:,\d+,\d+,\d+,(?:true|false)(?:,TEXT\("(\w*)"\))?)?', cat):
    contracts.append({'id': m.group(1), 'name': m.group(2), 'delivery': m.group(5) or None, 'pickup': m.group(6) or None})
nodes = []
for n in CT['staticNodes']:
    assert n['id'] in places and places[n['id']]['name'] == n['name'], n['id']
    nodes.append({'id': n['id'], 'name': n['name'], 'system': n['systemId'], 'pos': n['positionSystemMetres'], 'kind': '地表港' if places[n['id']]['surface'] else '空间站'})
# ---------------- projection + clusters per system
def clusters(ns):
    par = {n['id']: n['id'] for n in ns}
    def f(a):
        while par[a] != a: a = par[a]
        return a
    for a in ns:
        for b in ns:
            if a['id'] < b['id'] and math.dist(a['pos'], b['pos']) < 1e9: par[f(b['id'])] = f(a['id'])
    out = {}
    for n in ns: out.setdefault(f(n['id']), []).append(n['id'])
    return [sorted(v, key=lambda i: [x['id'] for x in ns].index(i)) for v in out.values()]
systems = []
for sid, title in (('home', '本星系'), ('neighbor_industrial', '跨星系')):
    ns = [n for n in nodes if n['system'] == sid]; systems.append({'id': sid, 'tab': title, 'nodes': [n['id'] for n in ns], 'clusters': clusters(ns)})
# ---------------- vocabulary: every word the player card can show
INST = {
 '航线与船务': 'WayfarerWorkbench298.inl:1022 services:show', '目的地': 'WayfarerInterfaceCopy225.inl page.route.dest_header (after)', '当前停靠': 'WayfarerInterfaceCopy225.inl page.route.here (after)',
 '启航': 'WayfarerInterfaceCopy225.inl page.route.btn_depart (after) + " · C" as in WayfarerClientHUD.cpp:997', '重试保存': 'WayfarerInterfaceCopy225.inl page.route.btn_retry (after)',
 '外缘矿带': 'WayfarerClientHUD.cpp:988 list heading', '空间站': 'WayfarerRoutePreview.cpp destinationType', '地表港': 'WayfarerRoutePreview.cpp destinationType',
 '量子 {seconds} 秒': 'WayfarerInterfaceCopy225.inl page.route.row (after): {type} · 量子 {seconds} 秒', '跨星系跃迁 · 约 {n}秒': 'WayfarerRoutePreview.cpp Summary()',
 '已在此港，无需航行。': 'WayfarerRoutePreview.cpp Query reason', '当前无法规划这条航线。': 'WayfarerRoutePreview.cpp Query reason', '当前港没有这条跨星系航道。': 'WayfarerRoutePreview.cpp ForSession reason',
 '需先恢复寂静中继站。': 'WayfarerRoutePreview.cpp ForSession reason', '需安装跃迁核心。': 'WayfarerRoutePreview.cpp ForSession reason', '只读存档无法启航。': 'WayfarerRoutePreview.cpp ForSession reason',
 '请先完成当前委托。': 'WayfarerRoutePreview.cpp ForSession reason', '保存失败，本次操作未生效。': 'WayfarerSession.cpp:80 Commit failure (ChooseDestination commits through it)',
 '存档受保护，当前不能启航。': 'WayfarerView.cpp DepartureHint', '请等待装卸和搬运车返回完成，再启航。': 'WayfarerView.cpp DepartureHint', '航行中只能查看；停靠后再选择。': 'WayfarerTransportChoices.cpp Choice reason',
 '委托': 'WayfarerWorkbench298.inl Orders299 heading', '需在{port}接单': 'WayfarerClientHUD.cpp OrdersPanel', '交付地': 'WayfarerWorkbench298.inl helm stat', '本港委托': 'WayfarerWorkbench298.inl Orders299 tab',
 '查看委托': 'installed caption (grep: TEXT("查看委托"))', '取消': 'installed caption (grep: TEXT("取消"))'}
NEW = {'设为目的地': 'confirm the previewed port (one existing port:<id> commit); no installed caption separates preview from commit',
       '本星系': 'map tab for systemId home; no installed system name', '跨星系': 'map tab for systemId neighbor_industrial; word taken from the installed 跨星系跃迁 / 跨星系航道',
       '看委托   F2': 'local not-yet-accepted task: opens the existing Orders299 detail on the F2 bench (pattern of the installed 看装货   F3 / 查看交付   F1)'}
col = jl(os.path.join(GA, 'ART-UI-15-destination-overview-v1', 'staging-p0', 'overview.json'))['colours']
nav = {'schema': 'nm-prep/1', 'task': 'MAIN573 ART-UI-19', 'contract': {'path': rel(CONP), 'sha256': sha(CONP)}, 'sources': src_ok, 'gameplayEnabled': False,
       'projection': 'top-down per system: screen right = +X, screen up = +Z (system metres, Y dropped); one scale per view; clusters of ports closer than 1e9 m get a local zoom inset with their own scale',
       'systems': systems, 'nodes': nodes, 'contracts': contracts, 'colours': col, 'coloursFrom': rel(os.path.join(GA, 'ART-UI-15-destination-overview-v1', 'staging-p0', 'overview.json')),
       'vocabulary': {'installed': INST, 'new': NEW}}
json.dump(nav, open(os.path.join(OUT, 'nav.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('NAV', len(nodes), 'nodes', [(s['id'], s['clusters']) for s in systems], len(contracts), 'contracts')
