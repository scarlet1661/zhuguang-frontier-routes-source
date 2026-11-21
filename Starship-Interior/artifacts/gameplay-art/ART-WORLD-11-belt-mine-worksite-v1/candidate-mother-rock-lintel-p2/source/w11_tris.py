import sys, numpy as np
R = np.load(sys.argv[1]); np.savez(sys.argv[2], T=R['V'][R['F']])
