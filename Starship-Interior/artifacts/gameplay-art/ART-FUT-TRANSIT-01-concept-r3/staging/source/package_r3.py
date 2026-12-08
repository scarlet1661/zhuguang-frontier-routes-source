# ART-FUT-TRANSIT-01 r3 (Claude): package the hardware-position concept revision into its own staging - copy boards / data / sources,
# re-verify the frozen deliveries file by file (006D r5, TRANSIT-01 r1 / r2, ART-GP-007 - never written), write manifest.json (concept-only,
# every dependency with its full SHA-256), FILELIST.json and SHA256SUMS.txt. Refuses to touch a sealed staging.
# Usage: python package_r3.py <r3 batch dir> <gameplay-art dir> <game root> <font ttf>
import sys, os, json, glob, shutil, hashlib, datetime, platform
B, GA, ROOT, FONT = sys.argv[1:5]; ST = os.path.join(B, "staging"); W = os.path.join(B, "work")
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""): h.update(ch)
    return h.hexdigest()
def rel(p, base=ST): return os.path.relpath(p, base).replace("\\", "/")
assert not os.path.exists(os.path.join(ST, "SHA256SUMS.txt")), "staging already sealed - make r4 instead"
def reverify(d):
    rows = [ln.split(None, 1) for ln in open(os.path.join(d, "SHA256SUMS.txt"), encoding="utf-8") if ln.strip()]
    bad = [f.strip() for h, f in rows if sha(os.path.join(d, f.strip())) != h]; assert not bad, (d, bad); return {"sha256sumsSha256": sha(os.path.join(d, "SHA256SUMS.txt")), "files": len(rows), "reverifiedAllMatch": True}
FROZEN = {"ART-GP-006D r5": "ART-GP-006D-qinghe-terrain-material/staging-r5", "ART-FUT-TRANSIT-01 r1": "ART-FUT-TRANSIT-01-concept/staging", "ART-FUT-TRANSIT-01 r2": "ART-FUT-TRANSIT-01-concept-r2/staging",
          "ART-GP-007 r1": "ART-GP-007-interceptor-concept/staging"}
