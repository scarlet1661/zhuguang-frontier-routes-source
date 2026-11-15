# ART-SHIP-C03 candidate-p25-cockpit-lighting (Claude, MAIN523): assemble the analysis-only delivery. The single evaluated layout (p25_layout.py, one
# geometric correction applied), original / evaluated / rollback values, mounting / light-path checks, fixture matrices, and the direct-light map
# (p25_light_map.py) for baseline, MAIN521, the first layout and the corrected layout. Applies the contract stop rule: the layout removes the MAIN520
# hotspot but cannot be shown to fix the MAIN521 failure (stair-view ceiling / upper frame lost, approach no gain), so no positioning image is made.
# Usage: python p25_analysis.py <work dir with lights.json, layout-checks.json, light-map.json, light-map-first.json, configs.json> <out lighting-layout.json>
import sys, os, json, hashlib
WORK, OUT = sys.argv[1], sys.argv[2]; HERE = os.path.dirname(os.path.abspath(__file__)); SHIP = os.path.dirname(HERE); GAME = os.path.abspath(os.path.join(SHIP, '..', '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
jl = lambda p: json.load(open(p, encoding='utf-8')); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
CON = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-SHIP-C03-cockpit-lighting-main523.json'); assert sha(CON) == '4abc1f59ea8fabdce1b3db6908ca0b804aa4bc075c0199c644472205d6aee352'; CT = jl(CON)
LI, CK, LM, LF, CF = (jl(os.path.join(WORK, f)) for f in ('lights.json', 'layout-checks.json', 'light-map.json', 'light-map-first.json', 'configs.json'))
BASE = {b['id']: b for b in CT['baselineLights']}; EV = {l['id']: l for l in LI}
def pick(v, keys): return {k: v[k] for k in keys if k in v}
F = ('position', 'direction', 'preset', 'type', 'sourceIntensity', 'rangeCm', 'coneDegrees', 'color')
lights = {}
for k in ('cockpit_ambient', 'helm_stair', 'cockpit_task'):
    e = EV[k]; lights[k] = {'original': (dict(pick(BASE[k], F), fixtureMatrix=BASE[k]['fixture']['matrix'], fixtureMesh=BASE[k]['fixture']['mesh']) if k in BASE else None),
                            'evaluated': dict(pick(e, F), fixtureMatrix=e['fixture']['matrix'], fixtureMesh=e['fixture']['mesh'], housing=e['fixture']['housing'], lens=e['fixture']['lens'], engineeringPlanned=e['engineeringPlanned']),
                            'rollback': ('restore "original" exactly (light and fixture matrix)' if k in BASE else 'remove the light and its SM_C03_Fixture_Task instance'),
                            'whatItLights': CK['layout'][k].get('lights', 'unchanged position / direction; only the planned per-light source radius differs'),
                            'checks': CK['checks'].get(k, 'fixture, position and direction unchanged (installed P12 seat)')}
def row(m, cfg, view, cls):
    r = m['views'][cfg][view]; return None if cls not in r else {'meanLux': r[cls]['meanLux'], 'maxLux': r[cls]['maxLux'], 'shareNoDirect': r[cls]['shareBelow0p02']}
CLS = {'approach': ('console', 'seat', 'supports', 'screens', 'header', 'deck'), 'seated': ('screens', 'header', 'closure', 'reveal'), 'stairs': ('ceiling', 'header', 'wallLiner', 'closure', 'console', 'seat', 'screens')}
metrics = {}
for name, (m, cfg) in {'baseline (installed)': (LM, 'baseline'), 'MAIN521 (in-place downward spot, rejected)': (LM, 'main521'), 'first layout (before the one correction)': (LF, 'candidate'), 'evaluated layout (after the one correction)': (LM, 'candidate')}.items():
    metrics[name] = {v: dict({c: row(m, cfg, v, c) for c in cs}, _allShareNoDirect=m['views'][cfg][v]['_all']['shareBelow0p02']) for v, cs in CLS.items()}
doc = {'schema': 'c03-main523-cockpit-lighting-layout/1', 'task': 'ART-SHIP-C03 MAIN523 cockpit lighting layout: analysis only (contract stop rule)', 'author': 'Claude', 'contract': {'path': os.path.relpath(CON, GAME).replace(os.sep, '/'), 'sha256': sha(CON)},
  'decision': {'result': 'STOP AT ANALYSIS - no positioning image, no capture recommended',
    'rule': CT['main']['stops'][2],
    'solvesMAIN520': 'yes by geometry: the cockpit_ambient cone edge stays 2 deg below the local ceiling plane (outer 88 on the lens normal) and helm_stair keeps its 78 deg spot, so no lamp lights the liner it is mounted on; direct ceiling maximum in the stair view drops from 825.6 to 1.11 lux (direct-only model)',
    'solvesMAIN521': 'not shown: MAIN521 lost the stair-view ceiling and upper frame because the ceiling left every cone; the evaluated layout keeps the ceiling out of cockpit_ambient for the same reason (that is what removes the hotspot) and tries to give it back with the low cockpit_task wash from the port wall. In the direct-only model the stair view still has 35.2% of ceiling rays and 25.9% of all rays without direct light (baseline 0.0% / 11.5%, MAIN521 100% / 49.2%), header mean 0.148 vs baseline 0.484 lux. Approach classes gain about 10% (console 0.54 vs 0.49, seat 0.88 vs 0.80), much less than MAIN521 (+85%), which already showed no normal-distance gain in the real capture. Neither result can be argued as a fix.',
    'whyNoFurtherAttempt': 'the contract allows one evidence-based geometric correction and it is used (first layout: stair share without direct light 0.439, almost MAIN521). The ceiling that the baseline makes readable from the stairs is the same surface that carries the hotspot; with real mounts only on that liner (or 1-2 m away on the side walls at 4.9 cd class), a further change would be an intensity or exposure change, which the contract forbids.',
    'engineeringSuggestion': 'one single-variable diagnostic, if engineering wants it: keep the installed baseline light (point, same position, intensity, preset) and change only its source radius 12 -> 2 cm (soft 0), then one 1080 stair-view capture. That tests the contract limit note directly (12 cm radius vs 6 / 4 cm ceiling gap is a geometric mismatch, not proven as the cause). It is a suggestion only, not part of this delivery; per-light fields are not wired yet.'},
  'lights': lights, 'unchangedLights': 'the other ten lights, exposure / local exposure / tone mapping, materials, screens, glass, silhouette, collision, mechanisms, saves, gameplay',
  'directLightMap': {'method': 'p25_light_map.py in Blender (CPU): 160x90 first-hit rays per camera, direct light only (UE candela = sourceIntensity x LampScale, inverse square with the UE radius window, squared spot falloff, shadow ray against the installed meshes, fixtures do not shadow). shareNoDirect = share of rays below 0.02 lux.',
    'cameras': LM['cameras'], 'configs': CF, 'metrics': metrics,
    'limits': ['direct light only: no bounce, no sky, no emissive screens, no exposure / eye adaptation; it shows where light lands, not how bright the frame looks', 'inner cone 60 for cockpit_ambient assumes the planned per-light field; the current runtime fixes inner 50 for Worklight spots', 'screens class: more direct light on the instrument screens is not a gain (+26% approach, +32% seated, +23% stairs)']},
  'positioningImages': [], 'p24': 'frozen; the right-front gap is recorded only, not changed',
  'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False, 'recommendedForCapture': False}}
json.dump(doc, open(OUT, 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('P25_ANALYSIS', doc['decision']['result']); print(json.dumps(metrics['evaluated layout (after the one correction)']['stairs'], ensure_ascii=False))
