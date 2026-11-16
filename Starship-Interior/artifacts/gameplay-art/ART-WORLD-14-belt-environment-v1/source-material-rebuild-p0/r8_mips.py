# ART-WORLD-14 candidate-material-rebuild-p0 (Claude, MAIN578): CPU-preview aid only (not delivered textures). Cycles samples images without mip selection, so the photo-detail
# maps would alias into a regular weave at the approach distance where the game would use a tiny mip. This writes box-reduced copies of the three detail maps at 4..512 px
# (BaseColor averaged in linear light and re-encoded to sRGB; N renormalised; ORM linear) into <build>/preview_mips; r8_render.py swaps them in per view.
# Usage: python r8_mips.py <build dir>
import sys, os
import numpy as np
from PIL import Image
BD = sys.argv[1]; OUT = os.path.join(BD, 'preview_mips'); os.makedirs(OUT, exist_ok=True)
s2l = lambda c: np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4); l2s = lambda c: np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(np.clip(c, 0, None), 1 / 2.4) - 0.055)
for name in ('T_W14_RockPhoto_BC', 'T_W14_RockPhoto_N', 'T_W14_RockPhoto_ORM'):
    a = np.asarray(Image.open(os.path.join(BD, 'textures', name + '.png')).convert('RGB')).astype(np.float64) / 255; n = a.shape[0]
    if name.endswith('_BC'): a = s2l(a)
    for size in (4, 8, 16, 32, 64, 128, 256, 512):
        k = n // size; b = a.reshape(size, k, size, k, 3).mean((1, 3))
        if name.endswith('_BC'): b = l2s(b)
        if name.endswith('_N'): v = b * 2 - 1; v /= np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-6); b = v * 0.5 + 0.5
        Image.fromarray(np.round(np.clip(b, 0, 1) * 255).astype(np.uint8), 'RGB').save(os.path.join(OUT, '%s_mip%d.png' % (name, size)))
print('R8_MIPS', OUT)
