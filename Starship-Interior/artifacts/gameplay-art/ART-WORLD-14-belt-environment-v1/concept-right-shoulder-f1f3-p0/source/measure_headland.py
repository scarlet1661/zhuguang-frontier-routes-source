# Measure exact outer contour (min Y, max X) of rock00 on the upper-right headland (Z in [20..190])
import sys, os
sys.dont_write_bytecode = True
import numpy as np

DRIFT_SRC = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-WORLD-11-belt-mine-worksite-v1\stopped-drift-depth-p0\source'
sys.path.insert(0, DRIFT_SRC)
import g1_scene as G

S = G.scene()
C = G.cameras()
rock = S['foundation574/rock00']
V = rock.reshape(-1, 3)

print('=== ROCK00 RIGHT HEADLAND CONTOUR BY Z (X > 100, Y < -90) ===')
for z0 in range(180, 10, -15):
    m = (V[:, 0] > 100) & (V[:, 1] < -90) & (np.abs(V[:, 2] - z0) < 10)
    if m.any():
        sub = V[m]
        # Outer-most point (min Y) and front-most point (max X)
        i_out = np.argmin(sub[:, 1])
        i_frt = np.argmax(sub[:, 0])
        print(f'  Z={z0:3d}: Y=[{sub[:,1].min():6.1f}..{sub[:,1].max():6.1f}]  X=[{sub[:,0].min():5.1f}..{sub[:,0].max():5.1f}]  outerPt={sub[i_out].round(1).tolist()}  frontPt={sub[i_frt].round(1).tolist()}')

print('\n=== HORIZONTAL SLICE Z=100 (F2 LEVEL) FRONT PROFILE BY Y ===')
for y0 in range(-280, -90, 15):
    m = (np.abs(V[:, 2] - 100) < 10) & (np.abs(V[:, 1] - y0) < 10) & (V[:, 0] > 0)
    if m.any():
        print(f'  Y={y0:4d}: X_max={V[m, 0].max():6.1f}  X_min={V[m, 0].min():6.1f}')
