# ART-WORLD-01-P0 (Claude, MAIN253): data/system-layout.json - the runtime snapshot kept verbatim under "baseline" (pinned SHA) and every
# proposal under "proposed": the primary star (K7V-M0V candidate, colour / temperature as the FLIGHT-01 atmosphere reference), body
# parentage, a frozen epoch with circular orbit and spin CANDIDATES (no game clock), the proposed parent of mining_moon, illumination at
# every port and a delta table. No baseline position, radius, frame or quantum gate is changed.
# The star position is chosen, not presumed: at the habitable distance of the candidate star from agri_world, searched over directions so
# that both surface ports are in daylight at the epoch and both agri_world stations are outside the planet's shadow; the system origin
# (the obvious reading of the coordinates) leaves agri_surface at -1.6 deg, mine_surface at -14 deg and meadow eclipsed (kept as the
# recorded alternative).
# mining_moon sits 0.20 AU from agri_world, far outside its Hill sphere, so it cannot be its moon: proposed parent = one warm sub-Saturn
# candidate placed beside the moon (tidally locked moon, giant fixed in the mine port's sky), clear of every route; alternative = the
# star itself (legacy name only).
# Usage: python w01_layout.py <source dir> <游戏 root> <work dir>
import sys, os, json, math
import numpy as np
SRC, ROOT, WORK = sys.argv[1:4]
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import w01_common as C
SNAP = C.snapshot(ROOT)
B = {b['id']: b for b in SNAP['bodies']}; LOC = {l['id']: l for l in SNAP['locations']}
A = np.array(B['agri_world']['centerMetres']); MO = np.array(B['mining_moon']['centerMetres'])
RA, RM = B['agri_world']['radiusMetres'], B['mining_moon']['radiusMetres']
ATMO = C.load_json(ROOT, C.FLIGHT01, 'atmosphere.json')
STAR = {'id': 'primary_star', 'nameNote': 'working id; display name for Codex / design', 'class': 'K7V-M0V candidate', 'teffK': 4000.0,
        'radiusSolar': 0.62, 'massSolar': 0.62, 'colorLinear': ATMO['referenceSun']['colorLinear'],
        'colorSource': C.FLIGHT01 + '/atmosphere.json referenceSun (K7/M0 4000 K)'}
STAR['luminositySolar'] = STAR['radiusSolar'] ** 2 * (STAR['teffK'] / 5772.0) ** 4
STAR['radiusMetres'] = STAR['radiusSolar'] * C.RSUN
D_HAB = math.sqrt(STAR['luminositySolar']) * C.AU                          # Earth-equivalent insolation distance
SKY165 = 'Starship-Interior/artifacts/stellar-concepts-main165/data/sky-geometry.json'
CONTRACT168 = 'Starship-Unreal-Lab/SourceData/StellarEnvironment168/contract.json'
G165 = C.load_json(ROOT, SKY165)['gasGiantOption']['body']
GIANT = {'id': 'warm_giant', 'appearanceId': 'sky_mining_parent_candidate', 'nameNote': 'working id; the MAIN165 ringed parent candidate kept verbatim '
         '(appearance-only in StellarEnvironment168); proposal only - not a destination, no market, no route',
         'source': {'path': SKY165, 'sha256': C.sha(os.path.join(ROOT, SKY165)), 'key': 'gasGiantOption.body'}, 'class': 'warm Saturn-mass ringed giant candidate',
         'centerMetres': G165['centre_m'], 'radiusMetres': G165['radius_m'], 'pole': G165['pole'], 'ringRadiiMetres': G165['ring_radii_m'],
         'moonOrbitRadiusMetres': G165['orbitOfMiningMoon_m'], 'massKg': 5.68e26,
         'massNote': 'Saturn mass (density ~630 kg/m3); the star search keeps the agri_world / giant orbits >= 4 mutual Hill radii apart '
                     '(Gladman 2*sqrt(3) = 3.46 for circular orbits)'}
GC = np.array(GIANT['centerMetres'])
ROUTES = json.load(open(os.path.join(WORK, 'data', 'routes.json'), encoding='utf-8'))['routes']


def loc_o(i):
    return np.array(LOC[i]['frame']['origin'])


