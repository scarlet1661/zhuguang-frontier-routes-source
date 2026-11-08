# ART-GP-012 (Claude, MAIN398): the one shared 1K PBR set for both slots. Basic material: each zone is a flat tile of its colour with a
# faint deterministic grain; no lettering, no readout (the display tile is plain dark glass). Channels per the contract:
#   T_ServiceTools_BaseColor.png  sRGB
#   T_ServiceTools_Normal.png     DirectX tangent normal, linear (flat 128/128/255: shape comes from geometry and split normals)
#   T_ServiceTools_ORM.png        linear R = AO (1, no bake), G = roughness, B = metallic
# Usage: python st_tex.py <st_spec.json> <out textures dir>
import sys, os, json
import numpy as np
from PIL import Image
SPEC, OUT = sys.argv[1:3]; S = json.load(open(SPEC, encoding="utf-8")); N = S["budgets"]["textureSize"]
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(12012)
base = np.full((N, N, 3), 96, np.float32); orm = np.zeros((N, N, 3), np.float32); orm[..., 0] = 255; orm[..., 1] = 0.6 * 255
for name, z in S["zones"].items():
    x0, y0, x1, y1 = z["tile"]; h, w = y1 - y0, x1 - x0
    grain = rng.normal(0.0, 1.0, (h, w)).astype(np.float32)
    grain = (grain + np.roll(grain, 1, 0) + np.roll(grain, 1, 1) + np.roll(np.roll(grain, 1, 0), 1, 1)) / 4.0   # soft 2x2 grain, sigma ~0.5
    amp = 0.0 if name == "display" else 0.025
    col = np.array(z["srgb"], np.float32)[None, None, :] * (1.0 + amp * grain[..., None])
    if name == "display":                                                     # plain dark glass: a faint top-to-bottom falloff only
        col = col * (1.0 + 0.10 * np.linspace(1, 0, h, dtype=np.float32))[:, None, None]
    base[y0:y1, x0:x1] = col
    orm[y0:y1, x0:x1, 1] = np.clip(z["rough"] * 255 * (1.0 + 0.03 * grain), 0, 255)
    orm[y0:y1, x0:x1, 2] = z["metal"] * 255
nrm = np.zeros((N, N, 3), np.uint8); nrm[..., 0] = 128; nrm[..., 1] = 128; nrm[..., 2] = 255
files = {"BaseColor": "T_ServiceTools_BaseColor.png", "Normal": "T_ServiceTools_Normal.png", "ORM": "T_ServiceTools_ORM.png"}
Image.fromarray(np.clip(base + 0.5, 0, 255).astype(np.uint8), "RGB").save(os.path.join(OUT, files["BaseColor"]), optimize=True)
Image.fromarray(nrm, "RGB").save(os.path.join(OUT, files["Normal"]), optimize=True)
Image.fromarray(np.clip(orm + 0.5, 0, 255).astype(np.uint8), "RGB").save(os.path.join(OUT, files["ORM"]), optimize=True)
json.dump({"size": N, "files": files, "colorSpace": {"BaseColor": "sRGB", "Normal": "linear, DirectX (no green flip on import)", "ORM": "linear R=AO G=Roughness B=Metallic"},
           "tiles": {k: v["tile"] for k, v in S["zones"].items()}, "aoBaked": False},
          open(os.path.join(OUT, "textures.json"), "w", encoding="utf-8", newline="\n"), indent=1)
print("ST_TEX", N, {k: os.path.getsize(os.path.join(OUT, f)) for k, f in files.items()})
