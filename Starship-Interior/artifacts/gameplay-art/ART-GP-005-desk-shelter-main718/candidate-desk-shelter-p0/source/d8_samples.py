# Qinghe service desk (Claude): real-frame colour samples for the composite shading (desk faces by orientation, yellow / teal references on the
# pad) and where the floor standing marker sits along the desk's -X axis.
import sys, os, json
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); P = json.load(open(os.path.join(HERE, 'pose.json')))
IMG = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Unreal-Lab\Automation\Evidence\Mechanisms718\normal-r1\shipping\720\c03-surface-arrival.png'
im = np.asarray(Image.open(IMG).convert('RGB'), float)
def patch(x0, y0, x1, y1): q = im[y0:y1, x0:x1].reshape(-1, 3); return q.mean(0).round(1).tolist()
S = dict(deskTop=patch(275, 367, 287, 371), deskBackPlusX=patch(268, 380, 278, 412), deskSideMinusY=patch(285, 380, 294, 412),
         floorNearDesk=patch(240, 400, 262, 430), padYellowLine=patch(250, 352, 262, 356), tealMarker=patch(340, 397, 346, 400), tealDeskEdge=patch(296, 380, 299, 405))
print(json.dumps(S))
F = 640 / np.tan(np.radians(26)); yaw, pitch = np.radians(P['yawDeg']), np.radians(P['pitchDeg']); cam = np.array(P['cameraDeskCm'])
f = np.array([np.cos(pitch) * np.cos(yaw), np.cos(pitch) * np.sin(yaw), np.sin(pitch)]); r = np.array([-np.sin(yaw), np.cos(yaw), 0.0]); u = np.cross(f, r); u = u if u[2] > 0 else -u
def proj(X): c = np.asarray(X) - cam; z = c @ f; return np.array([640 + F * (c @ r) / z, 360 - F * (c @ u) / z])
for x in (-100, -150, -200, -250, -300): print('floor x', x, proj([x, 0, 0]).round(1))
json.dump(S, open(os.path.join(HERE, 'samples.json'), 'w'), indent=1)
