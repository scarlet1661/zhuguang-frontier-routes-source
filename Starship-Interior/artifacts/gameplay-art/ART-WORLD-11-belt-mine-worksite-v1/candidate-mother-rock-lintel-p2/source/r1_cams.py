# 砾环 whole mother rock (Claude): the engineering review cameras (DriftCut719/whole-motherrock/whole-rock-review-cameras.json) in site metres,
# plus the scene loader (drift scene.npz: installed belt_mine rows, Foreground660 rock, north wall). basis rows = forward, right, up (UE left-handed).
import os, sys, json
import numpy as np
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'whole')); import w1_scene as G
EV = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Unreal-Lab\Automation\Evidence\DriftCut719\whole-motherrock'
CAMS = {
    'approach-near': dict(eye=(73424.705, -607.231, 716.554), rot=(-9.090279, 172.913969, 0.0), root=(0.853928, 1.134748, 0.008456), image=EV + r'\single-component\shipping720\approach-near.png'),
    'rear-full': dict(eye=(-118000.0, 60500.0, -63000.0), rot=(25.897549, -27.591960, 0.0), root=(0.0, 0.0, 0.0), image=EV + r'\exterior-reference\rear-full\720\rear-underside.png'),
    'shoulder': dict(eye=(92000.0, -83000.0, 59000.0), rot=(-25.019383, 138.720273, 0.0), root=(0.0, 0.0, 0.0), image=EV + r'\exterior-reference\720\approach-shoulder.png'),
}
def cameras():
    out = {}
    for k, c in CAMS.items():
        B = G.ue_basis(*c['rot']) @ G.ue_basis(*c['root']).T
        out[k] = dict(eye=np.array(c['eye']) / 100.0, basis=B, fov=52.0, image=c['image'])
    return out
scene = G.scene; raster = G.raster; loadfbx = G.loadfbx; K = G.K
