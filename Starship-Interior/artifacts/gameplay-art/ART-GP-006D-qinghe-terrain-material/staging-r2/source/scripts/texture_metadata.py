# ART-GP-006D (Claude, MAIN-180): per-texture metadata of the delivered r1 set, read from the files themselves (PIL: size, mode, bit depth)
# plus the authoring facts (role, channels, colour space, real tile size, normal convention, suggested UE import settings) and the SHA-256.
# Usage: python texture_metadata.py <r1 staging> <out json>
import sys, os, json, hashlib
from PIL import Image
ST, OUTJ = sys.argv[1:3]; TS = json.load(open(os.path.join(ST, "data", "texture-stats.json"), encoding="utf-8"))
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
KIND = {"BC": ("base colour", "R, G, B = albedo", "sRGB", "sRGB on, TC_Default (BC1), texture group World"),
        "R": ("roughness", "L = roughness 0..1", "linear", "sRGB off, TC_Grayscale (or pack into the G of an RH texture, TC_Masks)"),
        "H": ("height for layer blending only - never displacement", "L (16-bit) = 0..1 over heightRangeM", "linear", "sRGB off, TC_Grayscale (or the R/G of a packed RH texture)"),
        "N": ("tangent-space normal", "R = +X (right), G = -Y (DirectX: green lit from below), B = Z; built from H at the real tile size", "linear", "sRGB off, TC_Normalmap (BC5); do NOT flip green")}
rows = []
for f in sorted(os.listdir(os.path.join(ST, "textures"))):
    p = os.path.join(ST, "textures", f); im = Image.open(p); parts = f[:-4].split("_"); layer = parts[2]
    bits = 16 if im.mode in ("I;16", "I;16B", "I") else 8; ch = {"L": 1, "RGB": 3, "RGBA": 4}.get(im.mode, 1)
    r = {"file": "textures/" + f, "sha256": sha(p), "width": im.size[0], "height": im.size[1], "mode": im.mode, "bitsPerChannel": bits, "channels": ch, "tileable": True, "mips": "generate (all levels)"}
    if layer in TS["layers"]:
        k = parts[3]; role, chan, cs, ue = KIND[k]; st = TS["layers"][layer]
        r.update({"layer": layer, "vertexColourChannel": {"Base": "none (what R, G, B leave)", "Rock": "R", "Field": "G", "Wet": "B"}[layer], "role": role, "channelMeaning": chan, "colourSpace": cs,
                  "tileM": st["tileM"], "metresPerPixel": st["metresPerPixel"], "projection": "world-aligned triplanar" if layer == "Rock" else "top (world XY)", "ueImport": ue})
        if k == "H": r["heightRangeM"] = st["heightRangeM"]
        if k == "BC": r.update(meanBaseColorSRGB8=st["meanBaseColorSRGB8"], meanAlbedoLinear=st["meanAlbedoLinear"])
        if k == "R": r.update(meanRoughness=st["meanRoughness"], roughnessP02P98=st["roughnessP02P98"])
    elif layer == "Macro":
        r.update({"role": "large-scale variation", "channelMeaning": "R large patches (~70-400 m), G mid (~17-80 m), B fine (~5-20 m); 0.5 = neutral", "colourSpace": "linear", "tileM": 400,
                  "secondUse": "B sampled again at 23 m for anti-tiling; B at 400 m also decides where wet puddles may stay", "ueImport": "sRGB off, TC_Masks, wrap"})
    else:
        r.update({"role": "field parcels", "channelMeaning": "R parcel random (crop tint ramp), G distance to the parcel edge / 4 m (edge band 0.06-0.14), B second random", "colourSpace": "linear", "tileM": 240,
                  "ueImport": "sRGB off, TC_Masks, wrap; bilinear blending of R across an edge stays inside the dark edge band (texel 0.117 m < band 0.25 m)"})
    rows.append(r)
json.dump({"source": "staging (r1) textures - unchanged; values read from the files", "count": len(rows), "textures": rows}, open(OUTJ, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("TEXMETA", len(rows))
