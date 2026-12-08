# ART-GP-006D r5 (Claude, MAIN-181): package staging-r5 in two phases around the Blender build (so the .blend is written in place and its
# relative texture paths are right):
#   copy   re-verify r1-r4 file by file (never written), refuse an already sealed staging-r5, copy lookups / previews / boards / data / history /
#          scripts / plans
#   seal   exact dependency hashes, manifest (changed / unchanged, tool fix, checks, failures, pending, suggestions), FILELIST, SHA256SUMS
# Usage: python package_006d_r5.py <copy|seal> <006D dir> <006C dir> <005 port .blend> <font ttf>
import sys, os, json, glob, shutil, hashlib, datetime, platform
PH, D, QC, PORT, FONT = sys.argv[1:6]; R5 = os.path.join(D, "staging-r5"); W = os.path.join(D, "work", "r5"); SRC = os.path.join(D, "source-r5")
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""): h.update(ch)
    return h.hexdigest()
def rel(p, base=R5): return os.path.relpath(p, base).replace("\\", "/")
PACKS = (("staging", "ART-GP-006D-qinghe-terrain-material-r1"), ("staging-r2", "ART-GP-006D-qinghe-terrain-material-r2-supplement"),
         ("staging-r3", "ART-GP-006D-qinghe-terrain-material-r3-supplement"), ("staging-r4", "ART-GP-006D-qinghe-terrain-material-r4-supplement"))
def reverify():
    out = []
    for name, did in PACKS:
        d = os.path.join(D, name); rows = [ln.split(None, 1) for ln in open(os.path.join(d, "SHA256SUMS.txt"), encoding="utf-8") if ln.strip()]
        bad = [f.strip() for h, f in rows if sha(os.path.join(d, f.strip())) != h]; assert not bad, (name, bad)
        out.append({"staging": name, "deliveryId": did, "sha256sumsSha256": sha(os.path.join(d, "SHA256SUMS.txt")), "files": len(rows), "reverifiedAllMatch": True})
    return out
def cp(src, dst):
    os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copy2(src, dst)
if PH == "copy":
    assert not os.path.exists(os.path.join(R5, "SHA256SUMS.txt")), "staging-r5 is sealed - never rewrite a delivery"
    reverify()
    for f in ("T_QH_ParcelBands_LUT.png", "T_QH_ParcelRandom_LUT.png"): cp(os.path.join(W, "lut2", f), os.path.join(R5, "textures", f))
    for f in glob.glob(os.path.join(W, "renders", "*.png")): cp(f, os.path.join(R5, "previews", os.path.basename(f)))
    for f in glob.glob(os.path.join(W, "boards", "*.png")): cp(f, os.path.join(R5, "boards", os.path.basename(f)))
    for f in glob.glob(os.path.join(W, "sheets512b", "*.png")): cp(f, os.path.join(R5, "boards", "checks-512", os.path.basename(f)))
    data = {"render-params.json": os.path.join(W, "renders", "render-params.json"), "material-recipe-r5.json": os.path.join(W, "data", "material-recipe-r5.json"),
            "field-r5-test-vectors.json": os.path.join(W, "vectors2", "field-r5-test-vectors.json"), "hlsl-float32-check.json": os.path.join(W, "data", "hlsl-float32-check.json"),
            "parity/parity-B.json": os.path.join(W, "parity", "parity-B.json"), "parity/parity_B_600m.png": os.path.join(W, "parity", "parity_B_600m.png"),
            "parcel-bands.json": os.path.join(W, "lut2", "stats_0_ParcelBands.json"), "build-r5-work.json": os.path.join(W, "blend", "build-r5.json"),
            "tool-fix/batch-failstop-test.json": os.path.join(W, "batch-failstop-test.json"), "batches/batch-lut2.json": os.path.join(W, "batch-lut2.json"),
            "batches/batch-512b.json": os.path.join(W, "batch-512b.json"), "batches/batch-vectors2.json": os.path.join(W, "batch-vectors2.json"),
            "batches/failed/batch-lut2-failed-assert.json": os.path.join(W, "batch-lut2-failed-assert.json"), "batches/history/batch-lut-first.json": os.path.join(W, "batch-lut.json"),
            "batches/history/batch-512-first.json": os.path.join(W, "batch-512.json")}
    for k, v in data.items(): cp(v, os.path.join(R5, "data", k))
    for f in glob.glob(os.path.join(W, "lut", "T_QH_*.png")): cp(f, os.path.join(R5, "history", "lut-first-46-120m", os.path.basename(f)))
    cp(os.path.join(W, "sheets512", "r5-512-layout.png"), os.path.join(R5, "history", "first-512-layout-r1-unfaded.png"))
    for f in glob.glob(os.path.join(W, "history-close_field-blocked", "*.png")): cp(f, os.path.join(R5, "history", "close_field-blocked", os.path.basename(f)))
    for f in glob.glob(os.path.join(SRC, "*.py")): cp(f, os.path.join(R5, "source", "scripts", os.path.basename(f)))
    for f in ("plan-lut.json", "plan-512b.json", "plan-vectors2.json"): cp(os.path.join(W, f), os.path.join(R5, "source", "plans", f))
    print("COPY_OK"); sys.exit(0)
