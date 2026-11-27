# TL26-BATCH-05 option study (Claude): mean sRGB of named regions in frames, to fit the dark rig to the client frames. Usage: python o1_stats.py <tools|locker> <png> [<png> ...]
import sys
import numpy as np
from PIL import Image
REG = {'tools': {'box_face': (615, 320, 700, 640), 'wall_behind': (735, 300, 835, 600), 'wall_left': (60, 250, 200, 550), 'door_panel': (900, 200, 1150, 600), 'floor_in': (300, 660, 520, 710), 'ramp_deck': (340, 520, 520, 600), 'hull_out': (480, 120, 545, 300)},
       'locker': {'locker_face': (540, 100, 680, 600), 'wall_left': (120, 100, 440, 600), 'jamb': (760, 200, 830, 600), 'deck_out': (950, 300, 1200, 480)}}[sys.argv[1]]
for p in sys.argv[2:]:
    a = np.asarray(Image.open(p).convert('RGB'), float); print(p.replace('\\', '/').split('/')[-1])
    for k, (x0, y0, x1, y1) in REG.items(): m = a[y0:y1, x0:x1].reshape(-1, 3).mean(0); print('   %-12s %5.1f %5.1f %5.1f   lum %5.1f' % (k, m[0], m[1], m[2], 0.2126 * m[0] + 0.7152 * m[1] + 0.0722 * m[2]))