def elev(i, star):
    u = np.array(LOC[i]['frame']['up']); d = C.unit(star - loc_o(i))
    return math.degrees(math.asin(np.clip(u @ d, -1, 1)))


def shadowed(p, star, c, r, margin):
    s = C.unit(star - p); rr = p - c; t = rr @ s
    return bool(t < 0 and np.linalg.norm(rr - t * s) < r + margin)


def eclipse_report(star, bodies):
    out = {}
    for i in LOC:
        p = loc_o(i); out[i] = [b for b, (c, r) in bodies.items() if np.linalg.norm(p - c) > r * 1.0001 and shadowed(p, star, c, r, 0.0)]
    return out


M_AGRI = 5.97e24                                                           # Earth-mass candidate for the Hill test only
HILL_MIN = 4.0                                                             # Gladman: two circular orbits are Hill-stable beyond 2*sqrt(3) = 3.46


def hill_separation(star):
    """orbit separation of agri_world and the giant in mutual Hill radii"""
    aa, ag = np.linalg.norm(A - star), np.linalg.norm(GC - star)
    rh = ((GIANT['massKg'] + M_AGRI) / (3 * STAR['massSolar'] * C.MSUN)) ** (1 / 3) * (aa + ag) / 2
    return abs(ag - aa) / rh


def star_score(star):
    ea, em = elev('agri_surface', star), elev('mine_surface', star)
    lh = not shadowed(loc_o('haven'), star, A, RA, 6e4); lm = not shadowed(loc_o('meadow'), star, A, RA, 6e4)
    mp = loc_o('mine_surface'); sun_g = math.degrees(math.acos(np.clip(C.unit(star - mp) @ C.unit(GC - mp), -1, 1)))
    gok = sun_g > 30 and not shadowed(MO, star, GC, GIANT['radiusMetres'], 0) and not shadowed(GC, star, MO, RM, 0)
    fh, fm = lit_fraction('haven', star), lit_fraction('meadow', star)
    ok = 20 <= ea <= 50 and 12 <= em <= 45 and lh and lm and gok and hill_separation(star) >= HILL_MIN and min(fh, fm) >= 0.5
    pen = abs(ea - 35) + abs(em - 25) + 40 * (1 - min(fh, fm)) + 0.1 * math.degrees(math.acos(np.clip(C.unit(star - A) @ C.unit(-A), -1, 1)))
    return ok, pen, ea, em


def lit_fraction(lid, star):
    """illuminated fraction of agri_world's disc seen from a station: (1 + cos phase) / 2"""
    o = loc_o(lid); return 0.5 * (1 + C.unit(star - A) @ C.unit(o - A))


cands = []
for el in np.arange(-88, 89, 1.0):
    for az in np.arange(0, 360, 1.0):
        e, a = math.radians(el), math.radians(az)
        star = A + D_HAB * np.array([math.cos(e) * math.cos(a), math.sin(e), math.cos(e) * math.sin(a)])
        ok, pen, ea, em = star_score(star)
        if ok:
            cands.append((pen, float(el), float(az), ea, em))
cands.sort()
pen, el, az, ea, em = cands[0]
e, a = math.radians(el), math.radians(az)
S = A + D_HAB * np.array([math.cos(e) * math.cos(a), math.sin(e), math.cos(e) * math.sin(a)])
alt_origin = {'position': [0.0, 0.0, 0.0], 'agriSurfaceSunElevDeg': round(elev('agri_surface', np.zeros(3)), 2),
              'mineSurfaceSunElevDeg': round(elev('mine_surface', np.zeros(3)), 2), 'meadowEclipsed': shadowed(loc_o('meadow'), np.zeros(3), A, RA, 6e4),
              'why': 'system origin is the obvious reading (|agri_world| = %.3f AU vs habitable %.3f AU) but leaves both surface ports in night and '
                     'meadow in the planet shadow at the frozen epoch' % (np.linalg.norm(A) / C.AU, D_HAB / C.AU)}


def orbit_normal(r_vec):
    y = np.array([0.0, 1.0, 0.0]); r = C.unit(r_vec)
    return C.unit(y - (y @ r) * r)


def kepler_period(a, m):
    return 2 * math.pi * math.sqrt(a ** 3 / (C.G * m))


