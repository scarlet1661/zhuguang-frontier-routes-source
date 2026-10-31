# ART-WORLD-01-P1 (Claude, MAIN257 + MAIN258): the P1 binding data, written from frozen inputs and this round's work outputs:
#   data/layers-p1.json      near / mid / far / quantum / experimental layer IDs, per-asset path + SHA (frozen files referenced, never
#                            re-exported; SHA re-hashed and compared with the frozen prep-p1 index), representation (MAIN258 World258Policy
#                            weights, imported by path with a pinned SHA), anchor, units, LOD intent, transition bounds, default switches.
#   data/materials-p1.json   per map: colour space, channels, address mode, role; body-frame projection with labelled test vectors and a
#                            round trip; seam / pole measurements of the six reused P0 maps; shading parameters and reference formulas.
#   data/transition-p1.json  heights, angular sizes, visibility ownership, near / far clipping assumptions, metre scale, the Qinghe handoff
#                            rule and its measured seam / depth / horizon / pop numbers, fixed sample poses (not a flight controller).
# Usage: python w01s_layers.py <source dir> <游戏 root> <work dir>
import sys, os, json, math, csv, importlib.util
import numpy as np
from PIL import Image
SRC, ROOT, WORK = sys.argv[1:4]
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import w01_common as C, w01_far as F, w01_scene as SCN
KITR = C.KIT + '/'; P0R = KITR + 'staging-p0'; PREPR = KITR + 'prep-p1'; P0 = os.path.join(ROOT, P0R); PREP = os.path.join(ROOT, PREPR)
K257R = C.AC + 'ART-WORLD-01-system-layers-main257.json'; D258R = C.AC + 'ART-WORLD-01-prep-decisions-main258.json'
POLR, POL_SHA = 'Starship-Unreal-Lab/Tools/World258Policy.py', '0c0eb37a2da3c77bf770466d60ad00afcf5b6a3fa44ee885202c4ca120ba27d1'
TERRAIN_B = ('Starship-Unreal-Lab/Automation/Evidence/QingheR5-20261026/review.json', '56cc778c6bbec22e986b4e8478c86ae89a903894e094d14e16fdf532020c25a4')
if C.sha(os.path.join(ROOT, POLR)) != POL_SHA:
    raise SystemExit('World258Policy.py SHA changed')
_s = importlib.util.spec_from_file_location('World258Policy', os.path.join(ROOT, POLR)); POL = importlib.util.module_from_spec(_s); _s.loader.exec_module(POL)
K = C.load_json(ROOT, K257R); D = C.load_json(ROOT, D258R)
LAY = C.load_json(P0, 'data', 'system-layout.json'); LOC = {l['id']: l for l in LAY['baseline']['snapshot']['locations']}
BOD = {b['id']: b for b in LAY['proposed']['bodies']}
W = lambda *p: os.path.join(WORK, *p); J = lambda *p: json.load(open(W(*p), encoding='utf-8'))
SH, QH, QR = J('data', 'slice-shots.json'), J('data', 'qinghe-handoff.json'), J('data', 'qinghe-region.json')
COMP = {m: J('data', 'slice-composites-%s.json' % m)['frames'] for m in ('shots', 'seq', 'probes', 'layers')}
NEAR = J('reports', 'near-shots.json'); TFC = J('reports', 'terrain-frame-check.json'); MARK = C.load_json(ROOT, C.FLIGHT01, 'markers.json')
rel = lambda p: os.path.relpath(p, ROOT).replace('\\', '/')
ref = lambda r: {'path': r, 'sha256': C.sha(os.path.join(ROOT, r))}
CONTRACTS = {'main257': ref(K257R), 'main258': ref(D258R), 'acceptedP0': {'path': P0R, 'sha256SumsSha256': C.sha(os.path.join(P0, 'SHA256SUMS.txt'))},
             'prepP1': {'path': PREPR, 'sha256SumsSha256': C.sha(os.path.join(PREP, 'SHA256SUMS.txt'))}, 'policy': ref(POLR)}