# ---------------------------------------------------------------- seal
deps = reverify(); B5 = os.path.join(R5, "source", "ART-GP-006D_terrain_material_r5.blend"); assert os.path.exists(B5), "build the .blend first"
r1tex = sorted(glob.glob(os.path.join(D, "staging", "textures", "T_QH_*.png")))
exact = {"r1Textures (the r1 set, byte-identical, not regenerated; the r5 materials read 17 of them - T_QH_Rock_N is not read, rock uses its height through Bump as in r1)": {rel(f, D): sha(f) for f in r1tex},
         "r1MaterialBlend (column 'old' of the previews)": {"staging/source/ART-GP-006D_terrain_material.blend": sha(os.path.join(D, "staging", "source", "ART-GP-006D_terrain_material.blend"))},
         "r4WaterNormals (W1 in every preview)": {rel(f, D): sha(f) for f in sorted(glob.glob(os.path.join(D, "staging-r4", "textures", "T_QH_Water*.png")))},
         "006CScene (read-only)": {"%s/source/ART-GP-006C_qinghe.blend" % p: sha(os.path.join(QC, p, "source", "ART-GP-006C_qinghe.blend")) for p in ("staging-near-r2", "staging-far")},
         "006CPackSums": {"%s/SHA256SUMS.txt" % p: sha(os.path.join(QC, p, "SHA256SUMS.txt")) for p in ("staging-near-r2", "staging-far")},
         "005PortBlend (read-only, never saved)": {"ART-GP-005-fix-main159/staging/source/ART-GP-005_port.blend": sha(PORT)},
         "font (board text only, not shipped)": {os.path.basename(FONT): sha(FONT)}}
