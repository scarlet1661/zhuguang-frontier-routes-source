# Extract exact 2D cross-section slices (XY plan and XZ side profile) from original + modified 3D meshes
# for the shared side-section diagram.
import sys, os, json
sys.dont_write_bytecode = True
import numpy as np

DRIFT_SRC = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-WORLD-11-belt-mine-worksite-v1\stopped-drift-depth-p0\source'
sys.path.insert(0, DRIFT_SRC)
import g1_scene as G

WORK = r'C:\Users\A\.gemini\antigravity\brain\e7e31391-1ce7-4dd2-bb89-eba22d6ba060\scratch\opt25\flank_quarry'


def slice_mesh_plane(tris, axis, val):
    """Exact triangle-plane intersection segments for plane coord[axis] == val. Returns list of [(a0,b0),(a1,b1)]."""
    c = tris[:, :, axis] - val
    other = [i for i in range(3) if i != axis]
    segs = []
    # Check triangles straddling val
    mn = c.min(1)
    mx = c.max(1)
    hit = np.flatnonzero((mn <= 0.0) & (mx >= 0.0) & ((mx - mn) > 1e-6))
    for i in hit:
        pts = []
        t = tris[i]
        v = c[i]
        for e0, e1 in ((0, 1), (1, 2), (2, 0)):
            v0, v1 = v[e0], v[e1]
            if (v0 <= 0.0 and v1 > 0.0) or (v1 <= 0.0 and v0 > 0.0):
                alpha = -v0 / (v1 - v0)
                p = t[e0] + alpha * (t[e1] - t[e0])
                pts.append([round(float(p[other[0]]), 2), round(float(p[other[1]]), 2)])
        if len(pts) == 2:
            segs.append(pts)
    return segs


def main():
    S = G.scene()
    C = G.cameras()
    M = np.load(os.path.join(WORK, 'modified_geom.npz'))

    orig_rock = S['foundation574/rock00']
    mod_rock = M['rock_mod']
    bench = M['bench']

    data = {
        # Plan view (XY) slices:
        #   - Upper rim slice at Z = +45 m (shows South overhanging shoulder vs recessed North rim vs original North arch!)
        #   - Bench level slice at Z = -20 m (shows thick natural rock bench footprint!)
        'plan_orig_z45': slice_mesh_plane(orig_rock, 2, 45.0),
        'plan_mod_z45': slice_mesh_plane(mod_rock, 2, 45.0),
        'plan_bench_z_m20': slice_mesh_plane(bench, 2, -20.0),
        'plan_mod_z_m20': slice_mesh_plane(mod_rock, 2, -20.0),

        # Side elevation (XZ) slices:
        #   - Original North cheek at Y = +170 m (shows what used to protrude to X~+335 m!)
        #   - South overhanging shoulder at Y = -140 m (shows intact overhanging rock mass X~+370 m, Z~+200 m!)
        #   - Crown center at Y = -10 m (shows peak Z=+246 m & cave roof overhang!)
        #   - Revised North flank + bench at Y = +125 m (through 009 embedded section & ~50 m thick bench!)
        #   - Revised North outer bench at Y = +175 m (through open sky breach & outer bench!)
        #   - Revised Inner exposed 009 trough at Y = +78 m (shows exposed deck edge over drop-off!)
        'xz_orig_y170': slice_mesh_plane(orig_rock, 1, 170.0),
        'xz_south_y_m140': slice_mesh_plane(mod_rock, 1, -140.0),
        'xz_crown_y_m10': slice_mesh_plane(mod_rock, 1, -10.0),
        'xz_mod_y125': slice_mesh_plane(mod_rock, 1, 125.0),
        'xz_bench_y125': slice_mesh_plane(bench, 1, 125.0),
        'xz_mod_y175': slice_mesh_plane(mod_rock, 1, 175.0),
        'xz_bench_y175': slice_mesh_plane(bench, 1, 175.0),
        'xz_trough_y78': slice_mesh_plane(mod_rock, 1, 78.0),

        # Key structures (exact bounds)
        'boxes': {
            '009_deckN': {'x': [-102.0, 139.0], 'y': [60.0, 139.0], 'z': [-4.2, -2.0]},
            '009_exposed': {'x': [120.0, 139.5], 'y': [60.0, 94.5], 'z': [-11.5, -1.3]},
            '009_embedded': {'x': [-102.0, 139.0], 'y': [94.5, 139.0], 'z': [-4.2, -2.0]},
            '008_deckS': {'x': [-137.0, 115.0], 'y': [-139.0, -60.0], 'z': [-4.2, -2.0]},
            'berth': {'x': [-70.0, 70.0], 'y': [-60.0, 60.0], 'z': [-1.6, -1.6]},
            '000_gantry': {'x': [-45.0, 45.0], 'y': [60.3, 82.0], 'z': [-2.1, 39.0]},
            '002_crusher': {'x': [-27.6, 27.6], 'y': [105.4, 130.0], 'z': [-2.1, 35.0]},
            'reuse01': {'x': [29.8, 137.2], 'y': [83.0, 136.6], 'z': [0.4, 18.6]},
            '019_boulder': {'x': [154.2, 176.7], 'y': [125.0, 144.5], 'z': [-5.6, 10.7]},
            '010_012_bins': {'x': [29.9, 110.1], 'y': [-100.1, -79.9], 'z': [-2.1, 29.4]},
            'reuse02_crane': {'x': [-134.4, 11.1], 'y': [-136.4, -69.1], 'z': [-2.4, 50.4]},
        },
        'cameras': {
            nm: {'eye': C[nm]['eye'].round(2).tolist(), 'fwd': C[nm]['basis'][0].round(4).tolist()}
            for nm in ('approach-far', 'approach-near')
        },
    }

    out_json = os.path.join(WORK, 'section_data.json')
    json.dump(data, open(out_json, 'w', encoding='utf-8'))
    print('Saved section_data.json; counts:', {k: len(v) for k, v in data.items() if isinstance(v, list)})


if __name__ == '__main__':
    main()