assert CONTRACTS['acceptedP0']['sha256SumsSha256'] == K['acceptedP0']['sha256'] and CONTRACTS['prepP1']['sha256SumsSha256'] == D['prep']['sha256']
# ---------------------------------------------------------------- frozen FBX index (prep-p1), re-hashed now
rows = list(csv.DictReader(open(os.path.join(PREP, 'data', 'p1-file-index.csv'), encoding='utf-8-sig')))
GROUP = [('N-haven-near', ('ART-GP-006A-haven-r4', 'main175-marker-slot')), ('N-haven-ring', ('ART-GP-006B-haven-ring-r3',)),
         ('N-agri-pad', ('ART-GP-005/staging', 'ART-GP-005-fix-main159')), ('N-mine-pad', ('ART-GP-005B',)),
         ('N-agri-qinghe-near', ('006C-qinghe/staging-near/', '006C-qinghe/staging-near-r2/')), ('N-agri-qinghe-far', ('006C-qinghe/staging-far/',)),
         ('N-buoys', ('SM_MK_',)), ('Q-quantum-fx', ('SM_FX_',))]
assets, changed = {g: [] for g, _ in GROUP}, []
for r in rows:
    g = next(g for g, keys in GROUP if any(k in r['file'] for k in keys)); now = C.sha(os.path.join(ROOT, r['file']))
    if now != r['sha256']:
        changed.append(r['file'])
    e = {'path': r['file'], 'sha256': now, 'lod': r['lod'], 'triangles': int(r['triangles'] or 0), 'materials': [m for m in r['materials'].split(';') if m]}
    if g == 'N-agri-pad' and any(n in r['file'] for n in ('SM_AGP005_VistaGround', 'SM_AGP005_VistaHills')):
        e['slice'] = 'replaced by the Qinghe terrain (006C near manifest); not loaded with Qinghe'
    assets[g].append(e)
if changed:
    raise SystemExit('frozen FBX changed since prep-p1: %s' % changed)
P0TEX = lambda n: ref(P0R + '/textures/' + n)
NEWTEX = lambda n: {'path': 'textures/' + n, 'sha256': C.sha(W('textures', n)), 'new': True}
# ---------------------------------------------------------------- representation (MAIN258 policy) at the ports and the slice poses
scene = SCN.build(ROOT, P0); STAR = np.array(K['fixedEpoch']['primaryStar']['centerMetres'])
BODIES = {'agri_world': (np.array(BOD['agri_world']['centerMetres']), BOD['agri_world']['radiusMetres']),
          'mining_moon': (np.array(BOD['mining_moon']['centerMetres']), BOD['mining_moon']['radiusMetres']),
          'warm_giant': (np.array(BOD['warm_giant']['centerMetres']), BOD['warm_giant']['radiusMetres']),
          'primary_star': (STAR, K['fixedEpoch']['primaryStar']['radiusMetres'])}


def rep_at(p, fov):
    out = {}
    for bid, (c, r) in BODIES.items():
        dist = float(np.linalg.norm(c - p)); v = {w: POL.body_view(r, dist, fov, w) for w in (1920, 1280)}
        if not v[1920]['valid']:
            out[bid] = {'distance_m': dist, 'valid': False, 'reason': v[1920]['reason']}; continue
        out[bid] = {'distance_m': round(dist, 3), 'angularDiameterDeg': round(v[1920]['angularDiameterDegrees'], 6),
                    'weights': {k: round(x, 6) for k, x in v[1920]['weights'].items()},
                    'diameterPx': {'1080p': round(v[1920]['unclippedOnAxisDiameterPixels'], 3), '720p': round(v[1280]['unclippedOnAxisDiameterPixels'], 3)},
                    'tier': max(v[1920]['weights'], key=v[1920]['weights'].get)}
    return out


port_rep = {lid: {'cockpitFOV76': rep_at(np.array(LOC[lid]['frame']['origin']), 76.0), 'externalFOV52': rep_at(np.array(LOC[lid]['frame']['origin']), 52.0)} for lid in LOC}
pose_rep = {s['id']: rep_at(np.array(s['camera']['position']), s['camera']['fovHDeg']) for s in SH['shots']}
sun_pol = {}
for row in K['sun']['ports']:
    fr = LOC[row['locationId']]['frame']; sd = POL.solar_direction(STAR.tolist(), fr['origin'], fr)
    sun_pol[row['locationId']] = round(math.degrees(math.acos(np.clip(np.dot(sd['toSunLocalUE'], row['toSunLocalUE']), -1, 1))), 9)
