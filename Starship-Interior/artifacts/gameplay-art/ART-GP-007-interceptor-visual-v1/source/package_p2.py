# ART-GP-007-P2 (Claude): assemble staging-p2 from work/out/pkg and the sources, refuse if any check failed or the package exists, write
# references.json (frozen P1 / notes data used by exact hash), manifest.json, FILELIST.txt (path TAB bytes, without the two list files)
# and SHA256SUMS.txt (every file except itself), then re-verify.  P1 and the notes package are only hashed (before and after).
# Usage: python package_p2.py <kit dir> <P1 staging-p1> <P1 staging-p1-notes> <P2 contract json>
import sys, os, json, shutil, hashlib, glob
KIT, P1, NOTES, CONTRACT = sys.argv[1:5]; S = os.path.join(KIT, "staging-p2"); PKG = os.path.join(KIT, "work", "out", "pkg"); WORK = os.path.join(KIT, "work")
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
def J(p): return json.load(open(p, encoding="utf-8"))
if os.path.exists(S): raise SystemExit("staging-p2 exists - delivered packages are frozen; refusing")
C = J(CONTRACT); p1s, ns = sha(os.path.join(P1, "SHA256SUMS.txt")), sha(os.path.join(NOTES, "SHA256SUMS.txt"))
assert p1s == C["baseline"]["sha256sums"] and ns == C["baseline"]["notesSha256"], (p1s, ns)
SUM, RB = J(os.path.join(PKG, "reports", "summary.json")), J(os.path.join(PKG, "reports", "roundtrip-blender.json"))
if not SUM["allPass"] or not RB["pass"]: raise SystemExit("checks failed: %s" % [k for k, v in SUM["criteria"].items() if not v["pass"]])
shutil.copytree(PKG, S)
for f in ("p2_lod.py", "p2_uv.py", "p2_bake.py", "p2_tex.py", "p2_export.py", "p2_preview.py", "p2_sheets.py", "p2_check.py", "p2_reimport.py", "g007_fbx.py", "run_p2_chain.ps1", "package_p2.py"):
    shutil.copy2(os.path.join(KIT, "source", f), os.path.join(S, "source", f))
for f in ("lod-report.json", "uv-report.json"): shutil.copy2(os.path.join(WORK, "out", f), os.path.join(S, "reports", "build-" + f))
shutil.copy2(os.path.join(WORK, "out", "textures", "texture-report.json"), os.path.join(S, "reports", "build-texture-report.json"))
for f in glob.glob(os.path.join(WORK, "out", "renders", "renders-*.json")): shutil.copy2(f, os.path.join(S, "reports", os.path.basename(f)))
os.makedirs(os.path.join(S, "reports", "logs"), exist_ok=True)
for f in ("lod.log", "bake.log", "export.log", "preview_p1.log", "preview_p2.log", "check.log", "reimport.log"): shutil.copy2(os.path.join(WORK, "logs", f), os.path.join(S, "reports", "logs", f))
shutil.copy2(os.path.join(WORK, "README.md"), os.path.join(S, "README.md"))
REF = {"schema": "gp007-p2-references/1", "note": "frozen P1 data used unchanged by exact hash; not copied into this package",
       "P1": {"package": "Starship-Interior/artifacts/gameplay-art/ART-GP-007-interceptor-grey-v1/staging-p1", "sha256sums": p1s,
              "files": {f: sha(os.path.join(P1, f)) for f in ("assembly.json", "markers.json", "collision-proposal.json", "source/GP007_interceptor_grey.blend")}},
       "notes": {"package": "Starship-Interior/artifacts/gameplay-art/ART-GP-007-interceptor-grey-v1/staging-p1-notes", "sha256sums": ns,
                 "interfaceNotes": sha(os.path.join(NOTES, "interface-notes.json"))},
       "contract": {"path": "Starship-Unreal-Lab/Docs/ArtContracts/ART-GP-007-P2-visual-v1.json", "sha256": sha(CONTRACT)}}
