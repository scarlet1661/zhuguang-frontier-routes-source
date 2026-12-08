import numpy as np, sys, os
D = np.load(sys.argv[1]); part = D['part'].astype(str); n = D['n']; off = np.r_[0, np.cumsum(n)]; keep = part != 'SM_TL26_DemoCore'
os.makedirs(os.path.dirname(sys.argv[2]), exist_ok=True)
np.savez_compressed(sys.argv[2], n=n[keep], pts=np.concatenate([D['pts'][off[f]:off[f + 1]] for f in np.flatnonzero(keep)]), part=D['part'][keep], piece=D['piece'][keep], zone=D['zone'][keep], isNew=np.zeros(keep.sum(), bool))
print('dropped core faces', int((~keep).sum()), 'kept', int(keep.sum()))
