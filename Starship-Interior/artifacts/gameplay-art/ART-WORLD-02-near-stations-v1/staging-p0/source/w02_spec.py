# ART-WORLD-02 (Claude, MAIN260 contract ART-WORLD-02-near-stations-main260): meadow / relay near-module P0 SCHEME - shared definitions
# for the python and Blender tools.
# Frame: station165, Blender metres (x right, y outbound - the +Y gate is 300 m out, z up; origin = the ship reference point inside the
# shared original hangar). Every number below that is not marked PROPOSAL comes from a frozen source:
#   concept geometry  stellar-concepts-main165-r4/data/<station>_mesh.obj (one 'o' group per concept part, r4 = r3 geometry)
#   keep-outs / hull  Starship-Unreal-Lab/SourceData/StellarEnvironment168/contract.json revision 2 (places[].newSolidExclusionVolumes...)
#   approach slots    ART-FLIGHT-01-runtime-space-main235: +-40 m lateral, 100 / 200 / 300 m out along the departure line
#   cameras           K-01 cockpit eye UE (725, 0, 187) cm, FOV 76; default external orbit yaw -0.68 / elevation 0.36 / 3100 cm / FOV 52
#                     (the conventions the WORLD-01 P1 slice used, MAIN257 contract camera section)
# Sockets, collision, load ranges and flight paths are NOT set here - see PENDING.
import os, json, hashlib, math
import numpy as np

GA = 'Starship-Interior/artifacts/gameplay-art/'
R4 = 'Starship-Interior/artifacts/stellar-concepts-main165-r4'
CURRENT_WORLD = 'Starship-Interior/artifacts/stellar-concepts-main165/work/current-world.blend'
SE168 = 'Starship-Unreal-Lab/SourceData/StellarEnvironment168'
FLIGHT01 = GA + 'ART-FLIGHT-01-flight-visuals-v1/staging-p1'
HAVEN_A = GA + 'ART-GP-006-main173-closeout/staging/ART-GP-006A-haven-r4'
HAVEN_B = GA + 'ART-GP-006-main173-closeout/staging/ART-GP-006B-haven-ring-r3'
MAIN235 = 'Starship-Unreal-Lab/Docs/ArtContracts/ART-FLIGHT-01-runtime-space-main235.json'
CURRENT_ORIGINS = {'haven': (0.0, 0.0, 0.0), 'relay': (0.0, 6000.0, 0.0), 'meadow': (-4800.0, 3000.0, 0.0)}   # current-world.blend placement
STATIONS = ('meadow', 'relay')
GATE_Y = 300.0; BUOYS = [(sx * 40.0, y, 0.0) for y in (100.0, 200.0, 300.0) for sx in (-1, 1)]
VIEWS = {'far6km': 6000.0, 'mid1500': 1500.0, 'gate300': 300.0, 'final120': 120.0}   # DIAGNOSTIC: cockpit eye on the approach line, looking -Y
EYE_Z = 1.87; COCKPIT_FOV = 76.0
MAIN260 = ('Starship-Unreal-Lab/Docs/ArtContracts/ART-WORLD-02-near-stations-main260.json', '50abed0ffbd54e002c9f1095c709d49df13d1900e36afa133bae73ac3041852b')
MAIN257 = 'Starship-Unreal-Lab/Docs/ArtContracts/ART-WORLD-01-system-layers-main257.json'
SNAPSHOT = ('Starship-Unreal-Lab/Docs/ArtContracts/ART-WORLD-01-system-main253-snapshot.json', '3dbd826070cda28756be93fa0ae8cccd3f769bdcb99c11b5d64b984633e4b4fe')

