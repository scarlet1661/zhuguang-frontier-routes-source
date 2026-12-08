# Inspect the 3D geometry & 2D projection of the upper-right shoulder (F1-F3) in SM_MineRock_Foreground.fbx
import sys, os, json
sys.dont_write_bytecode = True
import numpy as np

DRIFT_SRC = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-WORLD-11-belt-mine-worksite-v1\stopped-drift-depth-p0\source'
sys.path.insert(0, DRIFT_SRC)
import g1_scene as G

WORK = r'C:\Users\A\.gemini\antigravity\brain\e7e31391-1ce7-4dd2-bb89-eba22d6ba060\scratch\opt25\right_shoulder'
os.makedirs(WORK, exist_ok=True)


def main():
    S = G.scene()
    C = G.cameras()
    rock = S['foundation574/rock00']  # (14336, 3, 3)

    # Check exact screen projection in approach-far and approach-near of the right shoulder region
    # Right shoulder in approach-far: roughly x in [770..920], y in [95..245]
    cam_far = C['approach-far']
    cam_near = C['approach-near']

    # Rasterize rock00 in approach-far
    depth_f, oid_f, tri_f = G.raster(cam_far, [rock], ss=1)
    F = 640 / np.tan(np.radians(cam_far['fov'] / 2))
    E, Bm = cam_far['eye'], cam_far['basis']
    yy, xx = np.mgrid[0:720, 0:1280]
    d = Bm[0][None, None] + Bm[1][None, None] * ((xx + 0.5 - 640) / F)[..., None] - Bm[2][None, None] * ((yy + 0.5 - 360) / F)[..., None]
    d /= np.linalg.norm(d, axis=-1, keepdims=True)
    P = E + d * (np.where(oid_f >= 0, depth_f, 0.0) / (d @ Bm[0]))[..., None]

    # Sample horizontal scanlines across the right shoulder (y = 120, 145[F1], 162[F2], 178[F3], 200, 225)
    print('=== RIGHT SHOULDER SCANLINES IN approach-far (x=770..920) ===')
    for y in (120, 145, 162, 178, 200, 225):
        xs = np.nonzero((oid_f[y] == 0) & (np.arange(1280) >= 760))[0]
        if len(xs) == 0:
            continue
        pts_str = []
        for x in range(int(xs.min()), int(xs.max()) + 1, 20):
            if oid_f[y, x] == 0:
                p = P[y, x]
                pts_str.append(f'x={x}:({p[0]:.0f},{p[1]:.0f},{p[2]:.0f})')
        print(f'  y={y:3d} x=[{xs.min()}..{xs.max()}]: ' + '  '.join(pts_str))

    # Check where pixels in the F1-F3 right shoulder zone (x in [785..916], y in [105..235]) project in approach-near!
    m_zone = (oid_f == 0) & (xx >= 785) & (xx <= 916) & (yy >= 105) & (yy <= 235)
    pts_zone = P[m_zone]
    print(f'\nRight shoulder zone (x=785..916, y=105..235): {len(pts_zone)} px')
    print('  3D bounds X:', pts_zone[:, 0].min().round(1), '..', pts_zone[:, 0].max().round(1))
    print('  3D bounds Y:', pts_zone[:, 1].min().round(1), '..', pts_zone[:, 1].max().round(1))
    print('  3D bounds Z:', pts_zone[:, 2].min().round(1), '..', pts_zone[:, 2].max().round(1))

    xy_near, dep_near = G.proj(cam_near, pts_zone)
    in_near = (dep_near > 0) & (xy_near[:, 0] >= 0) & (xy_near[:, 0] < 1280) & (xy_near[:, 1] >= 0) & (xy_near[:, 1] < 720)
    print(f'  In approach-near: inside_px={int(in_near.sum())} / {len(pts_zone)}')
    if in_near.any():
        in_pts = pts_zone[in_near]
        print('    3D bounds of part visible in near:',
              'X=', in_pts[:, 0].min().round(1), '..', in_pts[:, 0].max().round(1),
              'Y=', in_pts[:, 1].min().round(1), '..', in_pts[:, 1].max().round(1),
              'Z=', in_pts[:, 2].min().round(1), '..', in_pts[:, 2].max().round(1))
        print('    near px bounds x=', xy_near[in_near, 0].min().round(1), '..', xy_near[in_near, 0].max().round(1),
              'y=', xy_near[in_near, 1].min().round(1), '..', xy_near[in_near, 1].max().round(1))

    # Specifically check the upper zone Z >= +30 m (y <= 215) in approach-near!
    m_up = m_zone & (P[..., 2] >= 30.0)
    pts_up = P[m_up]
    xy_n_up, dep_n_up = G.proj(cam_near, pts_up)
    in_n_up = (dep_n_up > 0) & (xy_n_up[:, 0] >= 0) & (xy_n_up[:, 0] < 1280) & (xy_n_up[:, 1] >= 0) & (xy_n_up[:, 1] < 720)
    print(f'  Upper zone (Z >= +30 m): {len(pts_up)} px -> inside approach-near: {int(in_n_up.sum())} px')
    if (~in_n_up).all():
        print('    near px min_x:', xy_n_up[:, 0].min().round(1), 'max_y:', xy_n_up[:, 1].max().round(1))
    else:
        print('    near visible part Z min/max:', pts_up[in_n_up, 2].min().round(1), pts_up[in_n_up, 2].max().round(1),
              'Y min/max:', pts_up[in_n_up, 1].min().round(1), pts_up[in_n_up, 1].max().round(1),
              'X min/max:', pts_up[in_n_up, 0].min().round(1), pts_up[in_n_up, 0].max().round(1))


if __name__ == '__main__':
    main()
