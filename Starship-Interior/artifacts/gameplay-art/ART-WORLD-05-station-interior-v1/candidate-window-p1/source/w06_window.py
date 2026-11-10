# ART-WORLD-05 candidate-window-p1 (Claude, MAIN428 follow-up): replacement candidate for SM_W04_Hub_Terminal with the view window opened. numpy only.
# The piece is rebuilt by the FROZEN site data (w04_sites.py, byte copy): Piece.span is intercepted for exactly two boxes of the terminal, everything else is
# produced by the frozen code unchanged.
#   front wall, +X half   (300, 8302, -211)..(1214, 8490, 365)  ->  two piers, a sill and a head around the hole X 350..1000, Z -75..135, plus four frame bars
#   window band, +X half  (424, 8294, -20)..(3000, 8306, 260)   ->  the part right of the hole and a strip above it
# The sill, the head and the strip sit 1 cm inside the old faces so that no two faces share a plane; the pivot, the slots and every other box are the frozen ones.
# Also written: the collision difference, the install index and the sight-line table. Usage: python w06_window.py <游戏 root> <work dir>
import sys, os, json, hashlib
import numpy as np
G, WORK = sys.argv[1:3]; SRC = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import w04_kit as K, w04_sites as SI, w04_geom as GE, w05_fbx as FX
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def gp(rel): return os.path.join(G, rel.replace('/', os.sep))
def jd(o, p): json.dump(o, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
CONP = 'Starship-Unreal-Lab/Docs/ArtContracts/ART-WORLD-05-station-interior-main428-followup.json'; CON = json.load(open(gp(CONP), encoding='utf-8')); CUT = CON['authorAllowedChange']['cutRegionSiteUeCm']; LO, HI = np.array(CUT['min'], float), np.array(CUT['max'], float)
GA = 'Starship-Interior/artifacts/gameplay-art/'; W04 = GA + 'ART-WORLD-04-outer-belt-v1/staging-p0'; W05 = GA + 'ART-WORLD-05-station-interior-v1/staging-p0'; NAME = 'SM_W04_Hub_Terminal'
assert sha(gp(W05 + '/SHA256SUMS.txt')) == CON['frozenBase']['sha256'] and sha(os.path.join(SRC, 'w04_sites.py')) == sha(gp(W04 + '/source/w04_sites.py'))
for d in ('npz', 'data'): os.makedirs(os.path.join(WORK, d), exist_ok=True)
WALL = ((300, 8302, -211), (1214, 8490, 365)); BAND = ((424, 8294, -20), (3000, 8306, 260)); x0, x1, z0, z1 = LO[0], HI[0], LO[2], HI[2]; seen = []; orig = K.Piece.span
def span(self, lo, hi, slot):
    key = (tuple(lo), tuple(hi))
    if self.name == NAME and key == WALL:
        seen.append('wall'); D = SI.DRK
        orig(self, (300, 8302, -211), (x0, 8490, 365), slot); orig(self, (x1, 8302, -211), (1214, 8490, 365), slot)                 # piers: their inner faces are the hole sides
        orig(self, (x0 - 1, 8303, -210), (x1 + 1, 8489, z0), slot); orig(self, (x0 - 1, 8303.5, z1), (x1 + 1, 8488.5, 364), slot)      # sill and head: their faces are the hole bottom and top
        for a, b in (((x0 - 2, 8297, z0 - 2), (x0 + 6, 8493, z1 + 2)), ((x1 - 6, 8297, z0 - 2), (x1 + 2, 8493, z1 + 2)), ((x0 - 1.5, 8297.5, z0 - 2.5), (x1 + 1.5, 8492.5, z0 + 6)), ((x0 - 1.5, 8297.5, z1 - 6), (x1 + 1.5, 8492.5, z1 + 2.5))): orig(self, a, b, D)
    elif self.name == NAME and key == BAND:
        seen.append('band'); orig(self, (x1 + 2.5, 8294, -20), (3000, 8306, 260), slot); orig(self, (424, 8295, z1 + 3), (x1 + 3, 8305, 258), slot)
    else: orig(self, lo, hi, slot)
K.Piece.span = span; site = SI.outer_hub(); K.Piece.span = orig; assert sorted(seen) == ['band', 'wall'], seen
P = next(p for p in site['unique'] if p.name == NAME); V, F, S = P.arrays(); np.savez(os.path.join(WORK, 'npz', NAME + '.npz'), V=V, F=F, S=S); T = P.tris_ue()
old = FX.read(gp(W04 + '/fbx/%s.fbx' % NAME)); A4 = json.load(open(gp(W04 + '/data/assembly.json'), encoding='utf-8'))['sites']['outer_hub']; e4 = next(e for e in A4['instances'] if e['piece'] == NAME); TO = FX.place(old['localUe'], e4)
assert np.allclose(P.pivot, e4['locationUeCm']) and P.slots == old['materials']
key = lambda X: {tuple(sorted(map(tuple, np.round(t, 3)))) for t in X}; ko, kn = key(TO), key(T); gone = np.array([k not in kn for k in map(lambda t: tuple(sorted(map(tuple, np.round(t, 3)))), TO)]); new = np.array([k not in ko for k in map(lambda t: tuple(sorted(map(tuple, np.round(t, 3)))), T)])
cop = GE.coplanar_pairs(T / 100.0); inside = GE.tri_box_hits(T, LO, HI, eps=-0.05)
print('terminal: old %d tris, new %d (+%d); removed %d, added %d; coplanar %d; triangles crossing the cut box %d (frame bars only: %s)' % (len(TO), len(T), len(T) - len(TO), int(gone.sum()), int(new.sum()), len(cop), int(inside.sum()), sorted(set(S[inside].tolist()))))
for h in cop[:6]: print('   coplanar', h)
# ---- collision difference and install index
A5 = json.load(open(gp(W05 + '/data/assembly.json'), encoding='utf-8')); box = lambda i, kind, lo, hi, what: {'id': i, 'kind': kind, 'minUeCm': [float(x) for x in lo], 'maxUeCm': [float(x) for x in hi], 'what': what}
jd({'schema': 'w05-window-p1-collision-diff/1', 'status': 'proposal only, default OFF; runtime collision is engineering-owned', 'base': {'path': W05 + '/data/collision-proposal.json', 'sha256': sha(gp(W05 + '/data/collision-proposal.json')), 'note': 'its 27 boxes stay as they are'},
    'removeFromShellContact': box('W04_Terminal_frontWall_plusX', 'wall', WALL[0], WALL[1], 'the old solid front wall block of the shell: any contact taken from it must go, the hole is open now'),
    'add': [box('W05W_pierLeft', 'wall', (300, 8302, -211), (x0, 8490, 365), 'shell front wall left of the hole'), box('W05W_pierRight', 'wall', (x1, 8302, -211), (1214, 8490, 365), 'shell front wall right of the hole'),
            box('W05W_sill', 'wall', (x0, 8303, -210), (x1, 8489, z0), 'shell front wall under the hole'), box('W05W_head', 'wall', (x0, 8303.5, z1), (x1, 8488.5, 364), 'shell front wall over the hole'),
            box('W05W_guardShell', 'glassGuard', (x0, 8393, z0), (x1, 8399, z1), 'fall guard in the shell hole: its own blocking box, separate from the wall'),
            box('W05W_guardHall', 'glassGuard', (350, 9887, -75), (950, 9893, 135), 'fall guard at the hall window pane (SM_W05_Pane_View)')] +
           [box('W05W_static_%s' % a['id'].split('/')[-1], 'staticBlock', a['boundsUeCm'][0], a['boundsUeCm'][1], '%s: simple static block' % a['what']) for a in A5['instances'] if a['piece'] in ('SM_W05_Counter', 'SM_W05_Bench')]}, os.path.join(WORK, 'data', 'collision-diff.json'))
jd({'schema': 'w05-window-p1-install/1', 'replace': {'piece': NAME, 'frozen': {'path': W04 + '/fbx/%s.fbx' % NAME, 'sha256': sha(gp(W04 + '/fbx/%s.fbx' % NAME)), 'triangles': int(len(TO))}, 'candidate': {'path': 'fbx/%s.fbx' % NAME, 'triangles': int(len(T))},
    'placement': {k: e4[k] for k in ('locationUeCm', 'xAxisUe', 'yAxisUe', 'zAxisUe', 'scale')}, 'slots': P.slots, 'note': 'same pivot, same placement, same ordered slot list; swap the file, nothing else moves'},
    'unchangedByReference': [{'path': W04 + '/SHA256SUMS.txt', 'sha256': sha(gp(W04 + '/SHA256SUMS.txt')), 'what': 'every other WORLD-04 piece and its assembly'}, {'path': W05 + '/SHA256SUMS.txt', 'sha256': sha(gp(W05 + '/SHA256SUMS.txt')), 'what': 'the interior: assembly, anchors, module index, guidance'}],
    'backupIndex': {'windowFrame': 'four dark bars lining the hole, part of the replacement piece (slot %s); 8 cm wide, 6 cm into the opening' % SI.DRK, 'glass': 'no pane in the shell hole; SM_W05_Pane_View in the hall wall stays the one pane, translucent material is engineering-owned',
                    'staticContacts': 'two counter modules and the bench: see collision-diff.json staticBlock entries'}, 'cutRegionSiteUeCm': CUT,
    'declared': 'the sill, the head and the band strip above the hole stand 1 cm behind the old wall face / band face (hidden joints); no vertex outside the two replaced boxes moved'}, os.path.join(WORK, 'data', 'install-index.json'))
jd({'old': int(len(TO)), 'new': int(len(T)), 'added': int(len(T) - len(TO)), 'removedTriangles': int(gone.sum()), 'newTriangles': int(new.sum()), 'coplanarPairs': len(cop), 'slots': P.slots, 'pivotUeCm': [float(x) for x in P.pivot]}, os.path.join(WORK, 'data', 'build-log.json'))
ok = not cop and len(T) - len(TO) <= CON['authorAllowedChange']['limits']['newTrianglesMax'] and int(gone.sum()) <= 24 and set(S[inside].tolist()) <= {P.slots.index(SI.DRK)}; print('W06_WINDOW', 'OK' if ok else 'FAILED'); sys.exit(0 if ok else 1)