# ---------------------------------------------------------------- approach shot pairs (MAIN260: 2 groups per station, 1st / 3rd person)
SEAT_EYE = (7.25, 0.0, 1.87); ORBIT = {'yawRad': -0.68, 'elevationRad': 0.36, 'distanceM': 31.0, 'centreShipM': (0.0, 0.0, 1.0)}; EXT_FOV = 52.0
SHOT_GROUPS = [
    ('G1-approach', '进近：门点（离泊位 300 m，航向朝站）', (0.0, 300.0, 0.0),
     'position = StellarEnvironment168 localGateBlenderM (0, 300, 0); attitude PROPOSAL: level, nose toward the berth (-Y) - MAIN255 / 256 own the real curve'),
    ('G2-near-berth', '近泊位：机库口外（离泊位 95 m，船头距机库保护包络 3 m）', (0.0, 95.0, 0.0),
     'position PROPOSAL on the straight departure line inside buoy pair 1 (y 100); attitude PROPOSAL: level, nose -Y; the turn into the hangar is runtime-owned'),
]


def ship_axes():
    """inbound attitude (PROPOSAL): forward -Y, up +Z, right = forward x up (the WORLD-01 convention)"""
    f = np.array([0.0, -1.0, 0.0]); u = np.array([0.0, 0.0, 1.0]); return f, np.cross(f, u), u


def cameras(pos, dragged=False):
    """first-person (cockpit eye) and default third-person orbit cameras for a ship at pos; rows of 'rotation' = right, up, forward"""
    f, r, u = ship_axes(); p = np.asarray(pos, float); local = lambda q: p + q[0] * f + q[1] * r + q[2] * u
    out = {'firstPerson': {'view': 'cockpit', 'position': local(SEAT_EYE).tolist(), 'rotation': [r.tolist(), u.tolist(), f.tolist()], 'fovHDeg': COCKPIT_FOV,
                           'source': 'K-01 cockpit eye UE (725, 0, 187) cm, FOV 76 (WORLD-01 P1 slice-shots / MAIN257 camera section)'}}
    for key, yaw, src in (('thirdPersonDefault', ORBIT['yawRad'], 'UpdateOrbit default yaw -0.68 / elevation 0.36 / 3100 cm / FOV 52 (MAIN257 camera section)'),) + \
            ((('thirdPersonDragged', ORBIT['yawRad'] - math.pi, 'DIAGNOSTIC: player-dragged half turn of the default orbit - NOT a default view'),) if dragged else ()):
        el = ORBIT['elevationRad']; d = np.array([math.cos(yaw) * math.cos(el), math.sin(yaw) * math.cos(el), math.sin(el)])
        ce = local(ORBIT['centreShipM']); oe = local(np.array(ORBIT['centreShipM']) + d * ORBIT['distanceM']); cf = (ce - oe) / np.linalg.norm(ce - oe)
        cr = np.cross(cf, u); cr /= np.linalg.norm(cr); cu = np.cross(cr, cf)
        out[key] = {'view': 'external', 'position': oe.tolist(), 'rotation': [cr.tolist(), cu.tolist(), cf.tolist()], 'fovHDeg': EXT_FOV, 'orbitYawRad': yaw, 'source': src}
    return out

