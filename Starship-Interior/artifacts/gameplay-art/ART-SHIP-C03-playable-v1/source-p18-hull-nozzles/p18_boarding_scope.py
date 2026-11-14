# ART-SHIP-C03 candidate-p18-hull-nozzles (Claude, MAIN511 backup): phase-4 boarding / loading structural boundary table - measured, no mesh.
# Installed asset paths + SHA from Content/Vessels/C03/bindings.json, the frozen source FBX of each part (P13 stair, P14 lift parts, P2 supports),
# parents / mechanisms / support motions from the installed bindings, bounds from the source FBX, and the ordinary-client Lift484 review.
# Usage: python p18_boarding_scope.py <work dir>
import sys, os, json
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE)
import k6_fbxio as K, p18_common as C
WORK = sys.argv[1]; SHIP = C.SHIP; sha = C.sha; jl = C.jl
BIND = os.path.join(C.LAB, 'Content', 'Vessels', 'C03', 'bindings.json'); B = jl(BIND); CONTENT = os.path.join(C.LAB, 'Content')
SRCPKG = {'SM_C03_AirlockStair': 'candidate-p13-boarding-material', 'SM_C03_AirlockStair_Lower': 'candidate-p13-boarding-material', 'SM_C03_CargoLift_Carriage': 'candidate-p14-lift-material', 'SM_C03_CargoLift_Platform': 'candidate-p14-lift-material',
          'SM_C03_CargoLift_RampFore': 'candidate-p14-lift-material', 'SM_C03_CargoLift_RampAft': 'candidate-p14-lift-material', 'SM_C03_CargoLift_RampGround': 'candidate-p14-lift-material'}
SRCPKG |= {'SM_C03_CargoLift_Support' + s: 'candidate-p2-lift-support' for s in ('Arm1A', 'Arm1B', 'Arm2A', 'Arm2B', 'Mount', 'Rail', 'SliderBottom', 'SliderTop')}
def fbx_info(path):
    d = K.read(path); g = [n for n in d['top'] if n.name == 'Objects'][0].one('Geometry'); V = C.UE(K.value(g.one('Vertices').props[0]).reshape(-1, 3)); PVI = K.value(g.one('PolygonVertexIndex').props[0])
    ends = np.where(PVI < 0)[0]; st = np.r_[0, ends[:-1] + 1]; tris = int(sum(e - s - 1 for s, e in zip(st, ends)))
    return {'triangles': tris, 'slots': C.slot_names(d), 'boundsUECm': [V.min(0).round(2).tolist(), V.max(0).round(2).tolist()], 'sizeCm': (V.max(0) - V.min(0)).round(2).tolist()}
parts = {}
for m in B['scene']['meshes']:
    if m['id'] not in SRCPKG: continue
    ua = os.path.join(CONTENT, *m['path'].split('.')[0].replace('/Game/', '').split('/')) + '.uasset'; src = os.path.join(SHIP, SRCPKG[m['id']], 'fbx', m['id'] + '.fbx')
    parts[m['id']] = {'installed': {'unrealPath': m['path'], 'uasset': os.path.relpath(ua, C.GAME).replace('\\', '/'), 'sha256': sha(ua) if os.path.exists(ua) else None},
                      'sourceFbx': {'path': os.path.relpath(src, C.GAME).replace('\\', '/'), 'sha256': sha(src), 'package': SRCPKG[m['id']]}, 'parent': B['scene']['parents'].get(m['id'], 'ship')} | fbx_info(src)