frozen = {k: dict(reverify(os.path.join(GA, v)), deliveryDir="artifacts/gameplay-art/" + v) for k, v in FROZEN.items()}
os.makedirs(os.path.join(ST, "boards"), exist_ok=True); os.makedirs(os.path.join(ST, "data"), exist_ok=True); os.makedirs(os.path.join(ST, "source"), exist_ok=True)
for f in glob.glob(os.path.join(W, "out", "*.png")): shutil.copy2(f, os.path.join(ST, "boards", os.path.basename(f)))
for f in ("clearance-r3.json", "measurements-r3.csv", "visibility-r3.json"): shutil.copy2(os.path.join(W, "out", f), os.path.join(ST, "data", f))
shutil.copy2(os.path.join(W, "k01-inspect.json"), os.path.join(ST, "data", "k01-inspect.json"))
for f in glob.glob(os.path.join(B, "source", "*.py")): shutil.copy2(f, os.path.join(ST, "source", os.path.basename(f)))
CL = json.load(open(os.path.join(ST, "data", "clearance-r3.json"), encoding="utf-8"))
json.dump({"for": "Codex", "note": "the minimum engineering data that would turn the open items of this concept into checks", "items": CL["codexDataRequest"]},
          open(os.path.join(ST, "data", "codex-data-request.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
T1 = os.path.join(GA, "ART-FUT-TRANSIT-01-concept"); EV = os.path.join(ROOT, "Starship-Unreal-Lab", "Automation", "Evidence"); SRC = os.path.join(ROOT, "Starship-Unreal-Lab", "Plugins", "WayfarerRuntime", "Source", "WayfarerRuntime", "Private")
LOG = os.path.join(EV, "TransitPresentation-20261026", "20261026-214037-3c79156c", "integration.stdout.log")
deps = {"frozenDeliveries (re-verified file by file, unchanged)": frozen,
        "k01Source (read-only; never saved)": {"Starship-Unity-Lab/ArtSource/Exterior/KestrelExterior.blend": sha(os.path.join(ROOT, "Starship-Unity-Lab", "ArtSource", "Exterior", "KestrelExterior.blend")),
                                              "ART-FUT-TRANSIT-01-concept/work/k01_tris.npz (r1 dump_k01.py output)": sha(os.path.join(T1, "work", "k01_tris.npz")),
                                              "ART-FUT-TRANSIT-01-concept/work/k01.json (same dump)": sha(os.path.join(T1, "work", "k01.json"))},
        "r1 candidate boxes": {"ART-FUT-TRANSIT-01-concept/staging/hardware.json": sha(os.path.join(T1, "staging", "hardware.json"))},
        "ART-GP-007 turret candidates": {"ART-GP-007-interceptor-concept/staging/data/gp007-spec.json": sha(os.path.join(GA, "ART-GP-007-interceptor-concept", "staging", "data", "gp007-spec.json"))},
        "codexEvidenceRead (not re-run)": {"Automation/Evidence/TransitPresentation-20261026/20261026-214037-3c79156c/integration.stdout.log (SURFACE_HULL line)": sha(LOG)},
        "codexSourceRead (read-only)": {"WayfarerSurfacePort.cpp (ConfigureSurfaceHull, Floor rule ~line 58-62)": sha(os.path.join(SRC, "WayfarerSurfacePort.cpp")),
                                        "WayfarerMechanisms.cpp (LandingPose ~line 164)": sha(os.path.join(SRC, "WayfarerMechanisms.cpp")), "WayfarerGameRuntime.cpp (SetLanding before ConfigureSurfaceNavigation ~line 35-38)": sha(os.path.join(SRC, "WayfarerGameRuntime.cpp"))},
        "font (board text only, not shipped)": {os.path.basename(FONT): sha(FONT)}}
CAND = CL["candidates"]
man = {"schema": "claude-concept-manifest/1", "deliveryId": "ART-FUT-TRANSIT-01-concept-r3", "conceptOnly": True, "unrealVerified": False, "installable": False, "stage6Started": False,
       "phase6RuntimeBinding": None, "newRuntimeKeys": None, "main183ContractChanged": False, "task": "TRANSIT-01 hardware-position concept revision: ventral pod clearance risk, dorsal vs aft comparison",
       "generated": datetime.datetime.now().astimezone().isoformat(timespec="seconds"), "dependencies": deps,
       "tools": {"python": platform.python_version(), "numpy": __import__("numpy").__version__, "pillow": __import__("PIL").__version__, "blender": "5.2.2 LTS (read-only inspection, background, no render)", "gpu": "none", "windows": "none"},
       "candidates": {k: {"status": v["status"], "boxM": v["boxM"], "why": v["why"]} for k, v in CAND.items()},
       "recommendation": "JC-C2 (aft, between the drives, inside the current length and height) as the preferred candidate; JC-A2 (low dorsal fairing, best visibility) conditional on headroom (+0.282 m over the logged runtime top); JC-A2f in-envelope fallback (too flat); JC-B kept as not-recommended history",
       "files": {"boards": sorted(rel(f) for f in glob.glob(os.path.join(ST, "boards", "*.png"))), "data": sorted(rel(f) for f in glob.glob(os.path.join(ST, "data", "*"))), "source": sorted(rel(f) for f in glob.glob(os.path.join(ST, "source", "*.py")))},
       "changed": ["new r3 package only: candidate comparison, measurement table, boards, Codex data request"], "supersedes": {"ART-FUT-TRANSIT-01-concept-r2/staging/data/hardware-datums.json candidate status": "data/clearance-r3.json (r2 kept byte-identical)"},
       "unchanged": ["006D r5, TRANSIT-01 r1 / r2, ART-GP-007 (re-verified)", "K-01 hull outline, interior, ladders, landing gear, drives (read-only)", "gameplay, collision, saves, Unity, Unreal, MAIN-183 contract; stage-6 runtime keys null"],
       "verified": ["units / axes / gear pose read from the .blend (static, no animation data)", "candidate boxes vs export hull and conservative union (dense sampling, 2 cm margin)", "static overlaps with coarse mechanism boxes", "orthographic visibility estimate (CPU)"],
       "notVerified": ["actual landed pose / ground at surface pads and station berths", "mechanism sweeps (gear, bay doors, ladder, lift)", "which 01 / 01b reference parts the runtime ship carries", "berth / hangar headroom and length",
                       "drive plume / heat, radiator view factors", "interior spaces, services and access behind the aft face and under the spine", "real camera views and FOV"],
       "failures": ["inspection first looked for leg objects - the .blend hierarchy is flattened into names; grouped by node path",
                    "A2 first placed at y -9.25 / -9.0 against the radiator ribs only - it still sat over the aft radiator panel (y -10.05 .. -8.70); now from -8.35 (0.38 m clear)",
                    "an r3 reason claimed JC-A1 covers the radiator ribs - wrong (A1 starts at -8.5, the radiator ends at -8.70); corrected to 'adjacent'",
                    "the C1 label reused r2's 2.18 m (how far it sticks out behind the aft face); its embedment is 1.82 m - now computed",
                    "board reasons were cut at 46 characters - now wrapped by pixel width", "bottom-view comment had +x on the right; the view is mirrored, +x is on the left - labelled",
                    "an edit slip (trailing comment inside a one-line dict) dropped the shoulder-radiator entries - KeyError, line restored",
                    "the first r3 attempt (before the revised brief) used 'rejected' wording and a staging-r3 folder under r1 - moved to this batch, wording 'not recommended (history kept)' and '待Codex工程验证'",
                    "the old board script ran once with the new argument order and tried to create a folder at the GP-007 spec path - it stopped with FileExistsError before writing; GP-007 re-verified unchanged",
                    "the comparison crashed on aft candidates (no hull under them) - an aft-face datum was added"],
       "suggestions": ["choose between C2 and A2 only after D1 / D4 / D5 of data/codex-data-request.json", "if A2: decide the use of the 01b dorsal panel n01763 first (A2 sits on it)",
                       "keep the jump core a display piece until the stage-6 rule sample fixes capacity / power; do not let a candidate box drive a mount point"]}
json.dump(man, open(os.path.join(ST, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
files = sorted(f for f in glob.glob(os.path.join(ST, "**", "*"), recursive=True) if os.path.isfile(f) and os.path.basename(f) not in ("SHA256SUMS.txt", "FILELIST.json") and "__pycache__" not in f)
json.dump({"delivery": man["deliveryId"], "generated": man["generated"], "count": len(files), "files": [{"file": rel(f), "sha256": sha(f), "bytes": os.path.getsize(f)} for f in files]},
          open(os.path.join(ST, "FILELIST.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
allf = files + [os.path.join(ST, "FILELIST.json")]
open(os.path.join(ST, "SHA256SUMS.txt"), "w", encoding="utf-8").write("".join("%s  %s\n" % (sha(f), rel(f)) for f in allf)); print("PACKAGE_R3_OK", len(allf))