# ---------------------------------------------------------------- the piece split (concept part -> proposed named piece)
# role: what the piece is for; identity: what it tells the pilot (远 far / 中 mid / 近 near); kit: shared or reused component family
PIECES = {
    'meadow': [
        ('Hub', ['hub', 'hub_beacon'], 'central spine, docking-axis landmark with top beacon', '远：竖向主轴 + 顶部信标', None),
        ('HangarLink', ['hangar_link'], 'pressurised link from the shared hangar to the hub', '近', 'K-HangarLink'),
        ('GreenhouseA', ['greenhouse_0_drum', 'greenhouse_0_glazing', 'greenhouse_0_ends', 'greenhouse_0_spokes'], 'large rotating greenhouse drum (88 m x 200 m) + glazing + spokes', '远：农业站标志（温室筒）', 'K-GreenhouseDrum'),
        ('GreenhouseA_Mirrors', ['greenhouse_0_mirrors'], 'sun mirrors of drum A (thin, large) - own piece for its far silhouette / LOD', '远：亮反光翼', 'K-GreenhouseDrum'),
        ('GreenhouseB', ['greenhouse_1_drum', 'greenhouse_1_glazing', 'greenhouse_1_ends', 'greenhouse_1_spokes'], 'smaller greenhouse drum (60 m x 132 m)', '远 / 中', 'K-GreenhouseDrum'),
        ('GreenhouseB_Mirrors', ['greenhouse_1_mirrors'], 'sun mirrors of drum B', '远', 'K-GreenhouseDrum'),
        ('Tanks', ['tanks'], 'water / nutrient tank cluster under the hub', '中', 'K-Tank'),
        ('SolarWing', ['solar'], 'solar wing above the hub', '中', None),
        ('Habitation', ['habitation', 'habitation_windows', 'habitation_link'], 'crew block on the -Y side with its link', '中 / 近（亮窗带）', 'K-WindowStrip'),
        ('StorageYard', ['storage_rack', 'storage_containers', 'storage_arm', 'storage_link'], 'produce storage rack, containers and loading arm', '中', 'K-Container'),
        ('BerthSigns', ['berth_sign_N_posts', 'berth_sign_N_bar', 'berth_sign_N_board', 'berth_sign_P_posts', 'berth_sign_P_bar', 'berth_sign_P_board'],
         'berth sign frames above both hangar mouths (blank boards; text drawn by the runtime)', '近：泊位号（运行时绘制）', 'K-BerthSign'),
    ],
    'relay': [
        ('Mast', ['mast', 'mast_bands'], '621 m lattice mast with colour bands', '远：中继站标志（竖线）', 'K-Truss'),
        ('MastPods', ['mast_pods'], 'equipment pods on the mast', '中', None),
        ('MastBeacons', ['mast_beacons'], 'beacon strings along the mast', '远：发光竖线', 'K-Beacon'),
        ('DishA', ['dish_0_arm', 'dish_0', 'dish_0_feed'], 'main dish (74 x 105 m) high on the mast', '远 / 中', 'K-Dish'),
        ('DishB', ['dish_1_arm', 'dish_1', 'dish_1_feed'], 'mid dish', '中', 'K-Dish'),
        ('DishC', ['dish_2_arm', 'dish_2', 'dish_2_feed'], 'lower dish under the hangar plane', '中', 'K-Dish'),
        ('RadiatorFan', ['radiator_fan'], 'radiator fan above the service area', '中', None),
        ('RingAntenna', ['ring_antenna', 'ring_antenna_spokes'], 'ring antenna at the mast top (open ring, 122 m)', '远', None),
        ('ServiceModule', ['service_module', 'service_module_windows', 'service_module_tanks'], 'crew / service block on the -Y side with tanks', '中 / 近', 'K-Tank'),
        ('ServiceTrusses', ['service_truss_to_mast', 'service_truss_to_hangar'], 'two braced trusses (to the mast, to the hangar)', '近', 'K-Truss'),
        ('HangarLink', ['hangar_link'], 'link from the shared hangar to the mast foot', '近', 'K-HangarLink'),
        ('BerthSigns', ['berth_sign_N_posts', 'berth_sign_N_bar', 'berth_sign_N_board', 'berth_sign_P_posts', 'berth_sign_P_bar', 'berth_sign_P_board'],
         'berth sign frames above both hangar mouths', '近：泊位号（运行时绘制）', 'K-BerthSign'),
    ]}
DECORATION_PARTS = {'greenhouse_0_glazing', 'greenhouse_1_glazing', 'habitation_windows', 'service_module_windows'}   # r4 roles

