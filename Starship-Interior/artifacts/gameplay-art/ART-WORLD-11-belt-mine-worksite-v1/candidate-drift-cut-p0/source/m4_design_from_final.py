import sys, os
sys.dont_write_bytecode = True
import numpy as np
H = sys.argv[1]; z = np.load(os.path.join(H, 'm', 'final_site.npz'))
tags = np.array([('N:' if p == 0 else 'B:') + ('cut' if s == 1 else 'mass') for p, s in zip(z['part'], z['slot'])])
np.savez(os.path.join(H, 'design.npz'), T=z['T'], tags=tags); print('design.npz from final mesh', len(tags))