TF = json.load(open(os.path.join(R5, "data", "tool-fix", "batch-failstop-test.json"), encoding="utf-8")); PAR = json.load(open(os.path.join(R5, "data", "parity", "parity-B.json"), encoding="utf-8"))
HC = json.load(open(os.path.join(R5, "data", "hlsl-float32-check.json"), encoding="utf-8")); BL = json.load(open(os.path.join(R5, "data", "build-r5.json"), encoding="utf-8"))
man = {"schemaVersion": 1, "deliveryId": "ART-GP-006D-qinghe-terrain-material-r5", "task": "MAIN-181 r5: (1) sequential generator driver stops the whole batch at the first failure; (2) field anti-repeat / anti-alias material candidates A and B",
       "status": "review-only", "statusNote": "Blender CPU sample + numpy reference; nothing installed or changed in Unreal / Unity / desktop; terrain geometry, vertex weights, collision, ladders, gameplay and saves untouched",
       "generated": datetime.datetime.now().astimezone().isoformat(timespec="seconds"), "dependsOn": deps, "exactDependencies": exact,
       "tools": {"python": platform.python_version(), "numpy": __import__("numpy").__version__, "pillow": __import__("PIL").__version__, "blender": "5.2.2 LTS (d13f752e3b9c), Cycles CPU",
                 "threads": "OPENBLAS / OMP / MKL = 1 for every generator / check process; each process job-object capped"},
       "changed": {"textures/T_QH_ParcelBands_LUT.png": "new (B only)", "textures/T_QH_ParcelRandom_LUT.png": "new (B only)",
                   "source/ART-GP-006D_terrain_material_r5.blend": "new file: M_QH_TerrainSample_r5A / _r5B / M_QH_R5_Debug (the r1 .blend is untouched)",
                   "data/material-recipe-r5.json": "supersedes the Field section of staging-r3/data/material-recipe.json only",
                   "source/scripts/run_textures_sequential.py": "r5 fail-stop driver, supersedes staging/ r2 driver (r2 file unchanged on disk)",
                   "source/scripts/gen_terrain_textures.py": "r5: + ParcelBands / ParcelRandom layers; r1 layer functions untouched (supersedes staging-r4/source/scripts copy)"},
       "unchanged": ["the 18 r1 2K / 1K maps (byte-identical, hashes above)", "vertex colour contract and weights, HeightLerp order / contrast / end points", "site-anchored coordinates and DirectX normal convention",
                     "Base / Rock / Wet layers, macro and anti-tile variation, wet puddle rules", "r3 coordinate notes and vertex-colour probe, r4 water normals and G1 / W1 parameters (closed in MAIN-181)",
                     "terrain FBX / OBJ, normals, collision, turbines, greenhouses, river (006C near-r2 / far)"],
       "materialNodeCounts": BL.get("nodes"),
       "toolFix": {"issue": "MAIN-181: the r2 sequential driver recorded a non-zero exit and started the next layer",
                   "fix": "run_textures_sequential.py r5: first failing step (non-zero exit, CAP_NOT_APPLIED, MemoryError, missing stats, capApplied false, missing output) ends the batch; later steps are never started; the driver exits with the step's code (4 for a validation failure of a zero exit, 5 for a non-empty output folder)",
                   "evidence": "data/tool-fix/batch-failstop-test.json", "passed": TF["passed"], "cases": {k: {"driverExit": v["driverExitCode"], "started": v["stepsStarted"], "neverStarted": v["stepsNeverStarted"]} for k, v in TF["cases"].items()},
                   "inUse": "every r5 generator / check batch ran through it (data/batches); one real stop: batch-lut2 failed at step 0 (assertion after an edit slip) and step 1 was never started"},
       "checks": {"parityBlenderVsReference": {k: PAR[k] for k in PAR if k != "render"}, "hlslSnippetFloat32": HC, "fieldMeansBlenderVsNumpy": "identical to 6 decimals (data/build-r5.json, data/field-r5-test-vectors.json)"},
       "views": sorted(rel(f) for f in glob.glob(os.path.join(R5, "previews", "*.png"))), "viewsParams": "data/render-params.json",
       "boards": sorted(rel(f) for f in glob.glob(os.path.join(R5, "boards", "**", "*.png"), recursive=True)),
       "failures": ["first LUT: parcels 46-120 m (median 78 m) read blocky at 2 km -> 80-200 m (median 132 m); kept in history/lut-first-46-120m",
                    "first 512 layout sheet showed r1 unfaded - its row aliasing hid the layout; now A (r1 layout + fade) vs B; kept in history/",
                    "batch-lut2: an edit slip commented out the LUT row write, the generator's assertion failed, the driver stopped the batch (data/batches/failed)",
                    "first test vectors used whole-metre radii: 5 points sat exactly on band edges (float32 picked the neighbour band); now >= 5 cm inside a parcel",
                    "close_field camera stood 15 m from the greenhouse halls (glass filled the frame) -> moved ~100 m away; first frames in history/close_field-blocked",
                    "parity: PIL reads 16-bit RGB PNG as 8-bit - values handed on as .npy from Blender"],
       "verified": ["fail-stop driver: 4 cases at 128 px", "512 px CPU checks (layout, rows, albedo 120 m, oblique one sample per pixel, curves)", "Blender graph = numpy reference (parity)",
                    "HLSL snippet transliterated in float32 = reference (40 points)", "24 CPU previews, same cameras / light / exposure"],
       "pending": ["Unreal build of A / B, GPU shimmer at 60-200 m and at eye height, footprint term, mip lines at parcel edges, cost", "whether radial rows read well on the terrace benches in motion",
                   "near / far blend with the 30 other terrain chunks (Codex restores their weights first)", "cropRamp / edge colours under UE lighting"],
       "suggestions": ["take B; if its cost is too high, A alone fixes the moire", "use the footprint term in UE (eye-height views alias long before 60 m)",
                       "if the bands should follow the actual plateau edges more tightly, edit only the spans list in gen_terrain_textures.py layer_parcel_bands (driver + test vectors re-run)"],
       "acceptanceState": "awaiting Codex: choose A or B, build in the isolated copy, GPU check"}
json.dump(man, open(os.path.join(R5, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
files = sorted(f for f in glob.glob(os.path.join(R5, "**", "*"), recursive=True) if os.path.isfile(f) and os.path.basename(f) not in ("SHA256SUMS.txt", "FILELIST.json") and "__pycache__" not in f)
json.dump({"delivery": man["deliveryId"], "generated": man["generated"], "count": len(files), "files": [{"file": rel(f), "sha256": sha(f), "bytes": os.path.getsize(f)} for f in files]},
          open(os.path.join(R5, "FILELIST.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
allf = files + [os.path.join(R5, "FILELIST.json")]
open(os.path.join(R5, "SHA256SUMS.txt"), "w", encoding="utf-8").write("".join("%s  %s\n" % (sha(f), rel(f)) for f in allf)); print("PACKAGE_006D_R5_OK", len(allf))
