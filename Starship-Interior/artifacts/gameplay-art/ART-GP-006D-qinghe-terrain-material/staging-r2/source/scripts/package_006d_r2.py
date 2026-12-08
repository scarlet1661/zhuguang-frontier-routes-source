# ART-GP-006D (Claude, MAIN-180 follow-up): r2 SUPPLEMENT next to the delivered r1 staging (never modified) - the memory-safe generator,
# its 512 px style check, the per-process peak-memory record, the proof that the 2K set it makes is byte-identical to r1, and per-texture
# metadata. No texture, material, swatch or preview of r1 changes, so none is copied; r1 is referenced by its SHA.
# Usage: python package_006d_r2.py <006D dir> <data dir with memory-record / regen-identity / texture-metadata / style-512>
import sys, os, json, glob, shutil, hashlib, datetime
D, DD = sys.argv[1:3]; R1, R2 = os.path.join(D, "staging"), os.path.join(D, "staging-r2")
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""): h.update(ch)
    return h.hexdigest()
def rel(p): return os.path.relpath(p, R2).replace("\\", "/")
rows = [ln.split(None, 1) for ln in open(os.path.join(R1, "SHA256SUMS.txt"), encoding="utf-8") if ln.strip()]
bad = [f.strip() for h, f in rows if sha(os.path.join(R1, f.strip())) != h]; assert not bad, bad
for d in ("data", "previews", os.path.join("source", "scripts")): os.makedirs(os.path.join(R2, d), exist_ok=True)   # README may already be there
for f in ("memory-record.json", "regen-identity.json", "texture-metadata.json"): shutil.copy2(os.path.join(DD, f), os.path.join(R2, "data", f))
shutil.copy2(os.path.join(DD, "style-512.png"), os.path.join(R2, "previews", "style-512.png"))
for f in ("gen_terrain_textures.py", "run_textures_sequential.py", "texture_metadata.py", "package_006d_r2.py"): shutil.copy2(os.path.join(D, "source", f), os.path.join(R2, "source", "scripts", f))
MR = json.load(open(os.path.join(R2, "data", "memory-record.json"), encoding="utf-8")); RI = json.load(open(os.path.join(R2, "data", "regen-identity.json"), encoding="utf-8"))
man = {"schemaVersion": 1, "deliveryId": "ART-GP-006D-qinghe-terrain-material-r2-supplement", "task": "MAIN-180 follow-up: memory-safe texture generation (512 px style check, one layer per process, peak memory record) and texture metadata for the delivered material sample",
       "status": "review-only", "statusNote": "supplement only - the r1 sample (textures, material, swatch, previews, recipe, glass / water table) is unchanged and stays the deliverable; nothing installed; CPU only",
       "generated": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
       "dependsOn": {"staging": "staging", "deliveryId": "ART-GP-006D-qinghe-terrain-material-r1", "manifestSha256": sha(os.path.join(R1, "manifest.json")), "sha256sumsSha256": sha(os.path.join(R1, "SHA256SUMS.txt")),
                     "files": len(rows), "reverifiedAllMatch": True},
       "results": {"regeneratedIdenticalToR1": RI["allIdentical"], "peakCommitMBMax2K": MR["peakCommitMBMax2K"], "peakWorkingSetMBMax2K": MR["peakWorkingSetMBMax2K"], "capTestStopped": MR["capTest"]["stopped"]},
       "files": {"data/memory-record.json": "per process: size, layer, cap, exit code, peak working set, peak commit, seconds, machine memory after", "data/regen-identity.json": "2K PNG SHA-256 against r1, per-layer stats against r1",
                 "data/texture-metadata.json": "per texture: size, mode, bit depth, channels and their meaning, colour space, tile metres, projection, normal convention, UE import settings, SHA-256",
                 "previews/style-512.png": "the 512 px style check made before the 2K run", "source/scripts": "r2 generator and its sequential driver, metadata and packaging scripts"},
       "acceptanceState": "self-checked on CPU - awaiting Codex review"}
json.dump(man, open(os.path.join(R2, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
files = sorted(f for f in glob.glob(os.path.join(R2, "**", "*"), recursive=True) if os.path.isfile(f) and os.path.basename(f) not in ("SHA256SUMS.txt", "FILELIST.json") and "__pycache__" not in f)
json.dump({"delivery": man["deliveryId"], "generated": man["generated"], "count": len(files), "files": [{"file": rel(f), "sha256": sha(f), "bytes": os.path.getsize(f)} for f in files]},
          open(os.path.join(R2, "FILELIST.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
allf = files + [os.path.join(R2, "FILELIST.json")]
open(os.path.join(R2, "SHA256SUMS.txt"), "w", encoding="utf-8").write("".join("%s  %s\n" % (sha(f), rel(f)) for f in allf))
print("PACKAGE_006D_R2_OK", len(allf))
