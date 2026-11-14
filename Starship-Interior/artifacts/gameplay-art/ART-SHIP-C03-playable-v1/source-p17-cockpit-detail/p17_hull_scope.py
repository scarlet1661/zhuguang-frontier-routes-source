# ART-SHIP-C03 candidate-p17-cockpit-detail (Claude, MAIN510 backup): main hull + twin nozzle scope for phase 3 - measured table only, no mesh.
# Reads the installed P7 hull FBX (= P4 geometry with the P7 UV0; P7-r1 changed BC / ORM only), the P4 piece list (face order), P10 nozzle data,
# the installed C03 bindings and the ordinary-client exterior reviews. Usage: python p17_hull_scope.py <work dir>
import sys, os, json, hashlib, collections
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE)
import k6_fbxio as K, p17_common as C
WORK = sys.argv[1]; SHIP = C.SHIP; sha = C.sha; jl = C.jl
HULL = os.path.join(SHIP, 'candidate-p7-exterior-material', 'fbx', 'SM_C03_Hull.fbx'); P4 = jl(os.path.join(SHIP, 'candidate-p4-windshield', 'data', 'p4.json'))
P10 = os.path.join(SHIP, 'candidate-p10-plume-fit', 'data'); BIND = os.path.join(C.LAB, 'Content', 'Vessels', 'C03', 'bindings.json'); EV = os.path.join(C.LAB, 'Automation', 'Evidence')
doc = K.read(HULL); g = [n for n in doc['top'] if n.name == 'Objects'][0].one('Geometry'); V = K.value(g.one('Vertices').props[0]).reshape(-1, 3) * [1, -1, 1]
PVI = K.value(g.one('PolygonVertexIndex').props[0]); corner = np.where(PVI < 0, -PVI - 1, PVI); ends = np.where(PVI < 0)[0]; starts = np.r_[0, ends[:-1] + 1]
MI = K.value(g.one('LayerElementMaterial').one('Materials').props[0]); slots = C.slot_names(doc)
pf = []
for p in P4['hullPieces']: pf += [p['name']] * len(p['F'])
assert len(pf) == len(ends), (len(pf), len(ends))
grp = collections.OrderedDict()
for f, (a, b) in enumerate(zip(starts, ends)):
    name = pf[f]; key = name.rstrip('0123456789.').rstrip('_') if not name.startswith(('canopy_brow', 'cargo_door')) else name.rstrip('0123456789').rstrip('_')
    P = V[corner[a:b + 1]]; e = grp.setdefault(key, {'pieces': set(), 'faces': 0, 'triangles': 0, 'maxCorners': 0, 'slots': collections.Counter(), 'min': P.min(0), 'max': P.max(0)})
    e['pieces'].add(name); e['faces'] += 1; e['triangles'] += len(P) - 2; e['maxCorners'] = max(e['maxCorners'], len(P)); e['slots'][slots[int(MI[f])]] += 1; e['min'] = np.minimum(e['min'], P.min(0)); e['max'] = np.maximum(e['max'], P.max(0))