json.dump(REF, open(os.path.join(S, "references.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
FILES = sorted(os.path.relpath(p, S).replace("\\", "/") for p in glob.glob(os.path.join(S, "**", "*"), recursive=True) if os.path.isfile(p))
FILES = [f for f in FILES if f not in ("manifest.json", "FILELIST.txt", "SHA256SUMS.txt")]
LM, MB, LC, SIL, TU = J(os.path.join(S, "lod-mapping.json")), J(os.path.join(S, "material-bindings.json")), J(os.path.join(S, "reports", "lod-check.json")), \
    J(os.path.join(S, "reports", "lod-silhouette.json")), J(os.path.join(S, "reports", "texture-uv-check.json"))
MAN = {"request": "MAIN222 ART-GP-007-P2: minimum usable exterior of the interceptor opponent for the first self-defence encounter (model, base PBR, three LODs)",
       "author": "Claude", "date": "2026-10-29", "kind": "visual candidate", "revision": "p2",
       "prototypeOnly": True, "finalGameplayDimensions": False, "unrealVerified": False, "gpuVerified": False, "installed": False,
       "baseline": {"P1": p1s, "notes": ns, "contract": REF["contract"]["sha256"]}, "references": "references.json",
       "status": "candidate for Codex acceptance; nothing written into Unreal, Unity, saves or any frozen package; no new collision or physics assets",
       "coordinates": "unchanged P1: cm, +X forward, +Y right, +Z up; UE = FBX file x (1,-1,1) + P1 assembly translation (assembly root); node Lcl R (0,0,180) absorbed by the native import",
       "triangles": LM["totals"], "budget": C["visualWork"]["budget"], "reuse": LM["reuse"],
       "materials": {k: {"covers": v["covers"], **({"emissive": v["emissive"]} if "emissive" in v else {})} for k, v in MB["slots"].items()},
       "textures": {k: {"path": v["path"], "colorSpace": v["colorSpace"]} for k, v in MB["textureSets"]["T_GP007"].items()},
       "atlas": TU["atlas"], "lodDeviationMaxCm": LC["maxCm"], "lodSilhouetteXor": {k: v["xorFraction"] for k, v in SIL["sizes"].items()},
       "checks": {"cpu": "%d/%d" % (SUM["passed"], SUM["total"]), "criteria": {k: v["pass"] for k, v in SUM["criteria"].items()}, "blenderReimport": RB["pass"]},
       "notDone": C["visualWork"]["notRequired"] + ["GPU / Unreal verification", "runtime LOD thresholds", "moving-part collision"],
       "files": [{"path": f, "bytes": os.path.getsize(os.path.join(S, f)), "sha256": sha(os.path.join(S, f))} for f in FILES]}
json.dump(MAN, open(os.path.join(S, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
ALL = FILES + ["manifest.json"]
with open(os.path.join(S, "FILELIST.txt"), "w", encoding="utf-8", newline="\n") as fh:
    for f in ALL: fh.write("%s\t%d\n" % (f, os.path.getsize(os.path.join(S, f))))
with open(os.path.join(S, "SHA256SUMS.txt"), "w", encoding="utf-8", newline="\n") as fh:
    for f in ALL + ["FILELIST.txt"]: fh.write("%s  %s\n" % (sha(os.path.join(S, f)), f))
bad = [l for l in open(os.path.join(S, "SHA256SUMS.txt"), encoding="utf-8").read().splitlines() if sha(os.path.join(S, l[66:])) != l[:64]]
print("PACKAGE_P2", "files", len(ALL) + 2, "hash mismatches", len(bad), "SHA256SUMS", sha(os.path.join(S, "SHA256SUMS.txt")),
      "P1 untouched", sha(os.path.join(P1, "SHA256SUMS.txt")) == p1s, "notes untouched", sha(os.path.join(NOTES, "SHA256SUMS.txt")) == ns)
