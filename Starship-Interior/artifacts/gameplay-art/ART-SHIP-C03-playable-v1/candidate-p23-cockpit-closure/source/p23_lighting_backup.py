# ART-SHIP-C03 MAIN517 backup (Claude): build backup/lighting-scope.json from the read-only light map (p23_light_scope.py, installed aim and one
# tilt test), the runtime conversion code, DefaultGame.ini and the P22 game-frame evidence (liner-rays-summary.json, contract source SHA).
# Usage: python p23_lighting_backup.py <installed json> <tilt json> <stair json file> <bindings copy> <out json>
import sys, os, json, hashlib
INST, TILT, STAIR, BIND, OUT = sys.argv[1:6]
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8'))
HERE = os.path.dirname(os.path.abspath(__file__)); SHIP = os.path.dirname(HERE); GAME = os.path.abspath(os.path.join(SHIP, '..', '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
A, T = jl(INST), jl(TILT); ST = json.load(open(STAIR, encoding='utf-8-sig'))                # p23_stair.py output
SUMP = os.path.join(SHIP, 'candidate-p22-cockpit-surfaces', 'backup', 'liner-rays-summary.json'); SUM = jl(SUMP)
src = {'bindingsRead': {'path': 'Starship-Unreal-Lab/Content/Vessels/C03/bindings.json', 'sha256': sha(BIND), 'note': 'the file changed after the contract was written (contract lists 11743797...; MAIN517 installed P22); the two light rows used are quoted below'},
       'conversion': {'path': 'Starship-Unreal-Lab/Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerVesselInterior.cpp', 'sha256': sha(os.path.join(LAB, 'Plugins', 'WayfarerRuntime', 'Source', 'WayfarerRuntime', 'Private', 'WayfarerVesselInterior.cpp')), 'lines': '79-101'},
       'scaleFunction': {'path': 'Starship-Unreal-Lab/Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerLighting.cpp', 'sha256': sha(os.path.join(LAB, 'Plugins', 'WayfarerRuntime', 'Source', 'WayfarerRuntime', 'Private', 'WayfarerLighting.cpp')), 'lines': '38-70 (CabinRole, LampScale)'},
       'profile': {'path': 'Starship-Unreal-Lab/Config/DefaultGame.ini [WayfarerLighting]', 'sha256': sha(os.path.join(LAB, 'Config', 'DefaultGame.ini'))},
       'gameFrameEvidence': {'path': 'candidate-p22-cockpit-surfaces/backup/liner-rays-summary.json', 'sha256': sha(SUMP), 'frames': 'Detail511 720p ordinary approach / seated after (contract SHAs in that file)'}}
B = jl(BIND); rows = {r['id']: r for r in B['scene']['lights'] if r['id'] in ('cockpit_ambient', 'helm_stair')}
conv = {k: {'bindingRow': {kk: rows[k][kk] for kk in ('position', 'direction', 'preset', 'type', 'sourceIntensity', 'rangeCm', 'coneDegrees', 'color')},
            'runtime': {'candela': round(A['lights'][k]['cd'], 3), 'formula': 'sourceIntensity x LampScale = %s x %s (%s)' % (A['lights'][k]['source'], A['lights'][k]['scale'], A['lights'][k]['scaleKey']),
                        'falloff': 'inverse square (Candelas units) with the UE radius window, attenuation radius %s cm' % rows[k]['rangeCm'],
                        'cone': ('spot inner 50 deg, outer max(%s / 2, 78) = 78 deg (WorklightEnabled)' % rows[k]['coneDegrees']) if rows[k]['type'] == 'spot' else 'point light: omnidirectional, the direction row has no effect',
                        'sourceRadiusCm': 12.0, 'indirectScale': 1.3, 'specularScale': 0.5}} for k in rows}
def tab(D):
    o = {}
    for vn, v in D['views'].items():
        o[vn] = {c: {'rays': x['rays'], 'meanNormalZ': x['meanNormalZ'], 'luxAmbient': x['lux']['cockpit_ambient']['mean'], 'luxHelmStair': x['lux']['helm_stair']['mean'], 'luxBoth': x['luxBothMean'],
                     'ambientState': x['state']['cockpit_ambient'], 'helmStairState': x['state']['helm_stair']} for c, x in v.items()}
    return o
inst, tilt = tab(A), tab(T)
cls = SUM['views']; g = lambda vn, c, k: cls[vn]['classes'][c][k]
pieces = 'p22 pieces (seat / console / supports)'
wE = lambda vn: sum(inst[vn][c]['luxBoth'] * inst[vn][c]['rays'] for c in ('console', 'seat', 'supports')) / sum(inst[vn][c]['rays'] for c in ('console', 'seat', 'supports'))
resp = {'approach': {'linerLightingRatioPerLux': round(g('approach', 'liner (cockpit)', 'lightingRatio') / inst['approach']['liner']['luxBoth'], 2), 'consoleSeatSupportsRatioPerLux': round(g('approach', pieces, 'lightingRatio') / wE('approach'), 2)},
        'seated': {'linerLightingRatioPerLux': round(g('seated', 'liner (cockpit)', 'lightingRatio') / inst['seated']['liner']['luxBoth'], 2), 'revealRatioPerLux': round(g('seated', 'windshieldReveal', 'lightingRatio') / inst['seated']['reveal']['luxBoth'], 2)}}
doc = {'schema': 'c03-main517-lighting-scope/1', 'task': 'MAIN517 backup: read-only cockpit light calibration map (cockpit_ambient, helm_stair) vs the dark liner', 'author': 'Claude',
       'sources': src, 'lights': conv,
       'method': 'direct illuminance only (no bounce) at the first hit of 320 x 180 rays per contract camera on the installed geometry; facing = n.L of the side the camera sees; shadow ray to the light against the installed meshes (glass counted as an occluder); UE radius window and squared cone falloff. No render, no asset edit.',
       'directLux': {'installedAim': inst, 'helmStairTilted35DegForward': tilt},
       'stairTreadsLux': {'note': 'tread centres facing up (layout stair x 460-660, 7 steps), helm_stair only, no occlusion', **ST},
       'findings': [
           'cockpit_ambient (point, 4.9 cd at X 770 Z 331, behind the pilot) gives the liner almost all of its direct light: seated %.2f lux, approach %.2f lux; it is a point light, so no direction change applies.' % (inst['seated']['liner']['luxAmbient'], inst['approach']['liner']['luxAmbient']),
           'helm_stair (spot straight down, 6.0 cd at X 600 Z 348.6) lights the stair and the seat (seat %.2f lux); the liner lies 71-78 deg off its axis at >= 3.8 m and gets only %.3f / %.3f lux from it.' % (inst['approach']['seat']['luxHelmStair'], inst['seated']['liner']['luxHelmStair'], inst['approach']['liner']['luxHelmStair']),
           'By direct light the liner gets about 35-70 %% of what the console / screens get (liner %.2f / %.2f lux vs console %.2f, screens %.2f lux), and the liner faces are lit, not back-facing or shadowed.' % (inst['seated']['liner']['luxBoth'], inst['approach']['liner']['luxBoth'], inst['approach']['console']['luxBoth'], inst['seated']['screens']['luxBoth']),
           'But per lux of computed direct light the liner reads %.2f (approach) / %.2f (seated) in the game frames against %.2f for console + seat + supports: about 2-5 x darker than its direct light explains. The dark liner is therefore mostly NOT a fixture-aim issue; candidates for engineering to separate: shadowing that differs in the game (e.g. glass or fixture housings casting), the liner material response, or the albedo estimate (face-mean UV of the P5 strips).' % (resp['approach']['linerLightingRatioPerLux'], resp['seated']['linerLightingRatioPerLux'], resp['approach']['consoleSeatSupportsRatioPerLux'])],
       'responsePerLux': resp,
       'hypothesis': {'one direction adjustment to verify (engineering, not made)': 'tilt helm_stair 35 deg forward (direction (0.574, 0, -0.819) instead of (0, 0, -1)), same position, intensity and cone',
                      'expected': 'liner direct light +%d %% seated (%.2f -> %.2f lux), +%d %% approach (%.2f -> %.2f); screen surfaces also +%d %% (%.2f -> %.2f lux - watch screen readability); stair treads mean %.3f -> %.3f lux, lowest tread %.3f -> %.3f' % (
                          round(100 * (tilt['seated']['liner']['luxBoth'] / inst['seated']['liner']['luxBoth'] - 1)), inst['seated']['liner']['luxBoth'], tilt['seated']['liner']['luxBoth'], round(100 * (tilt['approach']['liner']['luxBoth'] / inst['approach']['liner']['luxBoth'] - 1)), inst['approach']['liner']['luxBoth'], tilt['approach']['liner']['luxBoth'],
                          round(100 * (tilt['seated']['screens']['luxBoth'] / inst['seated']['screens']['luxBoth'] - 1)), inst['seated']['screens']['luxBoth'], tilt['seated']['screens']['luxBoth'], ST['down']['mean'], ST['tilt35fwd']['mean'], ST['down']['treadLux'][0], ST['tilt35fwd']['treadLux'][0]),
                      'judgement': 'a small, bounded gain that cannot by itself make the liner read (see findings: the game shows 2-5 x less than direct light predicts). Verify with a lighting-only capture before any change; if it does not lift the liner visibly at the ordinary cameras, keep the installed aim.'},
       'notChanged': ['lights, fixtures, profile, exposure', 'all assets'], 'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}}
json.dump(doc, open(OUT, 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False); print('LIGHT_BACKUP_OK', json.dumps(resp), doc['hypothesis']['expected'])
