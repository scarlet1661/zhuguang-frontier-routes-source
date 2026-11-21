import sys, numpy as np
R = np.load(sys.argv[1]); np.savez(sys.argv[2], V=R['V'], F=R['F'], M=R['M'], UV=R['UV'], N=R['N'], SM=R['SM'], CF=R['BK'])
