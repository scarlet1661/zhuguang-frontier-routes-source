# Analyze belt_mine scene geometry, bounds, and visibility in approach-far and approach-near.
import sys, os, json
sys.dont_write_bytecode = True
import numpy as np

DRIFT_SRC = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-WORLD-11-belt-mine-worksite-v1\stopped-drift-depth-p0\source'
sys.path.insert(0, DRIFT_SRC)
import g1_scene as G

WORK = r'C:\Users\A\.gemini\antigravity\brain\e7e31391-1ce7-4dd2-bb89-eba22d6ba060\scratch\opt25\flank_quarry'
os.makedirs(WORK, exist_ok=True)


def main():
    S = G.scene()
    C = G.cameras()
    print('=== CAMERAS ===')
    for nm, cam in C.items():
        print(nm, 'eye(m):', cam['eye'].round(2), 'fwd:', cam['basis'][0].round(4),
              'right:', cam['basis'][1].round(4), 'up:', cam['basis'][2].round(4), 'fov:', cam['fov'])

    print('\n=== SCENE PARTS (site metres) ===')
    parts_info = {}
    for k in sorted(S.keys()):
        T = S[k]
        mn = T.reshape(-1, 3).min(0)
        mx = T.reshape(-1, 3).max(0)
        parts_info[k] = {'tris': int(len(T)), 'min': mn.round(2).tolist(), 'max': mx.round(2).tolist()}
        print(f'{k:30s} tris={len(T):6d}  X=[{mn[0]:7.1f}, {mx[0]:7.1f}]  Y=[{mn[1]:7.1f}, {mx[1]:7.1f}]  Z=[{mn[2]:7.1f}, {mx[2]:7.1f}]')

    # Inspect foundation574/rock00 slices at X, Y, Z to understand the exact shape of the asteroid & cave mouth
    rock = S['foundation574/rock00']
    V = rock.reshape(-1, 3)
    print('\n=== ROCK00 FRONT MOUTH PROFILE (X > 50 m) ===')
    for y_lo in range(-260, 261, 40):
        m = (V[:, 1] >= y_lo) & (V[:, 1] < y_lo + 40)
        if m.any():
            sub = V[m]
            print(f'Y=[{y_lo:4d},{y_lo+40:4d}]  X=[{sub[:,0].min():6.1f},{sub[:,0].max():6.1f}]  Z=[{sub[:,2].min():6.1f},{sub[:,2].max():6.1f}]')

    # Rasterize both cameras and report screen bounding boxes of every part!
    names = sorted(S.keys())
    objs = [S[k] for k in names]
    vis_report = {}
    for nm in ('approach-far', 'approach-near'):
        cam = C[nm]
        depth, oid, tri = G.raster(cam, objs, ss=1)
        np.savez_compressed(os.path.join(WORK, f'buf_{nm}.npz'), depth=depth, oid=oid, tri=tri, names=np.array(json.dumps(names)))
        print(f'\n=== VISIBILITY IN {nm} (1280x720) ===')
        vis_report[nm] = {}
        for idx, k in enumerate(names):
            ys, xs = np.nonzero(oid == idx)
            if len(xs) == 0:
                continue
            vis_report[nm][k] = {
                'px': int(len(xs)),
                'x': [int(xs.min()), int(xs.max())],
                'y': [int(ys.min()), int(ys.max())],
            }
            print(f'  {k:30s} px={len(xs):7d}  x=[{xs.min():4d},{xs.max():4d}]  y=[{ys.min():4d},{ys.max():4d}]')

        # Also check rock00 outer silhouette & cave mouth edges on left (+Y) vs right (-Y)
        rk = names.index('foundation574/rock00')
        # Compute 3D world coords for every rock00 pixel
        F = 640 / np.tan(np.radians(cam['fov'] / 2))
        E, Bm = cam['eye'], cam['basis']
        yy, xx = np.mgrid[0:720, 0:1280]
        d = Bm[0][None, None] + Bm[1][None, None] * ((xx + 0.5 - 640) / F)[..., None] - Bm[2][None, None] * ((yy + 0.5 - 360) / F)[..., None]
        d /= np.linalg.norm(d, axis=-1, keepdims=True)
        P = E + d * (np.where(oid >= 0, depth, 0.0) / (d @ Bm[0]))[..., None]

        # Check left (+Y) vs right (-Y) pixels of rock00
        m_left = (oid == rk) & (P[..., 1] > 40)
        m_right = (oid == rk) & (P[..., 1] < -40)
        print(f'  rock00 LEFT (+Y>40):  px={int(m_left.sum()):7d}  x=[{int(np.nonzero(m_left)[1].min())},{int(np.nonzero(m_left)[1].max())}]  y=[{int(np.nonzero(m_left)[0].min())},{int(np.nonzero(m_left)[0].max())}]')
        print(f'  rock00 RIGHT (-Y<-40): px={int(m_right.sum()):7d}  x=[{int(np.nonzero(m_right)[1].min())},{int(np.nonzero(m_right)[1].max())}]  y=[{int(np.nonzero(m_right)[0].min())},{int(np.nonzero(m_right)[0].max())}]')

        # Check apron/pad pieces (any piece with pad/deck/floor/apron/00 in name)
        for k in names:
            if any(w in k.lower() for w in ('pad', 'apron', 'deck', 'berth', '001', '002', '003', '004', '005', '006', '007', '008', '009', '010')):
                idx = names.index(k)
                m = oid == idx
                if m.any():
                    pts = P[m]
                    ys, xs = np.nonzero(m)
                    print(f'  [STRUCT] {k:24s} px={int(m.sum()):6d} x=[{int(xs.min()):4d},{int(xs.max()):4d}] y=[{int(ys.min()):4d},{int(ys.max()):4d}]  Y_m=[{pts[:,1].min():6.1f},{pts[:,1].max():6.1f}] Z_m=[{pts[:,2].min():5.1f},{pts[:,2].max():5.1f}]')

    json.dump({'parts': parts_info, 'visibility': vis_report},
              open(os.path.join(WORK, 'scene_analysis.json'), 'w', encoding='utf-8'), indent=2)


if __name__ == '__main__':
    main()