assert len(parts) == 15, sorted(parts)
mech = {m['id']: {k: m[k] for k in ('kind', 'pivotUECm', 'axisUE', 'angleDeg', 'slideUECm', 'lowerUECm', 'extendCm', 'rest', 'stages', 'movingParts', 'bounds') if k in m} for m in B['scene']['mechanisms'] if m['id'] in ('airlock_stair', 'cargo_lift')}
REV = jl(os.path.join(C.LAB, 'Automation', 'Evidence', 'Lift484', 'isolated-visual-review.json'))
REP = {'schema': 'c03-p18-boarding-loading-scope/1', 'phase': 4, 'designOnly': True, 'noMesh': True, 'bindings': {'path': os.path.relpath(BIND, C.GAME).replace('\\', '/'), 'sha256': sha(BIND)}, 'parts': parts,
 'movingParentTransforms': {'parents': {k: v['parent'] for k, v in parts.items()}, 'mechanisms': mech, 'liftSupports': B['scene']['liftSupports'],
                            'note': 'explicit partTransforms in the installed bindings are authoritative; supports follow cargo_lift t only (P2 formulas, accepted MAIN456/457)'},
 'normalViewProblems': [
   {'part': 'scissor supports (8 parts)', 'seen': 'Lift484 ordinary ground view: the two X frames read as thin wires against a 220 x 200 cm platform', 'measured': 'arm section 2.0 x 1.8 cm (P2 design), Arm1A box %s cm; the stack folds inside the carriage channel X -884..-870' % parts['SM_C03_CargoLift_SupportArm1A']['sizeCm']},
   {'part': 'SM_C03_CargoLift_RampFore / RampAft', 'seen': 'stand up as plain boards above the carriage, no visible hinge', 'measured': 'flaps 48 x 8 cm at 8.5 deg (P1); hinge line on the carriage edge'},
   {'part': 'SM_C03_CargoLift_Platform / RampGround', 'seen': 'carrying surface and painted edging read (P14 accepted on the ground view); the slab edge is a plain box', 'measured': parts['SM_C03_CargoLift_Platform']['sizeCm']},
   {'part': 'SM_C03_AirlockStair (+ _Lower)', 'seen': 'outer airlock door slab as a 38 deg ramp, flat tread face, lower flight a drawer under it', 'measured': 'P6: upper flight 8 cm slab, drawer overlaps the slab from X 165.5 (0.67 cm skin at X 205) - engineering native check, unchanged'},
   {'part': 'deck-state lift work area', 'seen': REV['deckView'], 'measured': 'engineering gap E484-01 (lighting), not a mesh problem'}],
 'allowedLocalSurfaces': [
   'support arms: thicker channel-section arms only where the full sweep (t 0..1) keeps >= 0.5 cm clearance to the carriage channel, platform and each other (triangle-triangle sweep as P2 r1); pins and sliders keep their pivots',
   'ramp flaps: hinge knuckles on the existing hinge line and a bevelled leading edge, inside the flap envelope; same pose matrices',
   'platform and ground ramp: edge kick plates / chamfers inside the slab envelope; top carrying surface height unchanged',
   'airlock stair: side cheeks and a bevelled nose on the door slab edges, inside the slab; walk face, pitch 38 deg, sill height and the drawer path unchanged'],
 'protected': ['38 deg boarding ramp and its hinge / extend sequence', 'no active treads, no new mechanism or moving part', 'walk surfaces, collision and sill heights', 'lift load capacity, platform top height, slide 260 / lower 230 and transfer timing',
               'continuous sweeps of carriage, supports, platform and ramps against hull, liner, deck and each other (P2 r1 / P14 states)', 'installed slots and P13 / P14 materials'],
 'proposal': {'one coherent refinement': 'lift "reads as a machine": channel-section scissor arms with visible pin bosses, hinge knuckles on both deck ramps and kick-plate edges on the platform, all inside the swept envelopes; the stair gets only edge cheeks and a nose bevel (no tread change)',
              'budget': 'about 2,500 - 3,500 LOD0 triangles', 'checks': 'full-sweep triangle clearance at t samples incl. the support stages, walk face / sill unchanged, collision unchanged, same mechanism transforms'},
 'evidence': [os.path.relpath(os.path.join(C.LAB, 'Automation', 'Evidence', 'Lift484', 'isolated-visual-review.json'), C.GAME).replace('\\', '/'), 'Lift484/visual/shipping/720/lift-ground-after.png']}
json.dump(REP, open(os.path.join(WORK, 'boarding-loading-scope.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('P18_BOARDING_SCOPE', len(parts), 'parts', {k: v['triangles'] for k, v in parts.items()})