# ---------------------------------------------------------------- layers-p1.json
ATMR = C.FLIGHT01 + '/atmosphere.json'
L = {'schema': 'world01-layers-p1/1', 'contracts': CONTRACTS, 'unrealVerified': False, 'gpuVerified': False, 'installed': False,
     'units': {'system': 'float64 metres, +Y up (MAIN253 snapshot, unchanged)', 'location': 'location frames right / up / back; UE cm = 100 * (-back, right, up) after the float64 subtraction',
               'site': 'agri_surface site metres (Blender: x right, y forward = -back, z up; origin = port origin at R + 1000 m); UE local cm = 100 * (x, -y, z)',
               'rawTerrainFbx': QH['rawToSite']},
     'defaults': {'enabled': ['N-*', 'M-agri_world', 'M-mining_moon', 'M-warm_giant', 'M-distant-stations', 'F-starfield', 'F-star-disc'],
                  'disabled': ['Q-quantum-fx (runtime-driven, only during quantum travel)', 'X-warm_giant-rings (experimental)'],
                  'selectable': 'every layer below is an independent switch; previews/W01S-layers.png shows them one by one'},
     'unchanged': {'flight01BuoyRanges_m': {'lod0': 400, 'lod1': 1500, 'farCard': 6000, 'source': ref(C.FLIGHT01 + '/markers.json')},
                   'note': 'MAIN258: station 600 m / 3 km and beacons 3-200 km are future intent only; collision, saves, flight timing, routes, HUD, ship / port models unchanged'},
     'layers': []}
add = lambda **kw: L['layers'].append(kw)
for lid, title, frame in (('N-haven-near', 'haven berths / crane deck / tanks / repair cradle (006A r4 + main175 marker slot)', 'haven station165'),
                          ('N-haven-ring', 'haven spine and ring (006B r3)', 'haven station165')):
    add(id=lid, layer='near', title=title, defaultEnabled=True, anchor=frame + ' (location frame; never camera attached)', units='metres in the location frame',
        representation='frozen meshes, true scale', lodIntent='LOD0 / LOD1 as exported; switch distances Codex-owned', transition='local scene only (departure end of the slice)',
        assets=assets[lid], status='frozen, referenced by path + SHA, not re-exported; MAIN258: validate status, do not assume installed')
add(id='N-agri-pad', layer='near', title='Qinghe surface pad 005 + main159 fix', defaultEnabled=True, anchor='agri_surface surface005 site', units='site metres',
    representation='frozen meshes, true scale (pad top -1.655 m)', lodIntent='single LOD per piece', transition='surface port scene',
    assets=assets['N-agri-pad'], status='frozen; VistaGround / VistaHills replaced by Qinghe (006C manifest)')
add(id='N-agri-qinghe-near', layer='near', title='Qinghe near terrain +-650 m + facilities (006C near, near-r2 normals fix)', defaultEnabled=True,
    anchor='agri_surface site', units='site metres', representation='frozen meshes; terrain material 006D B (MAIN258 B_selected_isolated_candidate)',
    terrainMaterial={'decision': D['decisions']['D-agri-terrain-material']['decision'], 'evidence': {'path': TERRAIN_B[0], 'sha256': TERRAIN_B[1], 'shaNow': C.sha(os.path.join(ROOT, TERRAIN_B[0]))},
                     'gpuVerified': False, 'installed': False},
    lodIntent='terrain one LOD per chunk; facilities LOD0 / LOD1', transition='owns visible depth inside its footprint whenever loaded', assets=assets['N-agri-qinghe-near'], status='frozen')
add(id='N-agri-qinghe-far', layer='near', title='Qinghe far terrain to +-18 km (006C far: 32 chunks, viaducts, river, turbines)', defaultEnabled=True,
    anchor='agri_surface site', units='site metres', representation='frozen meshes', lodIntent='far chunks are the coarse level',
    transition='loaded: planet shell masked inside the square (T_W01_qinghe_ownership 255) and tucked >= 15 m under the terrain in the band; '
               'not loaded: the shell uses T_W01_qinghe_plateau_height_far without a mask (transition-p1 qinghe.loadPolicy)',
    assets=assets['N-agri-qinghe-far'], status='frozen')
add(id='N-mine-pad', layer='near', title='mine_surface pad 005B + fix (reference; not in this slice)', defaultEnabled=True, anchor='mine_surface surface005 site', units='site metres',
    representation='frozen meshes', lodIntent='single LOD per piece', transition='mine_surface scene', assets=assets['N-mine-pad'], status='frozen; outside the first slice')
add(id='N-buoys', layer='near', title='approach buoys (FLIGHT-01)', defaultEnabled=True, anchor='each port frame, MAIN235 <port>/approach/<1..3>/<left|right>',
    units='location metres', representation='frozen meshes + far card', lodIntent='LOD0 <= 400 m, LOD1 <= 1500 m, far card <= 6000 m (FLIGHT-01, unchanged)',
    transition='unchanged', assets=assets['N-buoys'], status='frozen')