# ---------------------------------------------------------------- reused / shared component families (kit)
KIT = {
    'K-HangarLink': {'what': 'square-section pressurised link, 9.5 m section', 'usedBy': ['meadow/HangarLink 24.2 m', 'relay/HangarLink 28.2 m'],
                     'proposal': 'one parametric section, two lengths; same pivot rule (hangar end)'},
    'K-BerthSign': {'what': 'two posts + bar + blank board above each hangar mouth (r4: board 18 x 4.4 m at y +-45.9..46.5, z 33.3..37.7)',
                    'usedBy': ['meadow/BerthSigns', 'relay/BerthSigns'], 'reuseFrom': HAVEN_A + ' SM_AGP006_Haven_Berth07Marker (blank board, text by the runtime, socket +X = board normal)',
                    'proposal': 'adopt the 006A board convention (18 x 2.8 m text face, socket 2 cm in front, +X normal); board size / socket positions PENDING the installed hangar mouth data'},
    'K-Tank': {'what': 'cylindrical / spherical tanks', 'usedBy': ['meadow/Tanks', 'relay/ServiceModule tanks'], 'reuseFrom': HAVEN_A + ' SM_AGP006_Haven_TankFarm (spheres + struts)'},
    'K-Container': {'what': 'standard containers 12.19 x 2.44 x 2.59 m', 'usedBy': ['meadow/StorageYard'], 'reuseFrom': HAVEN_A + ' SM_AGP006_Haven_CraneDeck containers'},
    'K-Truss': {'what': 'braced truss bays (members never wide enough for the K-01 section 5.75 x 12.84 m)', 'usedBy': ['relay/Mast', 'relay/ServiceTrusses'],
                'reuseFrom': HAVEN_A + ' SM_AGP006_Haven_RepairCradle link truss'},
    'K-WindowStrip': {'what': 'lit window strips (decoration, no collision)', 'usedBy': ['meadow/Habitation', 'relay/ServiceModule'], 'reuseFrom': 'MI_AGP006_WindowWarm (006B)'},
    'K-GreenhouseDrum': {'what': 'drum + glazing bands + end caps + spokes + mirror fins', 'usedBy': ['meadow/GreenhouseA', 'meadow/GreenhouseB'], 'proposal': 'one drum family, two sizes'},
    'K-Dish': {'what': 'dish + arm + feed', 'usedBy': ['relay/DishA', 'relay/DishB', 'relay/DishC'], 'proposal': 'one dish family, three sizes'},
    'K-Beacon': {'what': 'beacon light points', 'usedBy': ['relay/MastBeacons', 'meadow/Hub beacon'], 'reuseFrom': 'MI_AGP006_Beacon (006A / 006B)'},
}
MATERIALS = 'MI_AGP006_* parameter set (006A / 006B): HullPanel, StructureDark, Beacon, HazardAmber, WindowWarm; greenhouse glass = MI_AGP006_GreenhouseGlass (006C near) - final assignment PENDING'

# ---------------------------------------------------------------- PROPOSAL: approach identity crowns (optional pieces, +Y mouth)
# The two stations share the original hangar, link and sign frames, so in the final approach (inside ~300 m the station-specific
# modules sit 25-70 deg to the right) both look the same. A small crown above the +Y mouth, behind the sign board, gives each a
# function-specific shape in the centre of the approach view. Kept behind the sign board at y 38..41.5 (the outbound corridor starts
# at y 48: >= 6.5 m), base z 29.5 (original assembly top 28.48: >= 1 m), rising above the board; its feet need a mount on the installed
# hangar roof - mount data PENDING.
CROWN_Y = (38.0, 41.5); CROWN_Z0 = 29.5


def _box(c, h, ax=None):
    """triangles of an oriented box: centre c, half sizes h, rows of ax = local axes"""
    ax = np.eye(3) if ax is None else np.asarray(ax, float); c = np.asarray(c, float); h = np.asarray(h, float)
    s = np.array([[-1, -1, -1], [1, -1, -1], [1, 1, -1], [-1, 1, -1], [-1, -1, 1], [1, -1, 1], [1, 1, 1], [-1, 1, 1]], float)
    v = c + (s * h) @ ax
    f = [(0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7), (0, 1, 5), (0, 5, 4), (1, 2, 6), (1, 6, 5), (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7)]
    return v[np.array(f)]


