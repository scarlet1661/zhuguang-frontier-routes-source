# ART-SHIP-TL26 (Claude): swatch atlas for the one private surface material. 256 x 256, 8 x 8 cells of 32 px, one flat cell per zone:
# T_TL26_Swatch_BC (sRGB), T_TL26_Swatch_ORM (R AO 255, G roughness, B metallic), T_TL26_Swatch_N (flat). swatches.json gives the UV centre of every zone.
# Usage: python tl_tex.py <work dir>
import sys, os, json
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image
WORK = sys.argv[1]; os.makedirs(os.path.join(WORK, 'textures'), exist_ok=True)
Z = {  # zone: (sRGB 0..1, roughness, metallic, where)
 'enamel': ((0.40, 0.45, 0.41), 0.55, 0.0, 'grey-green ceramic enamel on the pressure shells'), 'enamel_dark': ((0.27, 0.31, 0.29), 0.60, 0.0, 'drive section panels'),
 'ceramic': ((0.66, 0.64, 0.58), 0.50, 0.0, 'warm light shell panels'), 'graphite': ((0.13, 0.14, 0.15), 0.60, 0.2, 'structure, beams, struts'),
 'alloy': ((0.60, 0.61, 0.60), 0.40, 0.9, 'satin alloy: caps, bench tops, covers'), 'ring': ((0.70, 0.70, 0.68), 0.35, 0.9, 'end rings at the isolatable boundaries'),
 'gasket': ((0.05, 0.055, 0.06), 0.85, 0.0, 'seal grooves, reveals'), 'engine': ((0.23, 0.23, 0.24), 0.45, 1.0, 'nozzles'), 'engine_dark': ((0.04, 0.04, 0.045), 0.70, 0.6, 'nozzle bores'),
 'liner': ((0.70, 0.69, 0.65), 0.70, 0.0, 'crew hull lining'), 'liner_tech': ((0.42, 0.44, 0.45), 0.70, 0.0, 'machinery lining'), 'liner_lab': ((0.84, 0.85, 0.84), 0.60, 0.0, 'clean side: analysis lab'),
 'liner_prep': ((0.62, 0.72, 0.70), 0.60, 0.0, 'sample side: prep room'), 'deck': ((0.20, 0.21, 0.22), 0.85, 0.0, 'floors, ramp tread'), 'bulkhead': ((0.52, 0.54, 0.54), 0.65, 0.0, 'bulkheads, partitions'),
 'door': ((0.36, 0.40, 0.42), 0.50, 0.3, 'door leaves'), 'console': ((0.10, 0.11, 0.12), 0.50, 0.0, 'consoles, instruments'), 'screen': ((0.04, 0.10, 0.14), 0.20, 0.0, 'screen faces (not emissive)'),
 'seat': ((0.15, 0.17, 0.20), 0.90, 0.0, 'seats'), 'bunk': ((0.47, 0.43, 0.38), 0.95, 0.0, 'bunks'), 'accent': ((0.84, 0.42, 0.10), 0.50, 0.0, 'everything the sample touches: port, hatch, tray, cleats'),
 'grating': ((0.30, 0.31, 0.32), 0.60, 0.7, 'service platform'), 'rail': ((0.78, 0.62, 0.14), 0.50, 0.0, 'rails, ladder'), 'probe': ((0.85, 0.85, 0.83), 0.45, 0.0, 'probe links')}
N, C = 256, 32; bc = np.zeros((N, N, 3), np.uint8); orm = np.zeros((N, N, 3), np.uint8); nrm = np.zeros((N, N, 3), np.uint8); nrm[:] = (128, 128, 255); bc[:] = 128; orm[:] = (255, 128, 0); SW = {}
for k, (z, (rgb, rough, metal, where)) in enumerate(Z.items()):
    r, c = divmod(k, 8); bc[r * C:(r + 1) * C, c * C:(c + 1) * C] = [round(v * 255) for v in rgb]; orm[r * C:(r + 1) * C, c * C:(c + 1) * C] = (255, round(rough * 255), round(metal * 255))
    SW[z] = {'cell': [r, c], 'uv': [(c + 0.5) * C / N, 1 - (r + 0.5) * C / N], 'srgb': list(rgb), 'roughness': rough, 'metallic': metal, 'where': where}
for nm, a in (('T_TL26_Swatch_BC', bc), ('T_TL26_Swatch_ORM', orm), ('T_TL26_Swatch_N', nrm)): Image.fromarray(a).save(os.path.join(WORK, 'textures', nm + '.png'))
json.dump({'schema': 'tl26-swatches/1', 'atlas': [N, N], 'cellPx': C, 'maxPatchHalfPx': 10, 'zones': SW, 'glass': 'separate slot M_Glass_TwoSided (the installed two-sided glass), not in the atlas'}, open(os.path.join(WORK, 'data', 'swatches.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('TL_TEX_OK', len(SW))