def body_frame(north, x_hint):
    n = C.unit(north); x = C.unit(np.asarray(x_hint) - (np.asarray(x_hint) @ n) * n); z = np.cross(x, n)
    return np.array([x, n, z])


# ---------------------------------------------------------------- the proposed parent of mining_moon (MAIN165 candidate, checked here)
mine_up = np.array(LOC['mine_surface']['frame']['up']); sun_m = C.unit(S - MO)
segs = [np.array(r['points']) for r in ROUTES]
gclear = min(C.segment_point_distance(p[j - 1], p[j], GC)[0] for p in segs for j in range(1, len(p))) / GIANT['radiusMetres']
gel_port = math.degrees(math.asin(np.clip(mine_up @ C.unit(GC - loc_o('mine_surface')), -1, 1)))
gphase = math.degrees(math.acos(np.clip(C.unit(GC - MO) @ sun_m, -1, 1)))
moon_vs_ring = math.degrees(math.asin(np.clip(C.unit(MO - GC) @ C.unit(GIANT['pole']), -1, 1)))
GIANT.update(directionFromMoon=C.unit(GC - MO).round(9).tolist(), elevationAtMinePortDeg=round(gel_port, 2), moonLatitudeAboveRingPlaneDeg=round(moon_vs_ring, 2),
             agriGiantSeparationMutualHill=round(hill_separation(S), 2),
             moonOrbitDistanceCheckMetres=round(float(np.linalg.norm(GC - MO)), 1),
             sunMoonGiantAngleDeg=round(gphase, 2), routeClearanceRadii=round(gclear, 1),
             moonOrbitPeriodDays=round(kepler_period(GIANT['moonOrbitRadiusMetres'], GIANT['massKg']) / 86400, 3),
             angularDiameterAtMinePortDeg=round(C.angular_diameter_deg(GIANT['radiusMetres'], np.linalg.norm(GC - loc_o('mine_surface'))), 3),
             hillRadiusMetres=float(np.linalg.norm(GC - S) * (GIANT['massKg'] / (3 * STAR['massSolar'] * C.MSUN)) ** (1 / 3)))
# ---------------------------------------------------------------- frames, orbits, spin candidates (frozen epoch)
r_a = A - S; n_a = orbit_normal(r_a); s_a = C.unit(-r_a)
# spin axis candidate: agri_surface (fixed frame, up +Y) at a temperate 50 N near the spring equinox (sub-solar latitude 0) in the early
# afternoon; with the star 35 deg above that port the obliquity follows (~21 deg, Earth-like) and is reported, not imposed. (45 N in late
# spring would force ~44 deg.)
PORT_LAT, SUBSOLAR, best_n = 50.0, 0.0, None
for th in np.arange(0.0, 180.0, 0.25):
    for ph in np.arange(0.0, 360.0, 0.25):
        t_, p_ = math.radians(th), math.radians(ph)
        n_ = np.array([math.sin(t_) * math.cos(p_), math.cos(t_), math.sin(t_) * math.sin(p_)])
        lat_ = math.degrees(math.asin(n_[1])); dec_ = math.degrees(math.asin(np.clip(n_ @ s_a, -1, 1)))
        if abs(lat_ - PORT_LAT) < 0.25 and abs(dec_ - SUBSOLAR) < 0.25:
            fr_ = body_frame(n_, s_a); bd_ = fr_ @ np.array([0.0, 1.0, 0.0]); hour_ = (12 + math.degrees(math.atan2(-bd_[2], bd_[0])) / 15) % 24
            ob_ = math.degrees(math.acos(np.clip(n_ @ n_a, -1, 1)))
            key = (abs(hour_ - 14.0), ob_)
            if best_n is None or key < best_n[0]:
                best_n = (key, n_, ob_, hour_)
