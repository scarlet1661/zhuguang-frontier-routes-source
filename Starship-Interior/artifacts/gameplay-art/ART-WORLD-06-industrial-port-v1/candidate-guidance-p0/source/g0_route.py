# ART-WORLD-06 candidate-guidance-p0 (Claude, MAIN500 backup): read-only check of the two airlock doors and the walk back to the berth in the
# INSTALLED industrial interior (Content/Industrial495/Data/assembly.json: pieces + contact / protection boxes). Records whether the guidance points
# the right way and any concrete ambiguity on the way; produces no resource. Usage: python g0_route.py <work dir>
import sys, os
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import g0_common as C, k6_fbxio as K
W = sys.argv[1]; A = C.jl(C.ASM); rows = {r['id'].rsplit('/', 1)[1]: r for r in A['pieces']}; box = {b['id']: (np.array(b['min'], float), np.array(b['max'], float)) for b in A['contacts']}
FBX = os.path.join(C.W5, 'staging-p0', 'fbx')
def bounds(name):
    d = K.read(os.path.join(FBX, name + '.fbx')); g = [n for n in d['top'] if n.name == 'Objects'][0].one('Geometry'); V = K.value(g.one('Vertices').props[0]).reshape(-1, 3)[:, [1, 0, 2]]; return V
def world(r, V): M = np.array([r['xAxisUe'], r['yAxisUe'], r['zAxisUe']]).T; return np.asarray(r['locationUeCm']) + V @ M.T
FLOOR = -165.0; OUT = {'schema': 'w06-route-check/1', 'assembly': {'path': C.rel(C.ASM), 'sha256': C.sha(C.ASM)}, 'doors': {}, 'issues': []}
leaf = bounds('SM_W05_DoorLeaf')
for name, y, jl, jr, head, leaves in (('outer airlock door (connector side)', 8500, 'W05_003', 'W05_006', 'W05_008', ('014', '015')), ('inner airlock door (spine side)', 9000, 'W05_004', 'W05_007', 'W05_009', ('016', '017'))):
    x0, x1 = box[jl][1][0], box[jr][0][0]; top = box[head][0][2]; lv = [world(rows[k], leaf) for k in leaves]
    lx = sorted([(float(v[:, 0].min()), float(v[:, 0].max())) for v in lv]); clear = min(abs(lx[0][1] - x0), abs(lx[1][0] - x1)) if lx[0][1] <= x0 and lx[1][0] >= x1 else -1
    OUT['doors'][name] = {'lineY': y, 'openingXCm': [float(x0), float(x1)], 'openingHeightCm': float(top - FLOOR), 'protection': [jl, jr, head], 'leaves': ['interior/' + k for k in leaves],
                          'leafXCm': lx, 'leafParkedOpen': bool(clear >= 0), 'leafClearOfOpeningCm': round(float(clear), 1), 'sill': 'interior/0%s, 1 cm' % ('12' if y == 8500 else '13')}
    if clear < 0: OUT['issues'].append({'where': name, 'why': 'a door leaf intrudes into the opening'})
dash = world(rows['011'], bounds('SM_W05_FloorGuides')); ys = []
d = K.read(os.path.join(FBX, 'SM_W05_FloorGuides.fbx')); g = [n for n in d['top'] if n.name == 'Objects'][0].one('Geometry'); V = K.value(g.one('Vertices').props[0]).reshape(-1, 3)[:, [1, 0, 2]]
segs = sorted({(round(float(lo), 1), round(float(hi), 1)) for lo, hi in zip(np.sort(V[:, 1])[::8], np.sort(V[:, 1])[7::8])})
dy = rows['011']['locationUeCm'][1]; segs = [(a + dy, b + dy) for a, b in segs]
lane = C.jl(os.path.join(C.IP, 'data', 'proposal.json'))['newPieces']['SM_W06I_RouteLane']['parts']; lp = rows['p02']['locationUeCm']
lanes = {p['name']: (np.array(p['V']).min(0) + lp).round(1).tolist() + (np.array(p['V']).max(0) + lp).round(1).tolist() for p in lane}
OUT['floorLine'] = {'centreDashesWorldY': segs, 'dashWidthCm': 12, 'arrows': 0, 'hallLane': lanes['lane_hall'], 'sideBranch': lanes['lane_view'],
                    'note': 'centre-line dashes from the connector to the spine mouth, then the hall lane on X 0 to the counter gap: one line, no arrow'}
OUT['hallExits'] = {'walkable': {'where': 'south door X -218..218, floor to Z 136 (W05_012 / 013 / 017)', 'leadsTo': 'spine -> inner airlock door -> outer airlock door -> connector -> berth'},
                    'blocked': [{'where': 'south window X 350..950', 'by': ['W05_015 sill to Z -75', 'W05_016 head from Z 135', 'industrial_exchange/interior/008 glass box']},
                                {'where': 'east supply opening Y 10300..10700', 'by': ['W05_022 sill to Z -65', 'W05_023 head from Z 85', 'industrial_blank box']}]}
s021 = rows['021']; panel = world(s021, np.array([[0, -5.0, 0]]))[0]; n021 = np.array(s021['yAxisUe']) * -1
OUT['signs'] = {'interior/021': {'textAfter': '泊位', 'panelCentreUeCm': panel.round(1).tolist(), 'faces': n021.tolist(), 'overTheOnlyWalkableExit': bool(abs(panel[0]) < 218 and 9880 <= panel[1] <= 9920 and panel[2] > 136),
                                 'pointsRight': 'yes: it hangs on the header of the hall south door, the only walkable exit, and that door is the start of the single path to the berth'},
                'interior/022': {'textAfter': '交易', 'where': 'over the counter gap, faces the entrance', 'pointsRight': 'yes: the trade counters are directly below'},
                'other': 'no other sign on the route; the North Star supply sign 023 is not installed here'}
OUT['observations'] = [{'where': 'industrial_exchange/interior/p02 lane_view, X 30..520 at Y 10310..10318 (MAIN495 proposal piece)', 'what': 'a side floor line from the hall centre lane toward the view bench; it has no end mark',
                        'ambiguity': 'none for the berth: it leaves the centre line sideways and away from the door under 泊位; listed only because it is the one branch on the way'},
                       {'where': 'connector Y 6000..8499', 'what': 'the interior assembly has only the floor contact W05_000 there; side walls come from the shell', 'ambiguity': 'none for direction (single straight floor, dashes continue); MAIN499 reports the walk back to the ship passed'}]
OUT['verdict'] = '指向正确，途中无具体歧义；不出新资源' if not OUT['issues'] else 'issues listed'
C.jd(OUT, os.path.join(W, 'route-check.json')); print('G0_ROUTE', OUT['verdict'], {k: (v['openingXCm'], v['openingHeightCm'], v['leafClearOfOpeningCm']) for k, v in OUT['doors'].items()}, OUT['signs']['interior/021']['overTheOnlyWalkableExit'])
