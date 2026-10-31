# ART-WORLD-01-P0 (Claude): procedural CPU candidate maps for the bodies (equirect, body frame from data/system-layout.json: x = prime
# meridian, y = north / spin axis). Deterministic seeds. The surface ports' body coordinates are read from the layout so the port sites sit
# on plausible ground (agri_surface on farmland, mine_surface on a dark mare-like plain). Candidates for look only - not terrain data.
#   agri_world   albedo (sRGB): teal-dark seas, green-gold farmland belts, darker forest / upland, light polar ice; clouds (L, linear)
#                with a few frontal bands; night lights (L) only on land, denser near the ports.
#   mining_moon  albedo (sRGB): grey-brown regolith, darker maria, bright crater rays; airless (no clouds, no lights).
#   parent giant (proposal) albedo (sRGB): ochre-cream zonal bands with gentle turbulence.
# Usage: python w01_textures.py <source dir> <work dir>
import sys, os, json, math
import numpy as np
from PIL import Image
SRC, WORK = sys.argv[1:3]
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import w01_noise as N
LAY = json.load(open(os.path.join(WORK, 'data', 'system-layout.json'), encoding='utf-8'))
OUT = os.path.join(WORK, 'textures'); os.makedirs(OUT, exist_ok=True)


def save_srgb(name, lin):
    x = np.clip(lin, 0, 1); s = np.where(x <= 0.0031308, x * 12.92, 1.055 * np.power(x, 1 / 2.4) - 0.055)
    Image.fromarray((s * 255 + 0.5).astype(np.uint8)).save(os.path.join(OUT, name), optimize=True)


def save_l(name, a):
    Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8), 'L').save(os.path.join(OUT, name), optimize=True)


def site_dirs(body):
    return [np.array(s['bodyDir']) for s in LAY['proposed']['portSites'] if s['bodyId'] == body]


def near_sites(P, sites, deg):
    out = np.zeros(P.shape[:2])
    for s in sites:
        ang = np.degrees(np.arccos(np.clip(P @ s, -1, 1))); out = np.maximum(out, np.clip(1 - ang / deg, 0, 1))
    return out


def lerp(a, b, t):
    return a + (b - a) * t[..., None]


REP = {}
# ---------------------------------------------------------------- agri_world (2048 x 1024)
P, LO, LA = N.equirect_dirs(2048, 1024)
n1, n2, n3 = N.ValueNoise(101), N.ValueNoise(102), N.ValueNoise(103)
warp = (N.fbm(n3, P, 2.0, 3)[..., None] - 0.5) * 1.2
cont = N.fbm(n1, P, 1.6, 7, warp=warp)
sites = site_dirs('agri_world'); boost = near_sites(P, sites, 14.0)
landv = cont + 0.22 * boost - 0.02
land = np.clip((landv - 0.50) / 0.025, 0, 1)
lat_deg = np.degrees(LA)
detail = N.fbm(n2, P, 9.0, 6); fields = N.fbm(n2, P, 40.0, 3)
sea = lerp(np.array([0.012, 0.045, 0.055]), np.array([0.02, 0.075, 0.08]), np.clip((landv - 0.38) / 0.12, 0, 1))
farm_a, farm_b, forest, upland = np.array([0.20, 0.23, 0.08]), np.array([0.30, 0.27, 0.10]), np.array([0.06, 0.10, 0.04]), np.array([0.17, 0.15, 0.11])
g = lerp(farm_a, farm_b, np.clip((fields - 0.35) / 0.3, 0, 1))
g = lerp(g, forest, np.clip((detail - 0.55) / 0.12, 0, 1) * (1 - 0.7 * boost))
g = lerp(g, upland, np.clip((landv - 0.66) / 0.08, 0, 1))
alb = lerp(sea, g, land)
ice = np.clip((np.abs(lat_deg) - 74 + 6 * (detail - 0.5)) / 4, 0, 1)
alb = lerp(alb, np.array([0.62, 0.66, 0.68]), ice)
save_srgb('T_W01_agri_world_albedo.png', alb)
cl = N.fbm(N.ValueNoise(104), P, 3.0, 7, warp=(N.fbm(N.ValueNoise(105), P, 1.5, 3)[..., None] - 0.5) * 2.0)
belt = 0.55 + 0.25 * np.cos(np.radians(lat_deg) * 3.2) ** 2
clouds = np.clip((cl - 0.53) / 0.16, 0, 1) * belt
clouds *= 1 - 0.75 * near_sites(P, sites, 4.0)                        # the agri_surface site under a mostly clear sky at the epoch
save_l('T_W01_agri_world_clouds.png', clouds)
towns = N.ValueNoise(106)(P * 260.0)                                   # small specks (farm towns), clustered by a low-frequency mask
cluster = N.fbm(N.ValueNoise(107), P, 6.0, 3)
night = land * np.clip((towns - 0.80) / 0.08, 0, 1) * np.clip((cluster - 0.45) / 0.15, 0, 1) * (0.3 + 0.7 * near_sites(P, sites, 20.0)) * (1 - ice)
save_l('T_W01_agri_world_night.png', night)
lon_s, lat_s = N.body_dir_to_lonlat(np.array(sites)) if sites else (np.array([]), np.array([]))
REP['agri_world'] = {'size': [2048, 1024], 'landFraction': round(float(land.mean()), 3), 'cloudCover': round(float(clouds.mean()), 3),
                     'sitesOnLand': [float(land[min(1023, int((math.pi / 2 - la) / math.pi * 1024)), int((lo + math.pi) / (2 * math.pi) * 2048) % 2048]) > 0.5
                                     for lo, la in zip(lon_s, lat_s)]}
