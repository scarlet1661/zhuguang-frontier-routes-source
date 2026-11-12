# ART-WORLD-06 interior-proposal-p0 (Claude, MAIN495 item 3): reviewable greybox of a short trade route inside the industrial port, reusing the
# accepted WORLD-05 interior (installed as /Game/Station434, site-local UE cm, the same local frame the industrial port copies from 北辰).
# Route: entrance (connector / airlocks from the pad) -> trade counter -> observation bench at the view pane -> back the same way to the ship.
# Kept: every installed interior piece at its installed transform (envelope, floors, door sills / leaves, counters, bench, pane, ceilings),
# including the supply booth behind the hall wall. Changed for this port only (proposal): the supply window opening is covered from the hall
# side by a blank panel and its sign blade is not placed (the industrial port offers trade only); two props-p0 pieces stand as non-interactive
# dressing along the +X wall behind a low rail; a thin floor lane marks the route. New pieces <= 2000 triangles, installed Station434 slots only.
# Usage: python p3_layout.py <work dir>  -> <work>/proposal.json (assembly, reuse table, new piece geometry, protection volumes)
import sys, os, json, math, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); W6 = os.path.dirname(HERE); GA = os.path.dirname(W6); GAME = os.path.dirname(os.path.dirname(os.path.dirname(GA))); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
W = sys.argv[1]; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8'))
INST = os.path.join(LAB, 'Content', 'Station434', 'Data', 'assembly.json'); A = jl(INST); W5 = os.path.join(GA, 'ART-WORLD-05-station-interior-v1', 'staging-p0'); PROPS = os.path.join(W6, 'props-p0')
OMIT = {'outer_hub/interior/023': 'sign blade over the supply window: the industrial port offers no supply service (trade only)'}
SLOTS = ['MI_W05_GreyWall', 'MI_W05_GreyDark', 'MI_W05_GreyAccent']; WALL, DARK, ACC = 0, 1, 2
BOXF = [(0, 1, 3, 2), (4, 5, 7, 6), (0, 1, 5, 4), (2, 3, 7, 6), (0, 2, 6, 4), (1, 3, 7, 5)]
def box(P, name, slot, x0, x1, y0, y1, z0, z1): P.append({'name': name, 'slot': slot, 'V': [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)], 'F': BOXF})
# ---- new pieces, each in its own local frame (UE cm), pivot as noted
NEW = {}
# supply opening: reveals at Y 10300 / 10700 (x 1000-1022), sill shelf top Z -62 (x 985-1040), head trim bottom Z 83: the blank fills the opening inside the wall thickness, 0.4 cm off every face
P = []; box(P, 'blank_panel', WALL, -3.0, 3.0, -199.6, 199.6, -72.1, 72.1); NEW['SM_W06I_SupplyBlank'] = {'pivot': 'centre of the panel (fills the supply opening inside the wall)', 'parts': P}
P = []
for i, y in enumerate([-425.0 + k * 106.25 for k in range(9)]): box(P, 'post_%d' % i, DARK, -2.5, 2.5, y - 2.5, y + 2.5, 0.0, 104.5)
box(P, 'top_rail', ACC, -3.0, 3.0, -428.0, 428.0, 104.0, 109.0); box(P, 'mid_rail', DARK, -2.0, 2.0, -426.0, 426.0, 55.0, 58.5); NEW['SM_W06I_DressingRail'] = {'pivot': 'floor centre of the rail', 'parts': P}
P = []; box(P, 'lane_hall', ACC, -4.0, 4.0, 0.0, 820.0, -0.3, 0.6); box(P, 'lane_view', ACC, 30.0, 520.0, 380.0, 388.0, -0.32, 0.58); NEW['SM_W06I_RouteLane'] = {'pivot': 'floor at the hall entrance centre (0, 9930, -165)', 'parts': P}
for k, v in NEW.items(): v['triangles'] = sum(2 * len(F) for p in v['parts'] for F in [p['F']])
assert sum(v['triangles'] for v in NEW.values()) <= 2000
ident = {'xAxisUe': [1.0, 0.0, 0.0], 'yAxisUe': [0.0, 1.0, 0.0], 'zAxisUe': [0.0, 0.0, 1.0]}; turn = {'xAxisUe': [-1.0, 0.0, 0.0], 'yAxisUe': [0.0, -1.0, 0.0], 'zAxisUe': [0.0, 0.0, 1.0]}
rows = []
for r in A['pieces']:
    nid = r['id'].replace('outer_hub/', 'industrial_exchange/'); name = r['asset'].rsplit('/', 1)[1]
    if r['id'] in OMIT: continue
    rows.append({'id': nid, 'status': 'reuse', 'asset': r['asset'], 'source': 'ART-WORLD-05 staging-p0/fbx/%s.fbx' % name, 'sourceSha256': sha(os.path.join(W5, 'fbx', name + '.fbx')),
                 'uassetSha256': sha(os.path.join(LAB, 'Content', 'Station434', 'Meshes', name + '.uasset')), 'locationUeCm': r['locationUeCm'], **{k: r[k] for k in ('xAxisUe', 'yAxisUe', 'zAxisUe')}})