def _beam(a, b, t):
    """square beam of thickness t from point a to b"""
    a, b = np.asarray(a, float), np.asarray(b, float); d = b - a; L = np.linalg.norm(d); x = d / L
    up = np.array([0, 0, 1.0]) if abs(x[2]) < 0.9 else np.array([1.0, 0, 0]); y = np.cross(up, x); y /= np.linalg.norm(y); z = np.cross(x, y)
    return _box((a + b) / 2, (L / 2, t / 2, t / 2), np.array([x, y, z]))


def _disc(c, n, r, depth, seg=16):
    """shallow dish: cone of radius r and depth along -n (open bowl, both faces)"""
    c, n = np.asarray(c, float), np.asarray(n, float) / np.linalg.norm(n); u = np.cross(n, [0, 0, 1.0]); u /= np.linalg.norm(u); w = np.cross(n, u)
    apex = c - n * depth; ring = [c + r * (math.cos(2 * math.pi * k / seg) * u + math.sin(2 * math.pi * k / seg) * w) for k in range(seg)]
    tris = []
    for k in range(seg):
        tris += [(apex, ring[k], ring[(k + 1) % seg]), (apex, ring[(k + 1) % seg], ring[k])]
    return np.array(tris)


def crown(station):
    """PROPOSAL geometry: returns {sub-part: triangles} in site metres"""
    y0, y1 = CROWN_Y; t = 0.9; out = {}
    if station == 'meadow':                                          # greenhouse arch: two semicircular ribs + purlins + glazing band
        R, zc, seg = 22.0, CROWN_Z0 + 1.0, 18; ribs = []
        for yy in (y0 + 0.5, y1 - 0.5):
            pts = [(R * math.cos(math.pi * k / seg), yy, zc + R * math.sin(math.pi * k / seg)) for k in range(seg + 1)]
            ribs += [_beam(pts[k], pts[k + 1], t) for k in range(seg)]
            ribs += [_beam((sx * R, yy, CROWN_Z0), (sx * R, yy, zc), t) for sx in (-1, 1)]
        purl = [_beam((R * math.cos(math.pi * k / 6), y0 + 0.5, zc + R * math.sin(math.pi * k / 6)), (R * math.cos(math.pi * k / 6), y1 - 0.5, zc + R * math.sin(math.pi * k / 6)), t * 0.8)
                for k in range(7)]
        out['ribs'] = np.vstack(ribs + purl)
        glaze = []
        for k in range(seg):                                          # glazing band between the ribs (decoration role, green accent)
            a0, a1 = math.pi * k / seg, math.pi * (k + 1) / seg; r_ = R - 0.6
            p = [(r_ * math.cos(a0), y0 + 0.9, zc + r_ * math.sin(a0)), (r_ * math.cos(a1), y0 + 0.9, zc + r_ * math.sin(a1)),
                 (r_ * math.cos(a1), y1 - 0.9, zc + r_ * math.sin(a1)), (r_ * math.cos(a0), y1 - 0.9, zc + r_ * math.sin(a0))]
            glaze += [(p[0], p[1], p[2]), (p[0], p[2], p[3]), (p[0], p[2], p[1]), (p[0], p[3], p[2])]
        out['glazing'] = np.array(glaze)
    else:                                                             # antenna gantry: two posts, a top truss, three small dishes, beacons
        X, zt = 24.0, CROWN_Z0 + 17.0; ym = (y0 + y1) / 2; parts = []
        for sx in (-1, 1):
            parts += [_beam((sx * X, ym - 1.2, CROWN_Z0), (sx * X, ym - 1.2, zt), t), _beam((sx * X, ym + 1.2, CROWN_Z0), (sx * X, ym + 1.2, zt), t)]
        for zz in (zt, zt - 3.0):
            parts += [_beam((-X, ym - 1.2, zz), (X, ym - 1.2, zz), t * 0.8), _beam((-X, ym + 1.2, zz), (X, ym + 1.2, zz), t * 0.8)]
        for k in range(8):                                            # diagonal bracing of the top truss
            xa, xb = -X + 2 * X * k / 8, -X + 2 * X * (k + 1) / 8
            parts.append(_beam((xa, ym - 1.2, zt - 3.0), (xb, ym - 1.2, zt), t * 0.6))
        out['gantry'] = np.vstack(parts)
        out['dishes'] = np.vstack([_disc((dx, ym + 0.2, zt + 4.0), (0, 1.0, 0.35), 3.2, 1.1) for dx in (-14.0, 0.0, 14.0)] +
                                  [_beam((dx, ym, zt), (dx, ym + 0.2, zt + 3.2), 0.6) for dx in (-14.0, 0.0, 14.0)])
        out['beacons'] = np.vstack([_box((sx * X, ym, zt + 1.2), (0.7, 0.7, 0.7)) for sx in (-1, 1)])
    return out