# ---------------------------------------------------------------- mining_moon (1024 x 512)
P, LO, LA = N.equirect_dirs(1024, 512)
m1, m2 = N.ValueNoise(201), N.ValueNoise(202)
base = N.fbm(m1, P, 2.2, 7); maria = np.clip((N.fbm(m2, P, 1.3, 4) - 0.52) / 0.06, 0, 1)
msites = site_dirs('mining_moon'); maria = np.maximum(maria, near_sites(P, msites, 10.0) * 0.8)
rng = np.random.default_rng(203); craters = np.zeros(P.shape[:2]); rays = np.zeros(P.shape[:2]); speck = N.fbm(N.ValueNoise(204), P, 30.0, 3)
for i in range(420):
    c = rng.normal(size=3); c /= np.linalg.norm(c); rad = math.radians(0.5 * (1 - rng.random()) ** -0.9)   # power-law sizes, mostly small
    rad = min(rad, math.radians(9.0)); ang = np.arccos(np.clip(P @ c, -1, 1)); age = rng.random()
    rim = np.exp(-((ang - rad) / (0.22 * rad)) ** 2); craters += (rim * 0.35 - (ang < rad) * 0.06) * (0.4 + 0.6 * age)
    if i < 4:                                                            # a few young craters: soft bright ejecta, broken by noise, no spokes
        rays += np.exp(-np.maximum(ang - rad, 0) / (rad * 3.5)) * np.clip((speck - 0.35) / 0.3, 0, 1) * 0.5
alb = np.array([0.14, 0.13, 0.12]) * (0.75 + 0.5 * base)[..., None]
alb = lerp(alb, np.array([0.075, 0.072, 0.07]), maria * 0.85)
alb = alb * (1 + 0.35 * np.clip(craters, -0.5, 1))[..., None] + (np.clip(rays, 0, 1) * 0.08)[..., None]
save_srgb('T_W01_mining_moon_albedo.png', alb)
REP['mining_moon'] = {'size': [1024, 512], 'meanAlbedo': round(float(alb.mean()), 3)}
# ---------------------------------------------------------------- proposed parent giant (1024 x 512)
gp = LAY['proposed'].get('parentBody')
if gp:
    P, LO, LA = N.equirect_dirs(1024, 512)
    t = N.fbm(N.ValueNoise(301), P, 6.0, 5)
    lat = LA + 0.05 * (t - 0.5)
    bands = 0.5 + 0.5 * np.sin(lat * 11.0 + 0.6 * np.sin(lat * 3.0))
    c0, c1, c2 = np.array([0.52, 0.42, 0.28]), np.array([0.70, 0.62, 0.46]), np.array([0.40, 0.30, 0.20])
    alb = lerp(c0, c1, bands); alb = lerp(alb, c2, np.clip((np.abs(np.degrees(LA)) - 55) / 25, 0, 1))
    alb *= (0.92 + 0.16 * N.fbm(N.ValueNoise(302), P, 14.0, 3))[..., None]
    save_srgb('T_W01_%s_albedo.png' % gp['id'], alb)
    REP[gp['id']] = {'size': [1024, 512]}
json.dump({'schema': 'world01-textures/1', 'note': 'procedural CPU candidates (look only, not terrain); equirect, body frame x = prime meridian, '
           'y = north, longitude east from +x toward -z; albedo sRGB, clouds / night linear L8', 'maps': REP},
          open(os.path.join(WORK, 'data', 'textures.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('W01_TEXTURES', json.dumps(REP), flush=True)