add = [('blank', 'SM_W06I_SupplyBlank', 'proposal-new', [1007.0, 10500.0, 10.5], ident), ('rail', 'SM_W06I_DressingRail', 'proposal-new', [812.0, 10560.0, -165.0], ident), ('lane', 'SM_W06I_RouteLane', 'proposal-new', [0.0, 9930.0, -165.0], ident),
       ('rack', 'SM_W06_Prop_PartsRack', 'proposal-prop', [918.0, 10500.0, -165.0], turn), ('cabinet', 'SM_W06_Prop_PowerCabinet', 'proposal-prop', [944.0, 10880.0, -165.0], turn)]
for k, (tag, name, st, loc, ax) in enumerate(add):
    src = os.path.join(PROPS, 'fbx', name + '_LOD0.fbx') if st == 'proposal-prop' else None
    rows.append({'id': 'industrial_exchange/interior/p%02d' % k, 'status': st, 'asset': ('/Game/Industrial495/Props/' if st == 'proposal-prop' else '/Game/Industrial495/Interior/') + name, 'locationUeCm': loc, **ax,
                 'source': ('ART-WORLD-06 props-p0/fbx/%s_LOD0.fbx' % name) if src else 'this package fbx/%s.fbx' % name, 'sourceSha256': sha(src) if src else None, 'interaction': None if st != 'proposal-new' else 'none'})
# ---- protection volumes (site-local UE cm): walking route boxes (capsule 180 + margin) and clear door / opening boxes; nothing new may enter them
ZR = (-164.0, 56.0)
ROUTE = {'R1_connector': [(-100, 6050, ZR[0]), (100, 8470, ZR[1])], 'R2_airlock': [(-100, 8530, ZR[0]), (100, 8970, ZR[1])], 'R3_spine': [(-100, 9030, ZR[0]), (100, 9870, ZR[1])],
         'R4_hall_to_counter': [(-100, 9910, ZR[0]), (100, 10760, ZR[1])], 'R5_to_view_bench': [(100, 10230, ZR[0]), (560, 10420, ZR[1])], 'R6_view_bench_front': [(540, 10150, ZR[0]), (760, 10300, ZR[1])]}
DOORS = {'D1_outer_airlock_door': [(-94, 8485, -164.0), (94, 8515, 80.0)], 'D2_inner_airlock_door': [(-94, 8985, -164.0), (94, 9015, 80.0)], 'D3_spine_to_hall': [(-150, 9860, -164.0), (150, 9920, 83.0)]}
json.dump({'schema': 'w06-interior-proposal/1', 'site': 'industrial_exchange (proposal)', 'frame': 'site-local UE cm, the installed Station434 / outer_hub frame the industrial port copies (floor top Z -165)',
           'installedAssembly': {'path': os.path.relpath(INST, GAME).replace('\\', '/'), 'sha256': sha(INST)}, 'shellAtIndustrialPort': {'asset': '/Game/World428/Placed/SM_W04_Hub_Terminal', 'note': 'the industrial port keeps the window-less terminal (only outer_hub/006 is swapped to the Station434 shell)'},
           'slots': SLOTS, 'pieces': rows, 'omitted': [{'id': k.replace('outer_hub/', 'industrial_exchange/'), 'reason': v} for k, v in OMIT.items()], 'newPieces': NEW, 'route': ROUTE, 'doors': DOORS,
           'propsPackage': {'path': 'ART-WORLD-06-industrial-port-v1/props-p0', 'sha256sums': sha(os.path.join(PROPS, 'SHA256SUMS.txt'))}}, open(os.path.join(W, 'proposal.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('P3_LAYOUT', len(rows), 'rows', {k: v['triangles'] for k, v in NEW.items()})
