# ART-SHIP-C03 MAIN517 backup (Claude): helm_stair illuminance on the stair tread centres for the installed aim and the 35 deg forward tilt (analytic, no occlusion). Usage: python p23_stair.py > stair.json
import math, json
# stair treads (layout stair: x 460..660, 7 steps, rise 18.57, tread 28.57, y -60..60), tread centre points facing up; helm_stair at (600,0,348.64), 6 cd, range 500, inner 50 outer 78
pos = (600.0, 0.0, 348.64)
def E(P, d):
    v = [pos[i] - P[i] for i in range(3)]; dc = math.sqrt(sum(x * x for x in v)); l = [x / dc for x in v]; cosi = l[2]
    c = -(l[0] * d[0] + l[1] * d[1] + l[2] * d[2]); co, ci = math.cos(math.radians(78)), math.cos(math.radians(50)); cone = min(1, max(0, (c - co) / (ci - co))) ** 2
    win = max(0, 1 - (dc / 500) ** 4) ** 2; return 6.0 / ((dc / 100) ** 2) * win * cosi * cone
out = {}
for name, d in (('down', (0, 0, -1)), ('tilt35fwd', (0.5736, 0, -0.8192))):
    tre = []
    for k in range(7):
        x = 460 + 28.57 * (k + 0.5); z = -30 + 18.57 * (k + 1); tre.append(round(E((x, 0, z), d), 3))
    out[name] = {'treadLux': tre, 'mean': round(sum(tre) / 7, 3), 'flightDeckAt(800,0,100)': round(E((800, 0, 100), d), 3)}
print(json.dumps(out))
