# ART-FLIGHT-01 (Claude): build the three interface files of the kit from fl_params.json and the measured reports.
#   effects.json     quantum charge / cruise / exit / interrupted (+ CruiseStarted / ExitCompleted one-shots): meshes, textures, controls,
#                    state mapping from the MAIN183 snapshot / cursor, levels, budgets, CPU luminance estimate (format follows GP008 where it fits)
#   atmosphere.json  agri_world (青禾) and mining_moon parameter sets in UE SkyAtmosphere units (km, 1/km) + reference views + ramps
#   markers.json     reusable navigation buoy: part meshes, LODs, identification, placement on the MAIN235 route-side candidates
# Usage: python fl_build.py <fl_params.json> <work dir> <out dir>
import sys, os, json, math
P = json.load(open(sys.argv[1], encoding='utf-8')); W, OUT = sys.argv[2], sys.argv[3]; os.makedirs(OUT, exist_ok=True)
GEO = json.load(open(os.path.join(W, 'geometry.json'), encoding='utf-8'))
TEX = json.load(open(os.path.join(W, 'textures', 'textures.json'), encoding='utf-8'))
LUMF = os.path.join(W, 'views', 'luminance.json'); LUM = json.load(open(LUMF, encoding='utf-8')) if os.path.isfile(LUMF) else None
Q = P['quantum']; QG = Q['geometry']; COL = P['colors']; SAF = P['safety']
LV = {k: v for k, v in P['levels'].items() if isinstance(v, dict)}          # off / low / standard (the 'note' entry is text)


def tex(name):
    t = dict(TEX[name]); t['file'] = 'textures/' + t['file']; return t


