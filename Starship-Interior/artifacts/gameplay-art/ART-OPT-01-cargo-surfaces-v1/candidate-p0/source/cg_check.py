# ART-OPT-01 cargo surfaces (Claude): read-only checks of the delivered candidate (cg_params.json = the strap MI only; the shell / rim item
# stopped). A contract identities (sources, native assets, MIs, textures re-hashed against ART-OPT-01-cargo-surfaces-main382.json);
# B whitelist (6 strap parts, slot cmat_0004, prototype supplies_S1_secured; supplies_S1_loose has no cmat_0004 part, so the fixed / loose cue
# stays a geometry fact); C no new slot / texture / parent / emission / family, only runtime scalar + Tint keys; D GP-002 atlas + uv-table and the
# render inputs unchanged; E yellow identity (display hue / saturation of the tint as Unreal shows it) and strap brightness over the shell in
# the stills; F labels and shell / rim pixels unchanged between original and strap stills. Writes data/checks.json.
# Usage: python cg_check.py <游戏 root> <candidate dir>
import sys, os, json, hashlib, colorsys
import numpy as np
from PIL import Image
ROOT, C = sys.argv[1:3]
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
LAB = os.path.join(ROOT, "Starship-Unreal-Lab"); KP = os.path.join(LAB, "Docs", "ArtContracts", "ART-OPT-01-cargo-surfaces-main382.json"); K = json.load(open(KP, encoding="utf-8"))
RC = os.path.join(LAB, "SourceData", "RuntimeCargo"); MAN = json.load(open(os.path.join(RC, "import-manifest.json"), encoding="utf-8"))
PARTS = {p["id"]: p for p in MAN["parts"]}; MATS = {m["id"]: m for m in MAN["materials"]}
P = json.load(open(os.path.join(C, "source", "cg_params.json"), encoding="utf-8")); R = {}; OK = True
# ---- A ----
A = {"contract": sha(KP), "sourceManifest": sha(K["sourceManifest"]["path"]) == K["sourceManifest"]["sha256"], "mismatch": []}
for it in K["primary"]["scope"] + K["fallback"]["scope"]:
    for k in ("source", "native"):
        if sha(it[k]["path"]) != it[k]["sha256"]: A["mismatch"].append([it["id"], k])
for m in K["materials"]:
    if sha(m["native"]["path"]) != m["native"]["sha256"]: A["mismatch"].append([m["id"], "native MI"])
A["evidenceImages"] = all(sha(e["path"]) == e["sha256"] for e in K["evidence"])
A["pass"] = A["sourceManifest"] and not A["mismatch"] and A["evidenceImages"]; R["A_identities"] = A; OK &= A["pass"]
# ---- B ----
S = P["candidates"]["STRAP"]; fb = [it["id"] for it in K["fallback"]["scope"]]
B = {"strapParts": S["parts"], "contractFallbackScope": fb, "slots": {q: PARTS[q]["slots"] for q in S["parts"]},
     "prototype": sorted({PARTS[q]["sourcePath"].split("/")[1] for q in S["parts"]}),
     "looseHasStrapSlot": any("cmat_0004" in p.get("slots", []) for p in MAN["parts"] if p["sourcePath"].startswith("CasePrototypes/supplies_S1_loose/")),
     "primaryRecommended": sorted(set(P["candidates"]) - {"STRAP"})}
B["pass"] = (sorted(S["parts"]) == sorted(fb) and all(v == ["cmat_0004"] for v in B["slots"].values()) and B["prototype"] == ["supplies_S1_secured"]
             and not B["looseHasStrapSlot"] and not B["primaryRecommended"])
R["B_whitelist"] = B; OK &= B["pass"]
# ---- C ----
o = MATS["cmat_0004"]; keys = {"slot", "parts", "Tint", "Metallic", "Roughness", "Family", "Broad", "Stain", "Variation", "Patterned"}
Cc = {"keys": sorted(S), "onlyRuntimeKeys": set(S) <= keys, "familyKept": S["Family"] == o["family"], "metallicKept": S["Metallic"] == o["metallic"], "patterned": S["Patterned"],
      "emission": [o["emission"][k] for k in "rgb"], "textures": [t["file"] for t in o["textures"]], "newTextures": 0, "newSlots": 0, "newTriangles": 0,
      "original": {"Tint": [round(o["color"][k], 4) for k in "rgb"], "Broad": o["broad"], "Roughness": o["roughness"], "Variation": o["roughVariation"], "Stain": o["stain"]},
      "candidate": {k: S[k] for k in ("Tint", "Broad", "Roughness", "Variation", "Stain")},
      "note": "Family 2 ignores Roughness (shader rough = 0.88 + 0.1 * weave); Roughness is left at the original 0.55 so nothing else moves"}
