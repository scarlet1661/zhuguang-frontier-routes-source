# ART-WORLD-01-P0 (Claude): the far / mid scene description shared by the compositor, the overview boards and the checker - built only from
# data/system-layout.json (proposed star / bodies / frames), data/starfield-catalog.json, this kit's body maps and the frozen FLIGHT-01
# atmosphere ramps (read by path). Irradiance is normalised so a lit Lambert surface at agri_world's distance has radiance = albedo * cos;
# other bodies scale by the inverse square of their star distance. One display curve (w01_far.tonemap) for every image.
import os, json, math
import numpy as np
import w01_common as C, w01_far as F, w01_noise as N
_DN = (N.ValueNoise(111), N.ValueNoise(112))


def agri_detail(bn):
    """albedo x (fields / relief variation) and cloud x (breakup) from body-frame directions; deterministic"""
    a = N.fbm(_DN[0], bn, 180.0, 4); c = N.fbm(_DN[1], bn, 36.0, 4)
    return 0.78 + 0.44 * a, np.clip(0.2 + 1.2 * c, 0, 1.3)

EXPOSURE = 2.2
# display white balance: 60 % adaptation toward the 4000 K star colour (a CPU display choice so 4000 K light does not read as sepia;
# the engine's own exposure / white balance stays Codex's)
_SUN = np.array([1.0, 0.72, 0.45])
WHITE_BALANCE = _SUN ** 0.6 / float((_SUN ** 0.6) @ np.array([0.2126, 0.7152, 0.0722]))
LOOK = {'starLimbDarkening': 0.6, 'starDiscRadiance': 60.0, 'starGlare': 0.25, 'starGlareDeg': 1.2, 'starGain': 0.5, 'bandGain': 0.004,
        'agriCloudOpacity': 0.62, 'agriNightGain': 0.12, 'agriAtmo': {'height': 60000.0, 'twilight': 0.12, 'opacity': 0.0, 'limbGain': 1.6, 'tau': 0.06, 'surfaceGain': 0.35},
        'moonDust': {'height': 8000.0, 'twilight': 0.05, 'opacity': 0.0, 'limbGain': 0.6, 'tau': 0.0, 'surfaceGain': 0.0},
        'ringRgb': [0.62, 0.55, 0.42], 'ringOpacity': 0.55}


def build(root, work):
    lay = json.load(open(os.path.join(work, 'data', 'system-layout.json'), encoding='utf-8')); p = lay['proposed']
    cat = json.load(open(os.path.join(work, 'data', 'starfield-catalog.json'), encoding='utf-8'))
    tex = lambda n, lin=True: F.load_map(os.path.join(work, 'textures', n), lin)
    st = p['star']; S = np.array(st['centerMetres']); bd = {b['id']: b for b in p['bodies']}
    d_ref = np.linalg.norm(np.array(bd['agri_world']['centerMetres']) - S)
    ramp = lambda body: F.load_map(os.path.join(root, C.FLIGHT01, 'textures', 'T_ATM_%s_limbRamp.png' % body))
    irr = lambda c: math.pi * (d_ref / np.linalg.norm(np.asarray(c) - S)) ** 2
    bodies = []
    a = bd['agri_world']
    bodies.append({'id': 'agri_world', 'index': 0, 'centre': a['centerMetres'], 'radius': a['radiusMetres'], 'frame': a['bodyFrame'], 'irradiance': irr(a['centerMetres']),
                   'albedo': tex('T_W01_agri_world_albedo.png'), 'clouds': tex('T_W01_agri_world_clouds.png', False), 'cloudOpacity': LOOK['agriCloudOpacity'],
                   'night': tex('T_W01_agri_world_night.png', False), 'nightGain': LOOK['agriNightGain'], 'atmo': dict(LOOK['agriAtmo'], limbRamp=ramp('agri_world')),
                   'detail': agri_detail})
    m = bd['mining_moon']
    bodies.append({'id': 'mining_moon', 'index': 1, 'centre': m['centerMetres'], 'radius': m['radiusMetres'], 'frame': m['bodyFrame'], 'irradiance': irr(m['centerMetres']),
                   'albedo': tex('T_W01_mining_moon_albedo.png'), 'atmo': dict(LOOK['moonDust'], limbRamp=ramp('mining_moon'))})
    g = bd['warm_giant']
    bodies.append({'id': 'warm_giant', 'index': 2, 'centre': g['centerMetres'], 'radius': g['radiusMetres'], 'frame': g['bodyFrame'], 'irradiance': irr(g['centerMetres']),
                   'albedo': tex('T_W01_warm_giant_albedo.png'), 'rings': {'pole': g['spin']['axis'], 'inner': g['rings']['innerMetres'], 'outer': g['rings']['outerMetres'],
                                                                         'rgb': LOOK['ringRgb'], 'opacity': LOOK['ringOpacity']}})
    star = {'pos': S.tolist(), 'radius': st['radiusMetres'], 'rgb': st['colorLinear'], 'limb': LOOK['starLimbDarkening'], 'discRadiance': LOOK['starDiscRadiance'],
            'glare': LOOK['starGlare'], 'glareDeg': LOOK['starGlareDeg'], 'irradiance': math.pi}
    return {'star': star, 'bodies': bodies, 'stars': cat['stars'], 'starGain': LOOK['starGain'],
            'band': {'pole': cat['galacticPole'], 'sigma': cat['bandSigmaDeg'] * 1.2, 'gain': LOOK['bandGain']}}


def sun_dir(scene, at):
    return C.unit(np.asarray(scene['star']['pos']) - np.asarray(at))