# --------------------------------------------------------------------------------------------- effects.json
eff = {
    'schema': 'flight01-effects/1',
    'coordinates': 'cm; +X forward, +Y right, +Z up (UE); origin = ship actor origin (meshes are authored around it at the real hull size); scale 1',
    'uvConvention': 'texture UV origin top-left (Unreal); flipbooks row-major from the top-left cell',
    'runtime': {'implementation': 'Codex builds materials / Niagara in Unreal from these meshes and textures; no engine assets here',
                'parameters': ['Enabled', 'Intensity', 'Tint', 'SizeCm', 'PhaseProgress', 'Frozen'], 'defaultEnabled': False,
                'noScreenEffects': True, 'noLights': True, 'noSound': True, 'collision': False, 'depthTest': True, 'depthWrite': False, 'blend': 'additive',
                'gameplay': 'never changes speed, navigation, camera, FOV or exposure; never computes its own timeline (time advances only while Animate)'},
    'stateMapping': {
        'source': 'WFTransitPresentation::FSnapshot (continuous) + own FCursor.Poll (one-shots); MAIN183, MAIN235 adds Valid of the flight space',
        'off': ['Valid == false', 'View == "interior" (walking)', 'HasTransit == false', 'ShowQuantum == false (continuous effects)', 'unknown Phase / unknown Cue',
                'level off', 'flight-space Valid == false (MAIN235)'],
        'frozen': 'Animate == false (Suspended: pause / terminal / report / save failure / read-only): hold the current frame, no time advance, no new one-shot',
        'clear': {'onFailure': 'continuous effects to 0 within %.2f s' % SAF['clear']['failToZeroS'], 'onInterior': 'off immediately',
                  'onBindViewChangeLoadResume': 'one-shots are never replayed: only FCursor.Poll new edges (same Epoch, same View, new Sequence, AllowCues)'},
        'continuous': {k: dict(v, intensityCurves=v['curves']) for k, v in Q['states'].items() if k in ('charge', 'cruise', 'exit')},
        'oneShots': {k: v for k, v in Q['states']['oneShots'].items()},
        'interrupted': 'only the Interrupted cue (user stop / pilot takeover with Animate true); never inferred from Phase == manual'},
    'levels': {k: dict(v, streakCards=(0 if k == 'off' else QG['streakCountLow'] if k == 'low' else QG['streakCount']),
                       moteCards=(0 if k == 'off' else QG['moteCountLow'] if k == 'low' else QG['moteCount'])) for k, v in LV.items()},
    'safety': {'reference': SAF['reference'], 'centreEllipse': SAF['centreEllipse'], 'cockpitMask720p': SAF['cockpitMask720p'], 'targets': SAF['targets'],
               'flashRule': SAF['flashRule'], 'design': 'open tube (no bow cap), ring and burst radii outside the central ellipse, flipbook cells zero inside 0.55'},
    'effects': {
        'sheath': {'kind': 'mesh', 'fbx': 'fbx/SM_FX_QuantumSheath.fbx', 'texture': tex('T_FX_SheathFlow'), 'uvRepeat': [3.0, 2.0],
                   'scroll': {'axis': 'v', 'perS': Q['motion']['sheathScrollPerS'], 'direction': 'toward the tail'}, 'vertexColorB': 'end fade',
                   'fresnelPower': Q['sheathFresnelPower'], 'emissive': Q['emissive']['sheath'], 'tint': 'quantumLinear', 'geometry': GEO['SM_FX_QuantumSheath'],
                   'meaning': 'open field sheath around the hull; the pilot sees its inner wall around the window, never ahead'},
        'streaks': {'kind': 'mesh cards', 'fbx': 'fbx/SM_FX_CruiseStreaks.fbx', 'texture': tex('T_FX_Streak'),
                    'motion': {'worldPositionOffsetCmS': -Q['motion']['streakSpeedCmS'], 'wrapSpanCm': Q['motion']['streakSpanCm'], 'phase': 'vertex colour R',
                               'note': 'art-time constant, not a speed reading; cards slide toward the tail and wrap'},
                    'vertexColorG': '1 = standard-only card (low drops these)', 'emissive': Q['emissive']['streaks'], 'tint': 'quantumLinear', 'geometry': GEO['SM_FX_CruiseStreaks']},
        'chargeRing': {'kind': 'mesh card', 'fbx': 'fbx/SM_FX_ChargeRing.fbx', 'texture': tex('T_FX_Ring'), 'scaleOverProgress': [1.25, 1.0], 'emissive': Q['emissive']['ring'],
                       'tint': 'chargeCoreLinear', 'geometry': GEO['SM_FX_ChargeRing'], 'pivot': 'card centre (%.0f, 0, %.0f) cm' % (QG['ringXCm'], QG['effectCentreZCm'])},
        'chargeMotes': {'kind': 'mesh cards', 'fbx': 'fbx/SM_FX_ChargeMotes.fbx', 'texture': tex('T_FX_Mote'), 'twinkle': '0.6 + 0.4 sin(2 pi (1.5 t + R))',
                        'vertexColorB': 'position along the inflow path (0 beside the hull, 1 at the ring)', 'emissive': Q['emissive']['motes'], 'tint': 'quantumLinear',
                        'geometry': GEO['SM_FX_ChargeMotes']},
        'burst': {'kind': 'mesh card + flipbook', 'fbx': 'fbx/SM_FX_BurstCard.fbx', 'textures': {'exit': tex('T_FX_ExitBurst'), 'interrupted': tex('T_FX_InterruptBurst')},
                  'orientation': 'faces the pilot in the cockpit view; camera-facing about its centre in external views', 'emissive': {'exit': Q['emissive']['burst'],
                  'interrupted': Q['emissive']['interrupt']}, 'geometry': GEO['SM_FX_BurstCard']}},
    'colors': COL,
    'budget': {k: {'drawCalls': (0 if k == 'off' else 5), 'triangles': (0 if k == 'off' else sum(GEO[m]['triangles'] for m in ('SM_FX_QuantumSheath', 'SM_FX_CruiseStreaks', 'SM_FX_ChargeRing',
                                                                                               'SM_FX_ChargeMotes', 'SM_FX_BurstCard'))),
                   'texturesKB': (0 if k == 'off' else round(sum(t['width'] * t['height'] for n, t in TEX.items() if n.startswith('T_FX')) / 1024, 1)),
                   'translucentLayersMax': (0 if k == 'off' else 3)} for k in LV},
    'luminanceEstimate': ({'file': 'reports/luminance.json', 'assumption': LUM['assumption'], 'verdict': LUM['verdict'],
                           'standard': {k: {x: v[x] for x in ('meanMax', 'p95Max', 'ellipseMax', 'rateOfMeanPer0_5s', 'flashAreaFractionMax')} for k, v in LUM['levels']['standard'].items()}}
                          if LUM else None)}