Cc["pass"] = Cc["onlyRuntimeKeys"] and Cc["familyKept"] and Cc["metallicKept"] and S["Patterned"] == 0 and S["Stain"] == o["stain"] and S["Roughness"] == round(o["roughness"], 2)
R["C_noNewResources"] = Cc; OK &= Cc["pass"]
# ---- D ----
GP = os.path.join(ROOT, "Starship-Interior", "artifacts", "gameplay-art", "ART-GP-002-cargo-labels", "staging")
log = json.load(open(os.path.join(C, "previews", "raw", "render-log.json"), encoding="utf-8")); inp = log["inputs"]
D = {"atlas": inp["atlas"] == "a4e1b46874ea0026a01f1bfe06643c7808ac1d2ef72f08be7430a649d115abc8" == sha(os.path.join(GP, "textures", "T_CargoLabel_Atlas_BC.png")),
     "uvTable": inp["uv-table.json"] == "4b306a5af8e635140d8030a0f5d80bc92925c17e6242e2ae94c4808c9ad0ed60",
     "batch_004": inp["batch_004.fbx"] == K["primary"]["scope"][0]["source"]["sha256"],
     "textures": {k: v for k, v in inp.items() if k.startswith("Textures/")}, "texturesNow": {k: sha(os.path.join(RC, k)) for k in inp if k.startswith("Textures/")},
     "paramsUsed": log["params"]["sha256"] == sha(os.path.join(C, "source", "cg_params.json"))}
D["pass"] = D["atlas"] and D["uvTable"] and D["batch_004"] and D["textures"] == D["texturesNow"] and D["paramsUsed"]; R["D_inputsUnchanged"] = D; OK &= D["pass"]
# ---- E / F ----
def disp(t): return [((c * 12.92) if c <= 0.0031308 else (1.055 * c ** (1 / 2.4) - 0.055)) for c in t]
def hs(t): h, s, v = colorsys.rgb_to_hsv(*disp(t)); return round(h * 360, 1), round(s, 3), round(v, 3)
E = {"originalHueSatVal": hs(Cc["original"]["Tint"]), "candidateHueSatVal": hs(S["Tint"])}
def lin(a): a = a / 255.0; return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
F = {}
for h in ("1080", "720"):
    mk = np.asarray(Image.open(os.path.join(C, "previews", "raw", "mask_%s.png" % h)).convert("RGB")).astype(int)
    def role(rgb):
        m = np.all(np.abs(mk - np.array(rgb) * 255) < 40, -1); e = m.copy()
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)): e &= np.roll(m, (dy, dx), (0, 1))
        return e
    im = {v: lin(np.asarray(Image.open(os.path.join(C, "previews", "raw", "%s_%s.png" % (v, h))).convert("RGB"), float)) for v in ("original", "strap")}
    Y = {v: a @ [0.2126, 0.7152, 0.0722] for v, a in im.items()}; m = {k: role(c) for k, c in (("shell", (1, 0, 0)), ("rim", (0, 1, 0)), ("strap", (0, 0, 1)), ("label", (1, 1, 1)))}
    F[h] = {"strapPixels": int(m["strap"].sum()), "labelPixels": int(m["label"].sum()),
            "strapOverShellMedian": {v: round(float(np.median(Y[v][m["strap"]]) / np.median(Y[v][m["shell"]])), 2) for v in Y},
            "strapMedianRGB": {v: [round(float(x), 4) for x in np.median(im[v][m["strap"]], 0)] for v in im},
            "labelMeanAbsDiff": round(float(np.abs(Y["strap"][m["label"]] - Y["original"][m["label"]]).mean()), 5),
            "shellRimMeanAbsDiff": round(float(np.abs(Y["strap"][m["shell"] | m["rim"]] - Y["original"][m["shell"] | m["rim"]]).mean()), 5)}
E["pass"] = 30 <= E["candidateHueSatVal"][0] <= 60 and E["candidateHueSatVal"][1] >= E["originalHueSatVal"][1] and all(F[h]["strapPixels"] > 0 and min(F[h]["strapOverShellMedian"].values()) > 2 for h in F)
R["E_strapIdentity"] = E; OK &= E["pass"]
F["pass"] = all(F[h]["labelMeanAbsDiff"] < 0.002 and F[h]["shellRimMeanAbsDiff"] < 0.002 for h in ("1080", "720")); R["F_untouched"] = F; OK &= F["pass"]
R["note"] = "CPU reconstruction only (v132 hold, Cycles); Unreal import, GPU look, AA / mips and the real lighting are engineering items. installed / unrealVerified / gpuVerified stay false."
R["pass"] = bool(OK)
json.dump(R, open(os.path.join(C, "data", "checks.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=lambda x: x.item() if hasattr(x, "item") else str(x))
print("CG_CHECK", "PASS" if OK else "FAIL", {k: v.get("pass") for k, v in R.items() if isinstance(v, dict)}); print(json.dumps({"E": E, "F": F}, ensure_ascii=False))
