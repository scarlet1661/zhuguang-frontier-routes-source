# ART-SHIP-C03 candidate-p27-side-liner, backup (Claude, MAIN527): read-only map of the current C03 glass and the quantum effect layer - assets,
# slots, material references, the effect transform, depth test / depth write and visibility / view conditions. Every fact cites a source line found
# by text search in a file whose SHA is checked against the contract; anything only the native material asset can tell is listed separately as
# "to inspect natively". No render, no asset or code change. Usage: python p27_glass_quantum.py <out json>
import sys, os, json, hashlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import k6_fbxio as K
OUT = sys.argv[1]; SHIP = os.path.dirname(HERE); GAME = os.path.abspath(os.path.join(SHIP, '..', '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/')
CT = json.load(open(os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-SHIP-C03-side-liner-main527.json'), encoding='utf-8'))
SRC = {}
for s in CT['backup']['sources']: assert sha(s['path']) == s['sha256'], s['path']; SRC[os.path.basename(s['path'])] = s['path']
EXTRA = {'WayfarerGameRuntime.cpp': os.path.join(LAB, 'Plugins', 'WayfarerRuntime', 'Source', 'WayfarerRuntime', 'Private', 'WayfarerGameRuntime.cpp'),
         'presentation_checks.py': os.path.join(LAB, 'Content', 'Python', 'presentation_checks.py'),
         'material-reuse.json': os.path.join(SHIP, 'staging-p0', 'data', 'material-reuse.json'), 'SM_C03_Glass.fbx': os.path.join(SHIP, 'staging-p0', 'fbx', 'SM_C03_Glass.fbx')}
ALL = dict(SRC, **EXTRA)
def cite(fn, pat, n=1):
    """file:line of the n-th line containing pat (fails loudly if the text moved)"""
    k = 0
    for i, l in enumerate(open(ALL[fn], encoding='utf-8'), 1):
        if pat in l:
            k += 1
            if k == n: return '%s:%d' % (fn, i)
    raise AssertionError((fn, pat))
B = json.load(open(SRC['bindings.json'], encoding='utf-8')); row = [(i, r) for i, r in enumerate(B['scene']['meshes']) if r['id'] == 'SM_C03_Glass']; assert len(row) == 1
doc = K.read(EXTRA['SM_C03_Glass.fbx']); objs = [n for n in doc['top'] if n.name == 'Objects'][0]; g = objs.one('Geometry')
V = K.value(g.one('Vertices').props[0]).reshape(-1, 3) * [1, -1, 1]; PVI = K.value(g.one('PolygonVertexIndex').props[0]); ends = np.where(PVI < 0)[0]; starts = np.r_[0, ends[:-1] + 1]
tris = int(sum(e - s - 1 for s, e in zip(starts, ends))); mats = [K.value(n.props[1]).split(b'\x00')[0].decode() for n in objs.kids if n.name == 'Material']
MR = json.load(open(EXTRA['material-reuse.json'], encoding='utf-8')); glassMat = [m for m in MR['slots'] if m['slot'] == 'M_Glass_TwoSided'][0] if 'slots' in MR else [m for m in MR[list(MR)[0]] if isinstance(m, dict) and m.get('slot') == 'M_Glass_TwoSided'][0]
F = 'WayfarerFlightVisuals.cpp'; S = 'WayfarerFlightVisualState.cpp'; M = 'FlightVisuals237-materials.py'; W = 'material.py'
out = {
 'schema': 'c03-main527-glass-quantum-map/1', 'task': 'MAIN527 backup: read-only C03 glass / quantum layer occlusion map', 'author': 'Claude',
 'sources': {rel(p): {'sha256': sha(p), 'inContract': k in SRC} for k, p in ALL.items()},
 'glass': {
  'sourceConfirmed': [
   {'fact': 'one mesh row SM_C03_Glass, path %s, keys %s only (no material override, collision or parent field in the row)' % (row[0][1]['path'], sorted(row[0][1])), 'source': 'bindings.json scene.meshes[%d]' % row[0][0]},
   {'fact': 'FBX staging-p0 SM_C03_Glass: %d vertices, %d triangles, material slots %s; bounds X %.1f..%.1f, |Y| <= %.1f, Z %.1f..%.1f (ship cm); X max 984 = the windshield foot' % (len(V), tris, mats, V[:, 0].min(), V[:, 0].max(), np.abs(V[:, 1]).max(), V[:, 2].min(), V[:, 2].max()), 'source': 'staging-p0/fbx/SM_C03_Glass.fbx'},
   {'fact': 'slot M_Glass_TwoSided binds the shared parent %s directly (K-01 glazing parent; colour set by the installed material, CPU views use a stand-in)' % glassMat['nativePath'], 'source': 'staging-p0/data/material-reuse.json'},
   {'fact': 'the engineering presentation check expects a glass parent to be BLEND_TRANSLUCENT, depth test enabled, Tint x _MainTex base colour, opacity from _MainTex, translucency lighting TLM_SURFACE_PER_PIXEL_LIGHTING (a check on the K-01 manifest materials; it reads the same parent)',
    'source': ', '.join([cite('presentation_checks.py', "expected_blend=U.BlendMode.BLEND_TRANSLUCENT"), cite('presentation_checks.py', "if not depth:issue('depth_disabled'"), cite('presentation_checks.py', "TLM_SURFACE_PER_PIXEL_LIGHTING")])}],
  'toInspectNatively': ['M_Glass_TwoSided as loaded for C03: blend mode, two-sided, depth test, whether it writes depth / velocity (translucent default: no depth write), translucency pass (before / after DOF, separate translucency), translucency sort priority',
                        'the C03 glass component: material override (none in bindings), render custom depth, translucency sort priority on the component']},
 'quantum': {
  'sourceConfirmed': [
   {'fact': 'six render-only meshes from /Game/Flight237: SM_FX_ChargeRing, SM_FX_ChargeMotes, SM_FX_QuantumSheath, SM_FX_CruiseStreaks, SM_FX_BurstCard x2 with M_FX_Ring / Motes / Sheath / Streak / Exit / Interrupt as dynamic instances', 'source': cite(F, 'SM_FX_ChargeRing') + ', ' + cite(F, 'M_FX_Ring')},
   {'fact': 'each part: Movable, NoCollision, no overlap, no shadow, no distance-field lighting, attached to the FlightVisualRoot', 'source': cite(F, 'C->SetCastShadow(false)')},
   {'fact': 'the actor is spawned with a default transform by the game runtime; the flight scene is ship-relative (the sun is rotated, not the ship)', 'source': cite('WayfarerGameRuntime.cpp', 'SpawnActor<AWayfarerFlightVisuals>') + ', ' + cite(F, 'The scene is ship-relative')},
   {'fact': 'charge ring: relative scale (1, s, s) and location (0, 0, 220 (1 - s)) cm with s = 1.25 - 0.25 x phase progress', 'source': cite(F, 'const double Scale=1.25')},
   {'fact': 'burst cards (cruise start / exit / interrupt): pivot (2300, 0, 220) cm; cockpit view keeps identity rotation, any other view billboards the card around the pivot toward the eye', 'source': cite(F, 'const FVector Pivot(2300,0,220)')},
   {'fact': 'visibility: a part is visible only while its weight > 0; intensity = gain x weight with gain 0.5 (Quality 2), 0.25 (Quality 1), 0 (Quality 0)', 'source': cite(F, 'Fx[I]->SetVisibility(Weights[I]>0)') + ', ' + cite(F, 'const float Gain=Quality==2')},
   {'fact': 'weights: charge -> Ring P^1.5, Motes smoothstep(0.1, 0.9, P), Sheath 0.35 P; cruise -> Sheath = Streaks = 1; exit -> Sheath (1 - P)^2, Streaks 1 - P; all 0 unless ShowQuantum and a known phase; off when disabled, invalid, save_failed or read_only; frozen / suspended hold',
    'source': cite(S, "if(Phase==TEXT(\"charge\"))") + ', ' + cite(S, "S.BlockReason==TEXT(\"save_failed\")")},
   {'fact': 'one-shot cards: CruiseStarted 0.8 s gain 0.6, ExitCompleted 1 s, Interrupted 0.5 s; admitted by AllowCues', 'source': cite(S, 'ShotDuration=Cue==ECue::CruiseStarted')},
   {'fact': 'view condition: Transit.View == "cockpit" only changes the burst-card orientation; the materials have a Cockpit parameter but Update never sets it', 'source': cite(F, 'const bool Cockpit=S0.Transit.View') + ', ' + cite(M, "Cockpit=param(m,'Cockpit',0)")},
   {'fact': 'FX materials: additive, unlit, two-sided, depth test kept ON (disable_depth_test False; checked after save)', 'source': cite(M, "BLEND_ADDITIVE if add") + ', ' + cite(M, "set_editor_property('disable_depth_test',False)") + ', ' + cite(M, 'retained depth test')},
   {'fact': 'occlusion rule in the shader (ring, motes, sheath, streak, burst): the pixel is kept only where the opaque SceneDepth >= 1e7 cm (100 km) - any opaque cabin / hull pixel nearer than 100 km removes the effect there; plus eight screen-space HUD rectangles Hud0-7 removed',
    'source': cite(M, "code+='f*=step(10000000.,Depth);") + ', ' + cite(M, "f*=1-step(Hud{i}.x") + ', ' + cite(F, 'Masks=H->FlightEffectMasks()')},
   {'fact': 'cruise streaks: world-position offset scroll along local X, tail shortened by StreakLength (min 0.08); additive and depth test asserted', 'source': cite(W, 'new_code = base_code') + ', ' + cite(W, "not mat.get_editor_property('disable_depth_test')") + ', ' + cite(F, 'StreakLength')},
   {'fact': 'lane far sprites (M_MK_FarSprite, mode 5) have neither the depth rule nor the HUD masks', 'source': cite(M, 'if mode<5:', 2)}],
  'withGlassAndLiners': ['glass is translucent (expected by the engineering check), so it is not in the opaque depth buffer: behind the windshield SceneDepth is the far background and the effect stays visible through the glass',
                         'opaque cabin surfaces - including the P24 closure, P26 forward liner and P27 starboard liner (mat_0028, opaque) - are nearer than 100 km, so they remove the effect on their own pixels exactly like the existing liner',
                         'order between the glass and the additive sheath is translucency sorting, not depth - native state'],
  'toInspectNatively': ['M_FX_* translucency pass / separate translucency / sort priority / responsive AA and whether any writes depth or velocity (additive default: no)',
                        'the AWayfarerFlightVisuals world transform in flight relative to the C03 vessel root (spawned at the default transform)',
                        'which screen rectangles FlightEffectMasks returns in the cockpit view (HUD only, or also the instrument screens)',
                        'SceneDepth of the glass pixels in the shipping renderer (a translucent glass that wrote depth would hide the effect behind the windshield)']},
 'relevantToMAIN527Review': {'item': 'V527-01 hard rectangular edge of the quantum layer in the exterior view (Route527 visual review; not re-inspected here)',
   'sourceFactsThatMakeHardEdges': ['every HUD rectangle Hud0-7 removes the effect with a binary step() - no feather - so any HUD rectangle over the effect cuts a hard-edged rectangle out of it (%s, %s)' % (cite(M, "f*=1-step(Hud{i}.x"), cite(F, 'Masks=H->FlightEffectMasks()')),
                                    'the depth rule is also a binary step at 1e7 cm, so the effect ends with a hard edge along every opaque silhouette nearer than 100 km (%s)' % cite(M, "code+='f*=step(10000000.,Depth);")],
   'status': 'source facts only; which one (if either) matches V527-01 needs the native HUD masks and the frame - engineering'},
 'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}}
json.dump(out, open(OUT, 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('P27_GLASS_QUANTUM', len(out['glass']['sourceConfirmed']), len(out['quantum']['sourceConfirmed']), [f['source'] for f in out['quantum']['sourceConfirmed']][:6])