add(id='N-ship-K01', layer='near', title='K-01 hull (installed)', defaultEnabled=True, anchor='ship', units='ship metres', representation='installed',
    lodIntent='-', transition='always', assets=[], status='installed by Codex; the CPU preview uses the GP010 current-import reference (read only)')
add(id='M-agri_world', layer='mid', title='agri_world planet: shell + clouds + night lights + atmosphere + Qinghe handoff', defaultEnabled=True,
    anchor='system float64, camera-relative analytic sphere (MAIN258 D-body-render-path, Codex)', units='system metres; radius %g m' % BOD['agri_world']['radiusMetres'],
    representation='one physical sphere for all tiers: World258Policy weights (subpixel / phaseDisc / resolvedBody) from the TRUE angular diameter; '
                   'no camera-sized globe; near the port the frozen terrain owns depth (no fade to a hole)',
    lodIntent='resolvedBody at haven / meadow / agri_surface, subpixel at relay / mine_surface (representation table)',
    transition='cloud shell at R + 6 km; atmosphere = FLIGHT-01 SkyAtmosphere parameters (one component, agri_world only)',
    assets=[P0TEX('T_W01_agri_world_albedo.png'), P0TEX('T_W01_agri_world_clouds.png'), P0TEX('T_W01_agri_world_night.png'), ref(ATMR),
            NEWTEX('T_W01_qinghe_plateau_height.png'), NEWTEX('T_W01_qinghe_plateau_height_far.png'), NEWTEX('T_W01_qinghe_ownership.png'),
            NEWTEX('T_W01_qinghe_region_albedo.png')],
    status='P0 maps reused unchanged (no seam / pole / projection defect found: materials-p1 mapChecks); 4 new scalar / regional maps <= 2K for the Qinghe handoff')
add(id='M-mining_moon', layer='mid', title='mining_moon (airless)', defaultEnabled=True, anchor='system float64, camera-relative analytic sphere', units='system metres; radius %g m' % BOD['mining_moon']['radiusMetres'],
    representation='World258Policy weights; parent = MAIN165 warm_giant (MAIN258 D-moon-parent, visual parent only)', lodIntent='subpixel from every port except mine_surface',
    transition='no atmosphere invented (FLIGHT-01 airless ramp only)', assets=[P0TEX('T_W01_mining_moon_albedo.png')], status='P0 map reused unchanged')
add(id='M-warm_giant', layer='mid', title='warm_giant (MAIN165 candidate, body only)', defaultEnabled=True, anchor='system float64, camera-relative analytic sphere',
    units='system metres; radius %g m' % BOD['warm_giant']['radiusMetres'], representation='World258Policy weights; body bands from P0', lodIntent='phaseDisc / subpixel at the ports',
    transition='rings are a separate experimental layer', assets=[P0TEX('T_W01_warm_giant_albedo.png')], status='MAIN258 M-warm_giant: reuse P0 body candidate')
add(id='X-warm_giant-rings', layer='experimental', title='warm_giant rings (experimental)', defaultEnabled=False, anchor='giant equator plane (pole from P0 body)',
    units='system metres; radii %s' % BOD['warm_giant']['rings'], representation='analytic annulus, separable', lodIntent='-',
    transition='OFF by default (MAIN258 D-ring-shadow deferred_optional_off); ring shadow / daylight not part of P1', assets=[], status='experimental, off')
add(id='M-distant-stations', layer='mid', title='distant station beacons (FLIGHT-01 far card)', defaultEnabled=True, anchor='each location frame', units='location metres',
    representation='far card / glow', lodIntent='FLIGHT-01 ranges unchanged', transition='-', assets=[a for a in assets['N-buoys'] if 'FarCard' in a['path']], status='frozen')
add(id='F-starfield', layer='far', title='star field (P0 catalogue + 4096 x 2048 equirect)', defaultEnabled=True, anchor='infinity; system axes; attitude only',
    units='directions', representation='unlit sky texture / catalogue sprites; never translated, no speed streaks', lodIntent='-', transition='quantum effects never move it',
    assets=[P0TEX('T_W01_StarField_equirect.png'), ref(P0R + '/data/starfield-catalog.json')], status='P0 reused unchanged (MAIN258: no 6 x 4K cubemap expansion)')