pieces = {k: {'pieceCount': len(v['pieces']), 'faces': v['faces'], 'triangles': v['triangles'], 'largestPolygonCorners': v['maxCorners'], 'slots': dict(v['slots']), 'minUECm': v['min'].round(1).tolist(), 'maxUECm': v['max'].round(1).tolist()} for k, v in grp.items()}
coat = np.concatenate([V[corner[a:b + 1]] for f, (a, b) in enumerate(zip(starts, ends)) if pf[f] == 'hull_shell_coat'])
stations = sorted(set(np.round(coat[:, 0], 1)))
B = jl(BIND); hull_bind = [m for m in B['scene']['meshes'] if m['id'] == 'SM_C03_Hull'][0]
mk = B['scene']['markers'] if 'markers' in B['scene'] else {}
REP = {'schema': 'c03-p17-hull-nozzle-scope/1', 'phase': 3, 'designOnly': True, 'noMeshNoTexture': True,
 'sources': {'hullFbx': {'path': os.path.relpath(HULL, C.GAME).replace('\\', '/'), 'sha256': sha(HULL), 'note': 'P7 = P4 geometry + P7 UV0; P7-r1 changed BC / ORM only'},
             'installed': {'mesh': hull_bind, 'materials': '/Game/Wayfarer/Inspection482/Wear/MI_C03_Exterior_mat_0000 / 0003 / 0004 / 0028, T_C03_Exterior_BC / ORM (P7-r1) + T_C03_Exterior_N (P7)'},
             'pieceList': 'candidate-p4-windshield/data/p4.json hullPieces (face order)', 'nozzles': jl(os.path.join(P10, 'nozzles.json')), 'coreSlot': jl(os.path.join(P10, 'core-slot.json'))['coreVersusPlume'],
             'exteriorEvidence': ['Materials480/terminal-r1/shipping/720/exterior-front.png', 'Materials480/terminal-r1/shipping/720/exterior-rear.png', 'Plume479/terminal-r1/shipping/720/navigation-rear.png', 'Materials480/normal-r1/visual-review.json', 'Plume479/normal-r1/visual-review.json']},
 'hull': {'triangles': int(sum(len(V[corner[a:b + 1]]) - 2 for a, b in zip(starts, ends))), 'slots': slots, 'coatLoftStations': len(stations), 'coatStationX': [stations[0], stations[-1]], 'pieces': pieces},
 'normalDistanceDefects': [
   {'where': 'twin main nozzles (nozzle_left / right, 18 faces each)', 'seen': 'ordinary berth rear view: two short dark drums with a flat end disc stuck on a flat tail; no bell depth, no throat, no mount', 'measured': 'closed 16-gon tube r 56, X -1685..-1610, flat exit disc = the core face on Hull mat_0003; lip ring r 68, X -1612..-1590'},
   {'where': 'tail_cap', 'seen': 'one flat dark plate behind both nozzles', 'measured': 'a single polygon, %d corners, at X -1600 (Y +-463, Z -44..298)' % pieces['tail_cap']['largestPolygonCorners']},
   {'where': 'hull_shell_coat / dark / insulation loft', 'seen': 'coarse flat facets on the blue-grey nose and aft at berth distance; the light cold section reads well', 'measured': '%d loft stations along X %.0f..%.0f; %d + %d + %d faces' % (len(stations), stations[0], stations[-1], pieces['hull_shell_coat']['faces'], pieces['hull_shell_dark']['faces'], pieces['hull_shell_insulation']['faces'])},
   {'where': 'nose_cap', 'seen': 'flat front plate under the canopy (front view)', 'measured': 'a single polygon, %d corners, at X 1200' % pieces['nose_cap']['largestPolygonCorners']},
   {'where': 'aux_exhaust', 'seen': 'third small drum between the nozzles, same flat-cap read', 'measured': '%d faces, X -1645..-1595' % pieces['aux_exhaust']['faces']}],
 'allowedLocalRefinement': [
   'nozzles: open bell with an inner cone / throat recessed behind the exit plane, a thicker lip with a gimbal or mounting ring, short fairing into the tail; exit centre (-1685, +-387, 79.67) and exit radius 56 unchanged',
   'core face: keep it a separate polygon set on the present slot until engineering opens a core slot / part (P10: no dynamic emission on Hull mat_0003)',
   'tail_cap: split into a recessed tail plate with nozzle housings and the aux exhaust surround, inside the present tail outline',
   'coat / dark / insulation loft: more stations or a second bevel row only where the facets read (nose and aft quarters), points kept on the present loft surface within 0.5 cm, outline sections unchanged',
   'nose_cap: shallow domed / bevelled cap inside the present outline',
   'reuse T_C03_Exterior_* (P7 / P7-r1) and the four private MI; at most one shared trim set if the bell interior needs it'],
 'protected': {
   'silhouette': 'outer loft outline (all stations), max width +-592, roof Z 411-448 (cooling fairing), belly Z -130; no growth beyond the present skin',
   'outlets': 'nozzle exit centres / radius and thrust markers (thrust_left / right), plume card / cone mapping of P10 (accepted MAIN478)',
   'openings': 'windscreen openings (P4) and canopy brows / mullion, cargo door openings and frames (X -920..-600 / -550..-230), airlock door / stair, gear bays and doors, radiators and louvres',
   'collision': '116 hull slices + interior boxes (accepted MAIN457); none added or moved',
   'slots': 'Hull slot names / order %s; core face stays on mat_0003 until a core slot is opened' % slots},
 'budgetSuggestion': {'phase3NetAddedLOD0': 'about 6,000 - 8,000 (nozzles 2 x 1,200, tail 800, loft refinement 2,000 - 3,000, nose 400), inside the 30,000 total (P16 2,792 + P17)', 'lod': 'Hull LOD1 = installed P7 hull'},
 'questionsForEngineering': ['Is a separate core part / slot wanted for the nozzle glow in phase 3, or does the core stay unlit?', 'Which exterior cameras are the phase-3 acceptance views (berth rear 3/4 as Materials480, navigation rear as Plume479)?']}
json.dump(REP, open(os.path.join(WORK, 'hull-nozzle-scope.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False, default=lambda o: o.tolist() if hasattr(o, 'tolist') else str(o))
print('P17_HULL_SCOPE', REP['hull']['triangles'], 'tris', len(stations), 'stations', {k: (v['faces'], v['largestPolygonCorners'], v['slots']) for k, v in pieces.items() if k in ('tail_cap', 'nose_cap', 'nozzle_left', 'nozzle_lip_left', 'aux_exhaust')})
