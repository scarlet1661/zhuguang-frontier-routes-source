# ART-WORLD-13 candidate-rockmain-p1 (Claude, MAIN583): CPU-preview aid only (nothing here is delivered). Cycles samples images without mip selection, so the 3 m photo detail
# would alias into a regular weave at the approach distance where the game uses a tiny mip. This writes box-reduced copies of the three MAIN578 photo maps (read from the frozen
# package, never modified) at 4..512 px into a scratch directory; m9_render.py swaps them in per object. Same reduction as MAIN578 r8_mips.py / MAIN579 c9_mips.py.
# Usage: python m9_mips.py <MAIN578 package textures dir> <scratch out dir>
import sys, os
import numpy as np
from PIL import Image
SRC, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
s2l = lambda c: np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4); l2s = lambda c: np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(np.clip(c, 0, None), 1 / 2.4) - 0.055)
for name in ('T_W14_RockPhoto_BC', 'T_W14_RockPhoto_N', 'T_W14_RockPhoto_ORM'):
    a = np.asarray(Image.open(os.path.join(SRC, name + '.png')).convert('RGB')).astype(np.float64) / 255; n = a.shape[0]
    if name.endswith('_BC'): a = s2l(a)
    for size in (4, 8, 16, 32, 64, 128, 256, 512):
        k = n // size; b = a.reshape(size, k, size, k, 3).mean((1, 3))
        if name.endswith('_BC'): b = l2s(b)
        if name.endswith('_N'): v = b * 2 - 1; v /= np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-6); b = v * 0.5 + 0.5
        Image.fromarray(np.round(np.clip(b, 0, 1) * 255).astype(np.uint8), 'RGB').save(os.path.join(OUT, '%s_mip%d.png' % (name, size)))
print('M9_MIPS', OUT)
