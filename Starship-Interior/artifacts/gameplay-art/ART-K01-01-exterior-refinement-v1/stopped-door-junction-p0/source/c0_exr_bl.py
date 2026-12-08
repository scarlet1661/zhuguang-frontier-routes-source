import bpy, sys, numpy as np
A = sys.argv[sys.argv.index('--') + 1:]
for p in A[0].split(';'):
    im = bpy.data.images.load(p); w, h = im.size; a = np.array(im.pixels[:], np.float32).reshape(h, w, 4)[::-1, :, :3]; np.save(p[:-4] + '.npy', a); print('EXR', p, w, h, float(a.max()))