_, spin_a, obliq_deg, _ = best_n
FR_A = body_frame(spin_a, s_a)                                             # longitude 0 = local noon at the epoch
r_g = GC - S; n_g = orbit_normal(r_g); pole_g = C.unit(GIANT['pole']); u_mg = C.unit(MO - GC)
n_m = C.unit(pole_g - (pole_g @ u_mg) * u_mg)                              # moon orbit as close to the ring plane as its position allows
FR_M = body_frame(n_m, GC - MO)                                            # tidally locked: longitude 0 faces the giant
FR_G = body_frame(pole_g, -r_g)
M_STAR = STAR['massSolar'] * C.MSUN
bodies_prop = [
    {'id': 'primary_star', 'kind': 'star', 'parentId': None, 'centerMetres': S.tolist(), 'radiusMetres': STAR['radiusMetres'], 'massKg': M_STAR},
    {'id': 'agri_world', 'kind': 'terrestrial, atmosphere (FLIGHT-01 agri_world)', 'parentId': 'primary_star', 'centerMetres': A.tolist(), 'radiusMetres': RA,
     'orbit': {'type': 'circular candidate', 'radiusMetres': float(np.linalg.norm(r_a)), 'radiusAU': round(float(np.linalg.norm(r_a) / C.AU), 5),
               'normal': n_a.round(9).tolist(), 'periodDays': round(kepler_period(np.linalg.norm(r_a), M_STAR) / 86400, 2)},
     'spin': {'axis': spin_a.round(9).tolist(), 'obliquityDeg': round(obliq_deg, 2), 'siderealDayHours': 26.0,
              'subsolarLatitudeDeg': round(math.degrees(math.asin(np.clip(spin_a @ s_a, -1, 1))), 2), 'epochSeason': 'near the northern spring equinox',
              'primeMeridian': 'local noon at the epoch', 'choice': 'agri_surface at %g N in the early afternoon; obliquity follows' % PORT_LAT},
     'bodyFrame': FR_A.round(9).tolist(),
     'insolationEarth': round(float(STAR['luminositySolar'] / (np.linalg.norm(r_a) / C.AU) ** 2), 4)},
    {'id': 'mining_moon', 'kind': 'airless rocky (FLIGHT-01 mining_moon candidate)', 'parentId': 'warm_giant', 'parentAlternative': 'primary_star',
     'centerMetres': MO.tolist(), 'radiusMetres': RM,
     'orbit': {'type': 'circular candidate around warm_giant', 'radiusMetres': GIANT['moonOrbitRadiusMetres'], 'normal': n_m.round(9).tolist(),
               'periodDays': GIANT['moonOrbitPeriodDays']},
     'spin': {'axis': n_m.round(9).tolist(), 'tidallyLocked': True, 'primeMeridian': 'sub-giant point'}, 'bodyFrame': FR_M.round(9).tolist(),
     'insolationEarth': round(float(STAR['luminositySolar'] / (np.linalg.norm(MO - S) / C.AU) ** 2), 4)},
    {'id': 'warm_giant', 'kind': GIANT['class'], 'parentId': 'primary_star', 'centerMetres': GC.tolist(), 'radiusMetres': GIANT['radiusMetres'], 'massKg': GIANT['massKg'],
     'orbit': {'type': 'circular candidate', 'radiusMetres': float(np.linalg.norm(r_g)), 'radiusAU': round(float(np.linalg.norm(r_g) / C.AU), 5),
               'normal': n_g.round(9).tolist(), 'periodDays': round(kepler_period(np.linalg.norm(r_g), M_STAR) / 86400, 2)},
     'spin': {'axis': pole_g.round(9).tolist(), 'rotationHours': 11.0, 'obliquityDeg': round(math.degrees(math.acos(np.clip(pole_g @ n_g, -1, 1))), 2)},
     'rings': {'innerMetres': GIANT['ringRadiiMetres'][0], 'outerMetres': GIANT['ringRadiiMetres'][1], 'plane': 'giant equator (pole above)',
               'status': 'appearance candidate; ring shadow / daylight need the separate review StellarEnvironment168 asks for'},
     'bodyFrame': FR_G.round(9).tolist(), 'proposalOnly': True}]