json.dump(eff, open(os.path.join(OUT, 'effects.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
# --------------------------------------------------------------------------------------------- atmosphere.json
AT = P['atmosphere']; bodies = {}
for bid, b in AT['bodies'].items():
    bb = dict(b)
    bb['ueSkyAtmosphere'] = {'BottomRadius_km': b['bottomRadiusKm'], 'AtmosphereHeight_km': b['atmosphereHeightKm'],
                             'RayleighScattering_perKm': b['rayleighScatteringPerKm'], 'RayleighExponentialDistribution_km': b['rayleighScaleHeightKm'],
                             'MieScattering_perKm': b['mieScatteringPerKm'], 'MieAbsorption_perKm': b['mieAbsorptionPerKm'], 'MieAnisotropy': b['mieAnisotropy'],
                             'MieExponentialDistribution_km': b['mieScaleHeightKm'], 'OtherAbsorption_perKm': b['absorptionPerKm'],
                             'OtherTentDistribution': {'TipAltitude_km': b['absorptionTipAltitudeKm'], 'Width_km': 2 * b['absorptionHalfWidthKm']},
                             'GroundAlbedo_linear': b['groundAlbedo'], 'MultiScatteringFactor': b['multiScatteringFactor'],
                             'note': 'UE stores these as colour x scale; split each RGB triple into a normalised colour and its max as the scale'}
    bb['ramps'] = {'skyRampGround': 'textures/T_ATM_%s_skyRampGround.png' % bid, 'limbRamp': 'textures/T_ATM_%s_limbRamp.png' % bid}
    bodies[bid] = bb
atm = {'schema': 'flight01-atmosphere/1', 'units': 'km and 1/km (UE SkyAtmosphere component units); body radius = real WFStellar radius (MAIN235 RadiusCm / 1e5)',
       'spaceBackgroundSRGB': AT['spaceBackgroundSRGB'], 'referenceSun': AT['referenceSun'], 'bodies': bodies, 'limits': AT['limits'],
       'engineBoundary': 'UE SkyAtmosphere / material adaptation, camera-relative placement, depth scale and the choice of an existing light as the atmosphere sun '
                         'are Codex; the CPU references in previews/ evaluate the same numbers with fl_atmo.py and are not UE renders',
       'equation': 'single scattering + multi-scattering factor; Rayleigh 3/(16pi)(1+mu^2); Mie Cornette-Shanks; densities exp(-h/H) and a tent absorption layer'}
json.dump(atm, open(os.path.join(OUT, 'atmosphere.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
# --------------------------------------------------------------------------------------------- markers.json
MK = P['markers']; B = MK['buoy']
vs = lambda L: math.degrees(2 * math.atan(B['heightCm'] / 100.0 / 2 / L)) / P['ship']['cockpitFovDeg'] * 1280
mk = {'schema': 'flight01-markers/1', 'units': 'mesh cm (+X forward, +Y right, +Z up; origin = buoy centre, +Z = buoy axis); placement metres in the port frame',
      'collision': 'NoCollision on every part; no physics, no navigation obstacle',
      'buoy': {'meshes': {'LOD0': {'fbx': 'fbx/SM_MK_NavBuoy_LOD0.fbx', 'triangles': GEO['SM_MK_NavBuoy_LOD0']['triangles'], 'parts': GEO['SM_MK_NavBuoy_LOD0']['parts']},
                          'LOD1': {'fbx': 'fbx/SM_MK_NavBuoy_LOD1.fbx', 'triangles': GEO['SM_MK_NavBuoy_LOD1']['triangles'], 'parts': GEO['SM_MK_NavBuoy_LOD1']['parts']},
                          'far': {'fbx': 'fbx/SM_MK_BuoyFarCard.fbx', 'texture': tex('T_MK_BeaconHalo'), 'cardCm': B['farCardCm'], 'faces': 'camera'}},
               'dimensionsCm': {'height': B['heightCm'], 'coreRadius': B['coreRadiusCm'], 'reflectorRingRadius': B['reflectorRingRadiusCm'], 'reflectorPanels': B['reflectorPanels']},
               'materials': {'M_MK_Body': 'coated metal, dark grey', 'M_MK_Band': 'ID colour band (side colour below)', 'M_MK_Reflector': 'retroreflective panels (catch ship lights)',
                             'M_MK_Emissive': 'beacon lamp, side colour, flashing', 'M_MK_FarSprite': 'additive halo, side colour, flashing in phase with the beacon'},
               'screenHeightPxAt1280': {'%dm' % L: round(vs(L), 1) for L in (100, 300, 1000, 2000)}},
      'lod': MK['lod'], 'identification': MK['identification'],
      'placement': {'source': 'MAIN235 ART-FLIGHT-01-runtime-space: References <port>/approach/<1..3>/<left|right>, fixed in the port frame, never camera attached',
                    'mapping': {'side': 'left / right as seen by a ship flying the approach toward the dock (MAIN235 <left|right>)',
                                'left': 'portSideLinear (amber) beacon and band', 'right': 'starboardSideLinear (teal) beacon and band',
                                'gateIndex': '1 = nearest the dock: double flash; 2 / 3 single flash; chase offset %.2f s per gate toward the dock' % MK['identification']['chaseOffsetS']},
                    'candidateGeometry': '+/-40 m lateral pairs at -100 / -200 / -300 m (orbital) or along the surface gate; Codex checks bounds, occlusion and route clearance',
                    'note': MK['placement']['lateralNote'], 'approachSpeed': MK['placement']['approachSpeed']},
      'avoid': 'no persistent speed lines in ordinary flight; no collidable asteroids; no route or safety-line change'}
json.dump(mk, open(os.path.join(OUT, 'markers.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('FL_BUILD_OK', sorted(os.listdir(OUT)), flush=True)