CROWN_ROLES = {'ribs': 'solid', 'glazing': 'decoration', 'gantry': 'solid', 'dishes': 'solid', 'beacons': 'solid'}

# ---------------------------------------------------------------- PENDING (engineering data missing - deliberately no values)
PENDING = [
    {'item': 'sockets', 'what': 'berth-sign board sockets, beacon / docking-light sockets, crown mounts', 'why': 'installed hangar mouth and roof geometry not in any frozen art input (only its protected box)', 'owner': 'Codex'},
    {'item': 'collision', 'what': 'production collision proxies for every piece', 'why': 'StellarEnvironment168 collision: engineering installs reviewed proxies; r4 concept proposals exist for the concept parts only; whole-hull rotation sweep is engineering', 'owner': 'Codex'},
    {'item': 'loadRange', 'what': 'LOD switch / streaming distances per piece', 'why': 'StellarEnvironment168 lod.frozenDistances = false; FLIGHT-01 400 / 1500 / 6000 m buoy ranges stay unchanged', 'owner': 'Codex (GPU, screen coverage)'},
    {'item': 'dockingManoeuvre', 'what': 'arrival direction and the turn into the hangar', 'why': 'MAIN255 / 256 own the continuous approach curve; this scheme only measures clearance to the reserves and the straight approach line', 'owner': 'Codex'},
    {'item': 'materials', 'what': 'final material assignment per piece', 'why': 'MI_AGP006_* reuse proposed; emissive levels need GPU', 'owner': 'Claude after review / Codex GPU'},
    {'item': 'triangleBudgets', 'what': 'LOD0 / LOD1 budgets', 'why': 'prep-p1 proposals (meadow <= 40k / 12k, relay <= 30k / 8k) are unfrozen', 'owner': 'Codex'},
]


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as fh:
        for b in iter(lambda: fh.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def read_obj_groups(path):
    """{group: (n, 3, 3) triangles} from a site-space OBJ with one 'o' group per part (fan triangulation)"""
    V, groups, cur = [], {}, None
    for line in open(path, encoding='utf-8'):
        if line.startswith('v '):
            V.append([float(x) for x in line.split()[1:4]])
        elif line.startswith('o '):
            cur = line[2:].strip(); groups.setdefault(cur, [])
        elif line.startswith('f '):
            idx = [int(t.split('/')[0]) - 1 for t in line.split()[1:]]
            groups[cur] += [(idx[0], idx[j], idx[j + 1]) for j in range(1, len(idx) - 1)]
    V = np.array(V)
    return {g: V[np.array(f)] for g, f in groups.items() if f}


def write_obj(path, named_tris, header):
    with open(path, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write('# %s\n' % header); base = 1
        for name, T in named_tris:
            fh.write('o %s\n' % name)
            for v in T.reshape(-1, 3):
                fh.write('v %.5f %.5f %.5f\n' % tuple(v))
            for k in range(len(T)):
                fh.write('f %d %d %d\n' % (base + 3 * k, base + 3 * k + 1, base + 3 * k + 2))
            base += 3 * len(T)
