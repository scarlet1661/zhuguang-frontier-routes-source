# ART-GP-006D (Claude, MAIN-180 "glass / river: parameters and a sample"): r4 SUPPLEMENT - the two river detail normals (1K, with their
# 512 px style check and memory record), option previews of greenhouse glass and river water, and the revised parameter table
# (supersedes staging/data/glass-water-params.json, which stays on disk). r1 / r2 / r3 are re-verified and referenced by SHA, never modified.
# Usage: python package_006d_r4.py <006D dir> <renders dir> <water512 dir> <water1024 dir> <boards dir>
import sys, os, json, glob, shutil, hashlib, datetime
D, RD, W5, W1, BD = sys.argv[1:6]; R4 = os.path.join(D, "staging-r4")
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""): h.update(ch)
    return h.hexdigest()
def rel(p): return os.path.relpath(p, R4).replace("\\", "/")
deps = []
for name, did in (("staging", "ART-GP-006D-qinghe-terrain-material-r1"), ("staging-r2", "ART-GP-006D-qinghe-terrain-material-r2-supplement"), ("staging-r3", "ART-GP-006D-qinghe-terrain-material-r3-supplement")):
    d = os.path.join(D, name); rows = [ln.split(None, 1) for ln in open(os.path.join(d, "SHA256SUMS.txt"), encoding="utf-8") if ln.strip()]
    bad = [f.strip() for h, f in rows if sha(os.path.join(d, f.strip())) != h]; assert not bad, (name, bad)
    deps.append({"staging": name, "deliveryId": did, "sha256sumsSha256": sha(os.path.join(d, "SHA256SUMS.txt")), "files": len(rows), "reverifiedAllMatch": True})
for sub in ("textures", "data", "previews", "boards", os.path.join("source", "scripts")): os.makedirs(os.path.join(R4, sub), exist_ok=True)
for n in ("Ripple", "Swell"): shutil.copy2(os.path.join(W1, "T_QH_Water%s_N_1k.png" % n), os.path.join(R4, "textures"))
for f in glob.glob(os.path.join(RD, "*.png")): shutil.copy2(f, os.path.join(R4, "previews"))
shutil.copy2(os.path.join(RD, "render-params.json"), os.path.join(R4, "data", "render-params.json"))
for f in ("v006D-4-glass-water.png", "water-normals-sheet.png"): shutil.copy2(os.path.join(BD, f), os.path.join(R4, "boards", f))
for f in ("gen_water_normals.py", "render_glass_water.py", "compose_glass_water.py", "package_006d_r4.py", "gen_terrain_textures.py", "test_cap_failstop.py"): shutil.copy2(os.path.join(D, "source", f), os.path.join(R4, "source", "scripts", f))
shutil.copy2(os.path.join(D, "work", "cap-failstop-test.json"), os.path.join(R4, "data", "cap-failstop-test.json"))   # MAIN-181 tool fix evidence
st = {"512": {}, "1024": {}}
for size, dd in (("512", W5), ("1024", W1)):
    for n in ("Ripple", "Swell"): st[size][n] = json.load(open(os.path.join(dd, "stats_%s.json" % n), encoding="utf-8"))
json.dump({"generator": "gen_water_normals.py - one map per process, job-object cap 2 GB, OPENBLAS / OMP / MKL threads 1; 512 px style check before 1K", "runs": st},
          open(os.path.join(R4, "data", "water-normals-stats.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
man = {"schemaVersion": 1, "deliveryId": "ART-GP-006D-qinghe-terrain-material-r4-supplement", "task": "MAIN-180 follow-up: greenhouse glass and river water - option previews (sample) and the river detail normals; revised parameter table",
       "status": "review-only", "statusNote": "no Unreal material created or changed, no collision added; Blender CPU option previews only (UE Single Layer Water / translucency sorting cannot be reproduced in Blender)",
       "generated": datetime.datetime.now().astimezone().isoformat(timespec="seconds"), "dependsOn": deps,
       "supersedes": {"staging/data/glass-water-params.json": "by data/glass-water-params.json (river normals referenced, W1 tint revised after the previews, site-anchored coordinates as in the r3 recipe)"},
       "textures": [{"file": "textures/T_QH_Water%s_N_1k.png" % n, "sha256": sha(os.path.join(R4, "textures", "T_QH_Water%s_N_1k.png" % n)), "colourSpace": "linear", "tileM": t, "normalConvention": "DirectX (G = -Y), do not flip",
                     "ueImport": "sRGB off, TC_Normalmap (BC5), wrap"} for n, t in (("Ripple", 3), ("Swell", 11))],
       "views": sorted(rel(f) for f in glob.glob(os.path.join(R4, "previews", "*.png"))), "viewsParams": "data/render-params.json", "boards": sorted(rel(f) for f in glob.glob(os.path.join(R4, "boards", "*.png"))),
       "toolFix": {"issue": "MAIN-181: when the job-object cap could not be applied the r2 generator only recorded CAPPED=false and went on",
                   "fix": "gen_terrain_textures.py and gen_water_normals.py now exit 3 ('CAP_NOT_APPLIED') before allocating anything unless --allow-uncapped is passed on purpose",
                   "evidence": "data/cap-failstop-test.json", "passed": json.load(open(os.path.join(R4, "data", "cap-failstop-test.json"), encoding="utf-8"))["passed"],
                   "outputsUnchanged": "the fix touches only the start-up check; the water normals regenerated with the fixed script are byte-identical to textures/ here, and the terrain maths is untouched (r2 identity proof stays valid)",
                   "supersedes": "staging-r2/source/scripts/gen_terrain_textures.py by source/scripts/gen_terrain_textures.py (r2 file unchanged on disk)"},
       "acceptanceState": "awaiting Codex choice of the glass / water options on GPU"}
json.dump(man, open(os.path.join(R4, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
files = sorted(f for f in glob.glob(os.path.join(R4, "**", "*"), recursive=True) if os.path.isfile(f) and os.path.basename(f) not in ("SHA256SUMS.txt", "FILELIST.json") and "__pycache__" not in f)
json.dump({"delivery": man["deliveryId"], "generated": man["generated"], "count": len(files), "files": [{"file": rel(f), "sha256": sha(f), "bytes": os.path.getsize(f)} for f in files]},
          open(os.path.join(R4, "FILELIST.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
allf = files + [os.path.join(R4, "FILELIST.json")]
open(os.path.join(R4, "SHA256SUMS.txt"), "w", encoding="utf-8").write("".join("%s  %s\n" % (sha(f), rel(f)) for f in allf))
print("PACKAGE_006D_R4_OK", len(allf))