add(id='F-star-disc', layer='far', title='primary star disc + glare', defaultEnabled=True, anchor='direction normalize(starCentre - observer), float64', units='-',
    representation='analytic disc (limb darkening 0.6) + glare; light = the ONE existing DirectionalLight (MAIN257 sun contract, Codex)', lodIntent='-', transition='-',
    assets=[], status='parameters in materials-p1; no new light')
add(id='Q-quantum-fx', layer='quantum', title='quantum travel effects (FLIGHT-01)', defaultEnabled=False, anchor='ship-attached', units='ship metres',
    representation='separate effect layer; never moves stars or destinations', lodIntent='-', transition='enabled by the runtime only during quantum travel', assets=assets['Q-quantum-fx'], status='frozen')
L['representation'] = {'policy': CONTRACTS['policy'], 'weights': D['decisions']['D-body-render-path']['representationWeights'],
                       'ports': port_rep, 'slicePoses': pose_rep, 'solarDirectionPolicyDeviationDeg': sun_pol}
json.dump(L, open(W('data', 'layers-p1.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
# ---------------------------------------------------------------- materials-p1.json
def lonlat(bn):
    return np.arctan2(-bn[..., 2], bn[..., 0]), np.arcsin(np.clip(bn[..., 1], -1, 1))


def uv(lon, lat):
    return (lon + np.pi) / (2 * np.pi), (np.pi / 2 - lat) / np.pi


def inv_uv(u, v):
    lon = u * 2 * np.pi - np.pi; lat = np.pi / 2 - v * np.pi
    return np.stack([np.cos(lat) * np.cos(lon), np.sin(lat), -np.cos(lat) * np.sin(lon)], -1)


rng = np.random.default_rng(258); dv = rng.normal(size=(20000, 3)); dv /= np.linalg.norm(dv, axis=1, keepdims=True)
rt = inv_uv(*uv(*lonlat(dv))); roundtrip = float(np.degrees(np.arccos(np.clip((rt * dv).sum(1), -1, 1))).max())
TV = [('prime meridian, equator', [1, 0, 0]), ('90 E (toward -z), equator', [0, 0, -1]), ('90 W (toward +z), equator', [0, 0, 1]),
      ('antimeridian (seam), equator', [-1, 0, 0]), ('north pole', [0, 1, 0]), ('south pole', [0, -1, 0]), ('45 N, 45 E', [0.5, 0.70710678, -0.5])]
tvec = [{'label': l, 'bodyNormal': v, 'lonDeg': round(math.degrees(lonlat(np.array(v, float))[0]), 9), 'latDeg': round(math.degrees(lonlat(np.array(v, float))[1]), 9),
         'u': round(float(uv(*lonlat(np.array(v, float)))[0]), 9), 'v': round(float(uv(*lonlat(np.array(v, float)))[1]), 9)} for l, v in TV]


def map_checks(path, lin):
    a = np.asarray(Image.open(path)).astype(float); a = a if a.ndim == 3 else a[..., None]; a = a[..., :3]
    adj = np.abs(np.diff(a, axis=1)).mean(); seam = np.abs(a[:, 0] - a[:, -1]).mean()
    top, bot = a[0].std(0).mean(), a[-1].std(0).mean(); glob = a.reshape(-1, a.shape[-1]).std(0).mean()
    return {'size': [a.shape[1], a.shape[0]], 'seamMeanAbs': round(float(seam), 4), 'adjacentColumnMeanAbs': round(float(adj), 4), 'seamRatio': round(float(seam / max(adj, 1e-9)), 4),
            'poleRowStd': [round(float(top), 4), round(float(bot), 4)], 'globalStd': round(float(glob), 4), 'poleStdRatio': round(float(max(top, bot) / max(glob, 1e-9)), 4),
            'pass': bool(seam <= 1.5 * adj + 0.5 and max(top, bot) <= 0.25 * glob + 0.5)}


samples = []
for bid in ('agri_world', 'mining_moon', 'warm_giant'):
    b = BOD[bid]; fr = np.asarray(b['bodyFrame']); c = np.array(b['centerMetres'])
    for lab, n in (('sub-solar point', C.unit(STAR - c)), ('toward agri_surface port' if bid == 'agri_world' else 'toward agri_world', C.unit((np.array(LOC['agri_surface']['frame']['origin']) if bid == 'agri_world' else np.array(BOD['agri_world']['centerMetres'])) - c))):
        bn = fr @ n; lo, la = lonlat(bn); u_, v_ = uv(lo, la)
        mp = F.load_map(os.path.join(P0, 'textures', 'T_W01_%s_albedo.png' % bid))
        samples.append({'body': bid, 'label': lab, 'systemNormal': n.round(9).tolist(), 'bodyNormal': bn.round(9).tolist(), 'u': round(float(u_), 9), 'v': round(float(v_), 9),
                        'albedoLinearBilinear': np.round(F.sample_equirect(mp, np.array([lo]), np.array([la]))[0], 5).tolist()})
MAPS = [('T_W01_agri_world_albedo.png', 'agri_world', 'surface albedo', 'sRGB', 'RGB'), ('T_W01_agri_world_clouds.png', 'agri_world', 'cloud coverage (alpha)', 'linear', 'L'),
        ('T_W01_agri_world_night.png', 'agri_world', 'night-light emissive mask', 'linear', 'L'), ('T_W01_mining_moon_albedo.png', 'mining_moon', 'surface albedo', 'sRGB', 'RGB'),
        ('T_W01_warm_giant_albedo.png', 'warm_giant', 'band albedo', 'sRGB', 'RGB'), ('T_W01_StarField_equirect.png', 'sky (system axes)', 'unlit star field', 'sRGB', 'RGB')]
LK = SCN.LOOK
M = {'schema': 'world01-materials-p1/1', 'contracts': CONTRACTS, 'unrealVerified': False, 'gpuVerified': False, 'installed': False,
     'projection': {'bodies': 'bn = bodyFrame @ systemSurfaceNormal (bodyFrame rows: x = prime meridian, y = north / spin axis, z = x cross y); lon = atan2(-bn.z, bn.x); lat = asin(bn.y)',
                    'starField': 'same formula with the identity frame (system axes, +Y up); stars are directions only',
                    'uv': 'u = (lon + pi) / (2 pi), v = (pi / 2 - lat) / pi; uv origin top-left = (lon -180, lat +90); texel centre i at u = (i + 0.5) / width (w01_far.sample_equirect)',
                    'address': {'u': 'wrap (seam at lon +-180 deg)', 'v': 'clamp (poles)'}, 'filter': 'bilinear + mips; seam-aware derivatives (Codex) - a naive frac() seam shows one bad mip row',
                    'testVectors': tvec, 'roundTripMaxErrorDeg': roundtrip, 'roundTripSamples': len(dv), 'surfaceSamples': samples},
     'maps': [], 'shading': {}, 'qingheShell': {}}
for n, body, role, cs, chn in MAPS:
    p = os.path.join(P0, 'textures', n); M['maps'].append(dict(P0TEX(n), body=body, role=role, colourSpace=cs, channels=chn, reused='P0 unchanged', addressU='wrap', addressV='clamp',
                                                          mapChecks=map_checks(p, cs == 'linear')))
for n, role, cs, chn, note in (('T_W01_qinghe_plateau_height.png', 'Qinghe shell height above sea level, terrain LOADED (tucked)', 'linear', 'L16', 'metres = v / 65535 * 4000'),
                               ('T_W01_qinghe_plateau_height_far.png', 'Qinghe shell height, terrain NOT loaded (far-fill stand-in)', 'linear', 'L16', 'metres = v / 65535 * 4000'),
                               ('T_W01_qinghe_ownership.png', 'visibility ownership mask (255 terrain / 128 band / 0 shell)', 'linear', 'L8', 'nearest or bilinear + threshold 192'),
                               ('T_W01_qinghe_region_albedo.png', 'regional albedo (RGB) + blend weight (A)', 'sRGB RGB, linear A', 'RGBA8', 'albedo = lerp(planet * detail, rgb, a)')):
    M['maps'].append(dict(NEWTEX(n), body='agri_world (site tangent plane)', role=role, colourSpace=cs, channels=chn, encoding=note, addressU='clamp', addressV='clamp',
                          grid='2048 x 2048 over +-160 km of the agri_surface tangent plane, row 0 = +y (forward), column 0 = -x; texel 156.25 m', reused='new P1 (<= 2K scalar / regional mask)'))
M['shading'] = {'convention': 'linear radiance; sun illuminance pi so a lit Lambert surface reads albedo * cos (w01_far); NO lighting, exposure or white balance baked in any map',
                'surface': 'L = albedo * (max(n.s, 0) * starColorLinear * T_sun + E_sky / pi); T_sun / E_sky from the FLIGHT-01 atmosphere (CPU reference w01s_atmo.py)',
                'agriDetail': 'render-time detail in body coordinates (w01_scene.agri_detail): albedo multiplier and cloud multiplier from 3D value noise of bn',
                'clouds': {'shellAltitude_m': 6000.0, 'opacity': LK['agriCloudOpacity'], 'colour': '0.85 * ((0.45 + 0.55 max(n.s,0)) * starColor * T_sun + E_sky / pi)', 'castShadows': False},
                'nightLights': {'gain': LK['agriNightGain'], 'weight': 'clamp(-(n.s) * 6, 0, 1)', 'tint': [1.0, 0.72, 0.38]},
                'limb': {'source': ref(C.FLIGHT01 + '/textures/T_ATM_agri_world_limbRamp.png'), 'look': {k: v for k, v in LK['agriAtmo'].items()}},
                'atmosphere': {'source': ref(ATMR), 'model': 'FLIGHT-01: exponential Rayleigh / Mie, absorption tent, single scattering x (1 + multiScatteringFactor); one SkyAtmosphere (agri_world only)'},
                'starDisc': {'limbDarkening': LK['starLimbDarkening'], 'discRadiance': LK['starDiscRadiance'], 'glare': LK['starGlare'], 'glareDeg': LK['starGlareDeg'],
                             'colorLinear': K['fixedEpoch']['primaryStar']['colorLinear']},
                'starField': {'gain': LK['starGain'], 'bandGain': LK['bandGain']},
                'rings (experimental, off)': {'rgb': LK.get('ringRgb'), 'opacity': LK.get('ringOpacity'), 'radii_m': [BOD['warm_giant']['rings']['innerMetres'], BOD['warm_giant']['rings']['outerMetres']]},
                'previewOnly': {'exposure': SCN.EXPOSURE, 'whiteBalance': '60 % toward the 4000 K star (display choice, w01_scene)', 'note': 'CPU preview display; Codex owns engine exposure'}}
M['qingheShell'] = {'height': 'shell radius = R + height(site x, y) (bilinear); site x, y = tangent-plane coordinates of the agri_surface frame (x right, y forward)',
                    'normal': 'sphere normal tilted by the height gradient: n = normalize(n_sphere - dh/dx * right - dh/dy * forward), central differences over one texel',
                    'albedo': 'lerp(planetAlbedo(body uv) * detail, region.rgb, region.a)', 'ownership': 'terrain loaded: discard texels with ownership 255; 128 = band (shell tucked >= 15 m under the terrain); 0 = shell',
                    'regionBake': QR['bake'], 'regionStats': {k: QR[k] for k in ('insideMeanLinear', 'edgeMeanLinear', 'p0PlanetAlbedoAtPortLinear')}}
json.dump(M, open(W('data', 'materials-p1.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
# ---------------------------------------------------------------- transition-p1.json
R_ = BOD['agri_world']['radiusMetres']; cs = COMP['shots']; cq = COMP['seq']; cp = COMP['probes']
poses = []
for s in SH['shots']:
    m = cs[s['id']]
    poses.append({'id': s['id'], 'pose': s['pose'], 'view': s['camera']['label'], 'fovHDeg': s['camera']['fovHDeg'], 'note': s['note'], 'camera': m['camera'],
                  'shipSitePosition_m': s['ship']['sitePosition'], 'pitchDeg': s['ship']['pitchDeg'], 'pixels': m['pixels'], 'holes': m['holes'], 'shellOverNear': m['shellOverNear'],
                  'horizonGapPixels': m['horizonGapPixels'], 'representation': pose_rep[s['id']]})
seqm = {k: max(v[k] for v in cq.values()) for k in ('holes', 'shellOverNear', 'horizonGapPixels')}
T = {'schema': 'world01-transition-p1/1', 'contracts': CONTRACTS, 'unrealVerified': False, 'gpuVerified': False, 'installed': False,
     'motion': 'fixed SYNTHETIC sample poses on the runtime approach line (visual test inputs); MAIN255 / 256 own the real curve, rates, sweep and handoff',
     'heights_m': {'planetRadius': R_, 'portOriginAboveSeaLevel': 1000.0, 'padTopSite': -1.655, 'cloudShellAboveSeaLevel': 6000.0, 'atmosphereTopAboveSeaLevel': 60000.0,
                   'quantumGateAbovePort': 399000.0, 'localGateSite': [0.0, -300.0, 120.0], 'heightAboveSeaLevelOfSitePoint': QH['rule']['heightAboveSeaLevel']},
     'ownership': {'near': 'frozen pad / Qinghe terrain / facilities own visible depth and collision inside their footprint (+-18 km square) whenever loaded',
                   'mid': 'agri_world analytic sphere + Qinghe shell height: everything outside the square, and the square itself while the terrain is not loaded',
                   'atmosphere': 'one aerial-perspective / SkyAtmosphere evaluation hazes every layer at its own depth (CPU: w01s_atmo ap_lut) - no layer brightens at a handoff',
                   'clouds': 'shell at R + 6 km, alpha; seen from above or below; never occludes geometry in front of it',
                   'far': 'star field + star disc at infinity (attitude only); other bodies by the representation weights',
                   'quantum': 'separate effect layer, default disabled'},
     'qinghe': {'rule': QH['rule'], 'rawToSite': QH['rawToSite'], 'terrainFrameCheck': {'report': 'reports/terrain-frame-check.json', 'worstMaxAbsDiff_m': TFC['worstMaxAbsDiff_m'], 'chunks': len(TFC['chunks'])},
                'checks': QH['checks'], 'textures': QH['textures'], 'metreScale': QH['metreScale'], 'sources': QH['sources'],
                'loadPolicy': {'recommendation': 'keep the frozen far pack loaded while the camera is within 60 km slant distance of the port (the whole in-atmosphere approach); '
                                                 'above that draw the shell with the far-fill height and no mask. The swap is a plain switch (no globe fade, no hole).',
                               'measuredPop': {k: v['pop'] for k, v in cp.items()}, 'probeFrames': 'frames/PRB-*-loaded.png / -unloaded.png',
                               'owner': 'Codex decides the actual load distance and streaming; these numbers are CPU preview measurements'},
                'region': {'texture': QR['texture'], 'bake': QR['bake']}},
     'clipping': {'cpuPreview': {'nearLayerCamera_m': [0.05, 650000.0], 'depthPass': 'Cycles ray length, 1 sample', 'farLayers': 'analytic, float64, infinity for stars'},
                  'assumptions': ['camera-relative float64 placement for every body; no full astronomical FBX, no camera-enclosing sphere',
                                  'the planet shell never encloses the camera while the camera is above it: camera.aboveShell / aboveSeaLevel recorded per pose',
                                  'inside the terrain square the shell drops to a floor 50 m under the lowest terrain vertex, so a failed mask cannot poke through a valley',
                                  'depth precision near the terrain / shell band (>= 15 m separation at 18-60 km) is Codex-owned (reversed-Z / camera-relative depth)']},
     'checks': {'shots': {'maxHoles': max(v['holes'] for v in cs.values()), 'maxShellOverNear': max(v['shellOverNear'] for v in cs.values()),
                          'maxHorizonGapPixels': max(v['horizonGapPixels'] for v in cs.values())}, 'sequence': seqm,
                'probes': {k: {'holes': v['loaded']['holes'], 'shellOverNear': v['loaded']['shellOverNear']} for k, v in cp.items()},
                'definitions': {'holes': 'terrain-owned pixels the near layer does not cover', 'shellOverNear': 'shell in front of near geometry by > max(1 m, 0.1 %)',
                                'horizonGapPixels': 'sky pixels > 1.5 px under the highest ground pixel of their azimuth bin (half-pixel bins about the local vertical)'}},
     'sun': SH['sun'], 'cameras': SH['cameras'], 'poses': poses,
     'probes': [{'id': p['id'], 'camera': p['camera'], 'altitudeAbovePortOrigin_m': p['altitudeAbovePortOrigin_m'], 'note': 'handoff probe, not a gameplay camera'} for p in SH['probes']],
     'sequence': {'id': SH['sequence']['id'], 'fps': SH['sequence']['fps'], 'seconds': SH['sequence']['seconds'], 'note': SH['sequence']['note'],
                  'frames': [{'frame': f['frame'], 'altitudeAbovePortOrigin_m': f['altitudeAbovePortOrigin_m'], 'pitchDeg': f['ship']['pitchDeg']} for f in SH['sequence']['frames']]}}
json.dump(T, open(W('data', 'transition-p1.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('W01S_LAYERS layers', len(L['layers']), 'assets', sum(len(l['assets']) for l in L['layers']), 'maps', len(M['maps']), 'mapChecks pass',
      all(m['mapChecks']['pass'] for m in M['maps'] if 'mapChecks' in m), 'roundtrip %.2e deg' % roundtrip, 'sun policy dev', max(sun_pol.values()), flush=True)
