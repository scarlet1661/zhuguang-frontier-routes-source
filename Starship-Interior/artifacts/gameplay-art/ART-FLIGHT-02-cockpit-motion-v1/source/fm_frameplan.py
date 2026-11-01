# ART-FLIGHT-02 (Claude, MAIN289 follow-up): what one objects-pass frame depends on, as data. fm_chase_bl.py places the scene from this plan
# and stores its fingerprint in the frame file, so a later run reuses a frame only when every input is unchanged: scene assets (SHA-256 of
# the K-01 npz, the relay .blend, the buoy FBX - each only when that object is drawn), view, camera pose / FOV / size / border, ship pose,
# stowed parts and finishes, light, station and buoy placement, samples, and the render recipe of the view (RECIPE: bump it when the
# Blender code of that view changes what it draws). A changed input of one view never touches another view's frames. Pure numpy (Blender).
import os, json, math, hashlib
import numpy as np

RECIPE = {'chase': 'chase/2', 'cockpit': 'cockpit/2', 'chase-lane': 'lane/2', 'cockpit-lane': 'lane/2'}
LOCAL = ('local_turn', 'local_arrive', 'dock_align', 'dock_final', 'manual_brake', 'stopped', 'dock_resume', 'docked')


def asset_paths(root):
    ga = os.path.join(root, 'Starship-Interior', 'artifacts', 'gameplay-art')
    return {'ship': os.path.join(ga, 'ART-WORLD-01-system-foundation-v1', 'work-p1', 'data', 'ship-current-B.npz'),
            'relay': os.path.join(root, 'Starship-Interior', 'artifacts', 'stellar-concepts-main165-r4', 'work', 'stations', 'station_relay.blend'),
            'buoy': os.path.join(ga, 'ART-FLIGHT-01-flight-visuals-v1', 'staging-p1', 'fbx', 'SM_MK_NavBuoy_LOD0.fbx'),
            'layout': os.path.join(ga, 'ART-WORLD-01-system-foundation-v1', 'staging-p0', 'data', 'system-layout.json')}


def asset_shas(root):
    return {k: hashlib.sha256(open(p, 'rb').read()).hexdigest() for k, p in asset_paths(root).items()}


def window_box(work):
    """cockpit render border (Blender fractions) = the window mask bounding box + 2 px"""
    wm = np.load(os.path.join(work, 'overlay', 'window_mask.npy')) > 0.01; ys, xs = np.nonzero(wm); H, W = wm.shape
    return [max(0., (xs.min() - 2) / W), min(1., (xs.max() + 3) / W), max(0., 1. - (ys.max() + 3) / H), min(1., 1. - (ys.min() - 2) / H)]


def _r(v, nd):
    return [round(float(x), nd) for x in np.asarray(v, float).reshape(-1)]


class Planner:
    def __init__(self, P, TR, CA, root, work, lane_points):
        self.P, self.TR, self.CA = P, TR, CA; self.DF = {k: np.array(v) for k, v in TR['destinationFrame'].items()}
        lay = json.load(open(asset_paths(root)['layout'], encoding='utf-8')); self.star = np.array(lay['proposed']['star']['centerMetres'])
        self.assets = asset_shas(root); self.box = window_box(work); self.lane = lane_points
        self.installed = [np.array(b['position']) for b in TR['buoys']]

    def plan(self, view, k):
        P, CH, fr = self.P, self.P['chase'], self.TR['frames'][k]; base, lane = view.split('-')[0], view.endswith('-lane'); LN = P['proposal']['approachLane']
        anchor = np.array(fr['ship']['position']); f = np.array(fr['ship']['forward']); u = np.array(fr['ship']['up'])
        if base == 'chase':
            c = self.CA[str(k)]; eye, cf, cu = np.array(c['eye']), np.array(c['forward']), np.array(c['up']); fov, W, H = CH['fovDeg'], CH['width'], CH['height']
        else:
            eye, cf, cu = np.array(fr['eye']), f, u; fov, W, H = P['camera']['hfovDeg'], P['camera']['width'], P['camera']['height']
        cr = np.cross(cf, cu); tx = math.tan(math.radians(fov / 2)); ty = tx * H / W

        def in_view(p, rad):
            d = p - eye; z = d @ cf
            return bool(z > 0 and abs(d @ cr) <= z * tx + rad and abs(d @ cu) <= z * ty + rad)
        st_drawn = (not lane) and bool(np.linalg.norm(self.DF['origin'] - anchor) <= P['current']['stationDrawnWithinM'])
        near = (LN['meshWithinLocalM'] if fr['phase'] in LOCAL else LN['meshWithinM']) if lane else 1500.0
        pts = self.lane if lane else self.installed
        buoys = [i for i, p in enumerate(pts) if np.linalg.norm(p - anchor) <= near]
        seen = (st_drawn and in_view(self.DF['origin'], P['current']['stationRadiusM'])) or any(in_view(pts[i], 5.0) for i in buoys)
        ship = base == 'chase'                                                        # drawn (base) or holdout (lane); hidden in the cockpit
        sd = self.star - anchor; sd /= np.linalg.norm(sd)
        spec = {'recipe': RECIPE[view], 'view': view, 'camera': {'eyeRelM': _r(eye - anchor, 4), 'forward': _r(cf, 7), 'up': _r(cu, 7), 'fovDeg': fov, 'size': [W, H],
                                                                 'border': _r(self.box, 6) if base == 'cockpit' else None},
                'render': {'samples': CH.get('samples', 24), 'denoise': True, 'clipStartM': 0.5, 'film': 'transparent', 'look': 'Standard'},
                'light': {'sunDir': _r(sd, 7), 'sunStrength': CH['sunStrength'], 'ambientLinear': CH['ambientLinear']},
                'ship': {'pose': [_r(f, 7), _r(u, 7)], 'finishes': CH['finishes'], 'stowed': CH['hiddenShipCategories'], 'holdout': lane, 'asset': self.assets['ship']} if ship else None,
                'station': {'relM': _r(self.DF['origin'] - anchor, 4), 'axes': [_r(self.DF[a], 9) for a in ('right', 'back', 'up')], 'asset': self.assets['relay']} if st_drawn else None,
                'buoys': {'set': 'lane' if lane else 'installed', 'drawn': [[i] + _r(pts[i] - anchor, 4) for i in buoys], 'axes': [_r(self.DF[a], 9) for a in ('right', 'back', 'up')],
                          'asset': self.assets['buoy']} if buoys else None,
                'needed': bool(base == 'chase' and not lane) or seen}
        return spec


def fingerprint(spec):
    return hashlib.sha256(json.dumps(spec, sort_keys=True, separators=(',', ':'), ensure_ascii=True).encode()).hexdigest()


def stored_fingerprint(path):
    """fingerprint stored in a frame file; None if the file is missing, unreadable (an interrupted write) or a legacy frame without one"""
    try:
        with np.load(path) as z:
            if 'rgba' not in z.files or 'depth' not in z.files or 'fingerprint' not in z.files:
                return None
            return str(z['fingerprint'])
    except Exception:
        return None
