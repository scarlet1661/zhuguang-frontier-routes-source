# ART-GP-008-P1 (Claude): assemble staging-p1 from work/out and the sources, re-run gp008_check.py on the assembled package, write
# manifest.json, FILELIST.txt (path TAB bytes, without the two list files) and SHA256SUMS.txt (every file except itself), re-verify.
# Exits non-zero (and removes nothing it did not create) if the package exists, a check fails or a hash does not match.
# Frozen GP007-P2 and engineer r3 packages are only hashed before and after.
# Usage: python package_gp008.py <kit dir> <contract json> <GP007-P2 staging-p2> <engineer staging-p1-r3>
import sys, os, json, shutil, hashlib, glob, subprocess
KIT, CON, P2, R3 = sys.argv[1:5]; S = os.path.join(KIT, "staging-p1"); OUT = os.path.join(KIT, "work", "out")
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
if os.path.exists(S): sys.exit("staging-p1 exists - delivered packages are frozen; refusing")
frozen = {"GP007-P2": sha(os.path.join(P2, "SHA256SUMS.txt")), "engineer r3": sha(os.path.join(R3, "SHA256SUMS.txt"))}
COPY = {"README.md": os.path.join(KIT, "work", "README.md"), "effects.json": os.path.join(OUT, "effects.json"), "fbx/SM_GP008_ThrustCone.fbx": os.path.join(OUT, "fbx", "SM_GP008_ThrustCone.fbx"),
        "source/GP008_thrust_cone.blend": os.path.join(OUT, "source", "GP008_thrust_cone.blend"), "reports/frame-metrics.json": os.path.join(OUT, "frame-metrics.json"),
        "reports/scale-camera.json": os.path.join(OUT, "scale", "scale-camera.json")}
for f in ("gp008_params.json", "gp008_fx.py", "gp008_cone.py", "gp008_check.py", "gp008_scale_render.py", "gp008_previews.py", "package_gp008.py", "g007_fbx.py"): COPY["source/" + f] = os.path.join(KIT, "source", f)
for t in ("standard", "low"):
    for p in glob.glob(os.path.join(OUT, "textures", t, "*.png")): COPY["textures/%s/%s" % (t, os.path.basename(p))] = p
for p in glob.glob(os.path.join(OUT, "previews", "*.png")): COPY["previews/" + os.path.basename(p)] = p
for p in glob.glob(os.path.join(KIT, "work", "logs", "*.log")): COPY["reports/logs/" + os.path.basename(p)] = p
for rel, src in COPY.items(): os.makedirs(os.path.dirname(os.path.join(S, rel)), exist_ok=True); shutil.copy2(src, os.path.join(S, rel))
ck = subprocess.run([sys.executable, os.path.join(S, "source", "gp008_check.py"), S, CON], capture_output=True, text=True); open(os.path.join(S, "reports", "logs", "check.log"), "w", encoding="utf-8").write(ck.stdout + ck.stderr)
if ck.returncode: print(ck.stdout[-2000:]); sys.exit("package check failed (exit %d); staging-p1 left for inspection, not frozen" % ck.returncode)
K = json.load(open(CON, encoding="utf-8")); E = json.load(open(os.path.join(S, "effects.json"), encoding="utf-8")); TC = json.load(open(os.path.join(S, "reports", "texture-check.json"), encoding="utf-8"))
FILES = sorted(os.path.relpath(p, S).replace("\\", "/") for p in glob.glob(os.path.join(S, "**", "*"), recursive=True) if os.path.isfile(p))
FILES = [f for f in FILES if f not in ("manifest.json", "FILELIST.txt", "SHA256SUMS.txt")]
MAN = {"request": "MAIN223 ART-GP-008-P1: basic combat feedback sources for the first interception encounter (muzzle, tracer, metal_hit, fault_spark, thrust; standard + low tiers)",
       "author": "Claude", "date": "2026-10-29", "kind": "effect source candidate", **K["constraints"],
       "contract": {"path": "Starship-Unreal-Lab/Docs/ArtContracts/ART-GP-008-combat-feedback-v1.json", "sha256": sha(CON)}, "frozenPackagesChecked": frozen,
       "status": "candidate for Codex; no Niagara / material / engine asset, no HUD change; nothing written into Unreal, Unity, saves or any frozen package",
       "effects": {i: {k: e.get(k) for k in ("files", "rows", "columns", "frames", "fps", "loop", "durationSeconds", "pivotNormalized", "nominalLengthCm", "nominalWidthCm", "alphaMode", "textureColorSpace")} for i, e in E["effects"].items()},
       "runtime": E["runtime"], "checks": {"passed": "%d/%d" % (TC["passed"], TC["total"]), "criteria": {k: v["pass"] for k, v in TC["criteria"].items()}},
       "files": [{"path": f, "bytes": os.path.getsize(os.path.join(S, f)), "sha256": sha(os.path.join(S, f))} for f in FILES]}
json.dump(MAN, open(os.path.join(S, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
ALL = FILES + ["manifest.json"]
with open(os.path.join(S, "FILELIST.txt"), "w", encoding="utf-8", newline="\n") as fh:
    for f in ALL: fh.write("%s\t%d\n" % (f, os.path.getsize(os.path.join(S, f))))
with open(os.path.join(S, "SHA256SUMS.txt"), "w", encoding="utf-8", newline="\n") as fh:
    for f in ALL + ["FILELIST.txt"]: fh.write("%s  %s\n" % (sha(os.path.join(S, f)), f))
bad = [l for l in open(os.path.join(S, "SHA256SUMS.txt"), encoding="utf-8").read().splitlines() if sha(os.path.join(S, l[66:])) != l[:64]]
after = {"GP007-P2": sha(os.path.join(P2, "SHA256SUMS.txt")), "engineer r3": sha(os.path.join(R3, "SHA256SUMS.txt"))}
print("PACKAGE_GP008", "files", len(ALL) + 2, "hash mismatches", len(bad), "SHA256SUMS", sha(os.path.join(S, "SHA256SUMS.txt")), "frozen untouched", after == frozen, flush=True)
sys.exit(1 if bad or after != frozen else 0)
