# ART-GP-006D r6 (Claude, MAIN-184 local fix): package the driver supplement - r6 driver, r6 test harness, the test-only fake step, the
# unchanged generator the tests run, the test record and the notes. r1-r5 are re-verified file by file and never written; no texture,
# material or render is regenerated. Usage: python package_006d_r6.py <006D dir>
import sys, os, json, glob, shutil, hashlib, datetime, platform
D = sys.argv[1]; R6 = os.path.join(D, "staging-r6"); SRC = os.path.join(D, "source-r6")
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""): h.update(ch)
    return h.hexdigest()
def rel(p): return os.path.relpath(p, R6).replace("\\", "/")
assert not os.path.exists(os.path.join(R6, "SHA256SUMS.txt")), "staging-r6 is sealed - never rewrite a delivery"
deps = []
for name, did in (("staging", "r1"), ("staging-r2", "r2-supplement"), ("staging-r3", "r3-supplement"), ("staging-r4", "r4-supplement"), ("staging-r5", "r5")):
    d = os.path.join(D, name); rows = [ln.split(None, 1) for ln in open(os.path.join(d, "SHA256SUMS.txt"), encoding="utf-8") if ln.strip()]
    bad = [f.strip() for h, f in rows if sha(os.path.join(d, f.strip())) != h]; assert not bad, (name, bad)
    deps.append({"staging": name, "deliveryId": "ART-GP-006D-qinghe-terrain-material-" + did, "sha256sumsSha256": sha(os.path.join(d, "SHA256SUMS.txt")), "files": len(rows), "reverifiedAllMatch": True})
os.makedirs(os.path.join(R6, "source", "scripts"), exist_ok=True); os.makedirs(os.path.join(R6, "data"), exist_ok=True)
for f in ("run_textures_sequential.py", "test_batch_failstop.py", "test_fake_step.py", "gen_terrain_textures.py", "package_006d_r6.py"): shutil.copy2(os.path.join(SRC, f), os.path.join(R6, "source", "scripts", f))
shutil.copy2(os.path.join(D, "work", "r6", "batch-failstop-test-r6.json"), os.path.join(R6, "data", "batch-failstop-test-r6.json"))
gen_same = sha(os.path.join(SRC, "gen_terrain_textures.py")) == sha(os.path.join(D, "staging-r5", "source", "scripts", "gen_terrain_textures.py")); assert gen_same
TR = json.load(open(os.path.join(R6, "data", "batch-failstop-test-r6.json"), encoding="utf-8"))
man = {"schemaVersion": 1, "deliveryId": "ART-GP-006D-qinghe-terrain-material-r6-supplement", "task": "MAIN-184 local fix: the sequential driver writes a structured batch record for every ending (corrupt / malformed stats, bad plan, driver error)",
       "status": "review-only", "statusNote": "tool supplement only - no texture, material, render or Unreal / Unity change; r1-r5 re-verified and unchanged",
       "generated": datetime.datetime.now().astimezone().isoformat(timespec="seconds"), "dependsOn": deps,
       "supersedes": {"staging-r5/source/scripts/run_textures_sequential.py": "source/scripts/run_textures_sequential.py (r6)", "staging-r5/source/scripts/test_batch_failstop.py": "source/scripts/test_batch_failstop.py (r6)"},
       "unchanged": {"source/scripts/gen_terrain_textures.py": "byte-identical to staging-r5/source/scripts/gen_terrain_textures.py (shipped so the tests run from this folder)", "textures / material / previews": "r5 as delivered"},
       "exitCodes": {"0": "complete", "1/3/...": "the failing step's own code", "4": "step exited 0 but stats unreadable / malformed / capApplied false / outputs missing", "5": "output directory not new or empty", "6": "driver internal error", "7": "plan unreadable or invalid"},
       "test": {"record": "data/batch-failstop-test-r6.json", "passed": TR["passed"], "cases": {k: {"driverExit": v["driverExitCode"], "status": v["status"], "recordParsed": v["recordParsed"], "started": v["stepsStarted"], "neverStarted": v["stepsNeverStarted"], "failure": v["failure"]} for k, v in TR["cases"].items()}},
       "notes": {"radialRowShare": "r5 README's ~29 % counts parcels; by area it is ~27.6 % (Codex measured 27.64 % with 12,000 random points) - both describe the same LUT",
                 "nearGroundRows": "Codex's MAIN-184 view: fine rows still visible in near-ground oblique views, moire / shimmer not solved by the CPU frames - agreed; only the Unreal footprint term (already in Codex's adapter) can address it, r6 does not change the material"},
       "tools": {"python": platform.python_version()}, "acceptanceState": "awaiting Codex"}
json.dump(man, open(os.path.join(R6, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
files = sorted(f for f in glob.glob(os.path.join(R6, "**", "*"), recursive=True) if os.path.isfile(f) and os.path.basename(f) not in ("SHA256SUMS.txt", "FILELIST.json") and "__pycache__" not in f)
json.dump({"delivery": man["deliveryId"], "generated": man["generated"], "count": len(files), "files": [{"file": rel(f), "sha256": sha(f), "bytes": os.path.getsize(f)} for f in files]},
          open(os.path.join(R6, "FILELIST.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
allf = files + [os.path.join(R6, "FILELIST.json")]
open(os.path.join(R6, "SHA256SUMS.txt"), "w", encoding="utf-8").write("".join("%s  %s\n" % (sha(f), rel(f)) for f in allf)); print("PACKAGE_006D_R6_OK", len(allf))