BF = {'agri_world': (A, RA, FR_A), 'mining_moon': (MO, RM, FR_M), 'warm_giant': (GC, GIANT['radiusMetres'], FR_G)}
sites = []
for lid, l in LOC.items():
    o = loc_o(lid); row = {'locationId': lid, 'bodyId': l['bodyId'], 'surface': l['surface'], 'frame': l['frame'], 'quantumGateMetres': l['quantumGateMetres'],
                           'sunDirection': C.unit(S - o).round(9).tolist(), 'sunElevationDeg': round(elev(lid, S), 2),
                           'starDistanceAU': round(float(np.linalg.norm(S - o) / C.AU), 5),
                           'starAngularDiameterDeg': round(C.angular_diameter_deg(STAR['radiusMetres'], np.linalg.norm(S - o)), 4)}
    if l['bodyId']:
        c, r, fr = BF[l['bodyId']]; v = o - c; bd = fr @ C.unit(v)
        row.update(bodyDir=bd.round(9).tolist(), latDeg=round(math.degrees(math.asin(np.clip(bd[1], -1, 1))), 3),
                   lonDeg=round(math.degrees(math.atan2(-bd[2], bd[0])), 3), altitudeMetres=round(float(np.linalg.norm(v) - r), 1),
                   localSolarHour=round((12 + math.degrees(math.atan2(-bd[2], bd[0])) / 15) % 24, 2) if l['bodyId'] == 'agri_world' else None,
                   bodyAngularDiameterDeg=round(C.angular_diameter_deg(r, np.linalg.norm(v)), 3))
    sites.append(row)
ecl = eclipse_report(S, {k: (v[0], v[1]) for k, v in BF.items()})
for s_ in sites:
    s_['inShadowOf'] = ecl[s_['locationId']]
delta = [{'item': 'primary_star', 'baseline': None, 'proposed': 'K7V-M0V candidate at %s m (%.4f AU from agri_world)' % ([round(x) for x in S], np.linalg.norm(r_a) / C.AU),
          'why': 'snapshot star = null; FLIGHT-01 already assumed a 4000 K K7/M0 sun; habitable distance for that star; direction lights both surface ports'},
         {'item': 'agri_world.parentId', 'baseline': None, 'proposed': 'primary_star', 'why': 'only body at the habitable distance'},
         {'item': 'mining_moon.parentId', 'baseline': None, 'proposed': 'warm_giant (alternative: primary_star)',
          'why': 'mining_moon is %.3f AU from agri_world, ~%.0fx its Hill radius - cannot be its moon; a giant explains the legacy name' %
                 (np.linalg.norm(MO - A) / C.AU, np.linalg.norm(MO - A) / (np.linalg.norm(r_a) * (5.97e24 / (3 * M_STAR)) ** (1 / 3)))},
         {'item': 'warm_giant', 'baseline': None, 'proposed': 'MAIN165 ringed candidate kept verbatim: %.0f km radius, %.0f km from mining_moon, Saturn mass' %
          (GIANT['radiusMetres'] / 1e3, GIANT['moonOrbitRadiusMetres'] / 1e3),
          'why': 'the one optional distant body the contract allows; already the appearance id sky_mining_parent_candidate; not a destination; '
                 'nearest route passes %.1f giant radii away' % gclear},
         {'item': 'epoch / orbits / spin', 'baseline': None, 'proposed': 'frozen epoch 0; circular orbit and spin candidates only', 'why': 'MAIN253: no authoritative game clock'},
         {'item': 'body centres, radii, location frames, quantum gates', 'baseline': 'snapshot', 'proposed': 'unchanged', 'why': 'route timing / saves are Codex authority'}]
json.dump({'schema': 'world01-system-layout/1', 'units': 'metres, float64, system +Y up (WFStellar)', 'epoch': {'id': 'P0-frozen-epoch-0', 'gameClock': False},
           'baseline': {'path': C.SNAPSHOT[0], 'sha256': C.SNAPSHOT[1], 'snapshot': SNAP},
           'proposed': {'star': dict(STAR, centerMetres=S.tolist(), searchDirectionFromAgriDeg={'elevation': el, 'azimuthFromXTowardZ': az},
                                     habitableDistanceAU=round(D_HAB / C.AU, 5), luminositySolar=round(STAR['luminositySolar'], 5),
                                     searchCandidatesAccepted=len(cands), alternativeOrigin=alt_origin),
                        'bodies': bodies_prop, 'parentBody': GIANT, 'portSites': sites, 'routesChecked': len(segs)},
           'delta': delta}, open(os.path.join(WORK, 'data', 'system-layout.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('W01_LAYOUT star el/az', el, az, 'agri_surface', round(ea, 1), 'mine', round(em, 1), 'giant el', round(gel_port, 1), 'phase', round(gphase, 1),
      'clear', round(gclear, 1), 'eclipses', {k: v for k, v in ecl.items() if v}, flush=True)
