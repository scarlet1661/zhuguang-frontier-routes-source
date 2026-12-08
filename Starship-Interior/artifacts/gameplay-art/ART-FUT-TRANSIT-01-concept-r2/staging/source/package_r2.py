# ART-FUT-TRANSIT-01 r2 (Claude, MAIN-182 item 6 / MAIN-183): package the concept r2 into its own staging - copy the work outputs and sources,
# re-verify TRANSIT-01 r1 and both NAV-01 packages file by file (never written), write manifest.json (schema, concept-only, every dependency
# with its full SHA-256), FILELIST.json and SHA256SUMS.txt. Usage: python package_r2.py <batch dir> <gameplay-art dir> <Unreal Evidence dir> <font ttf>
import sys, os, json, glob, shutil, hashlib, datetime, platform
B, GA, EV, FONT = sys.argv[1:5]; ST = os.path.join(B, "staging"); W = os.path.join(B, "work", "out")
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""): h.update(ch)
    return h.hexdigest()
def rel(p, base=ST): return os.path.relpath(p, base).replace("\\", "/")
assert not os.path.exists(os.path.join(ST, "SHA256SUMS.txt")), "staging already sealed - make r3 instead"
def reverify(d):
    rows = [ln.split(None, 1) for ln in open(os.path.join(d, "SHA256SUMS.txt"), encoding="utf-8") if ln.strip()]
    bad = [f.strip() for h, f in rows if sha(os.path.join(d, f.strip())) != h]; assert not bad, (d, bad); return {"sha256sumsSha256": sha(os.path.join(d, "SHA256SUMS.txt")), "files": len(rows), "reverifiedAllMatch": True}
R1 = os.path.join(GA, "ART-FUT-TRANSIT-01-concept", "staging"); N1 = os.path.join(GA, "ART-FUT-NAV-01-concept", "staging"); N2 = os.path.join(GA, "ART-FUT-NAV-01-concept-r2", "staging")
for sub in ("boards", "layers", "masks", "data"):
    for f in glob.glob(os.path.join(W, sub, "*")): os.makedirs(os.path.join(ST, sub), exist_ok=True); shutil.copy2(f, os.path.join(ST, sub, os.path.basename(f)))
os.makedirs(os.path.join(ST, "source"), exist_ok=True)
for f in glob.glob(os.path.join(B, "source", "*.py")): shutil.copy2(f, os.path.join(ST, "source", os.path.basename(f)))
ICONS = ["nav_assist", "nav_q_charge", "nav_q_cruise", "nav_q_exit", "nav_approach", "nav_q_interrupted", "nav_manual"]
def icon(k):
    for root, tag in ((N2, "ART-FUT-NAV-01-concept-r2/staging"), (N1, "ART-FUT-NAV-01-concept/staging")):
        p = os.path.join(root, "icons", "64", k + ".png")
        if os.path.exists(p): return tag + "/icons/64/%s.png" % k, sha(p)
CAP = os.path.join(EV, "ShippingAcceptance", "20261026-160235-7b448f62"); T1W = os.path.join(GA, "ART-FUT-TRANSIT-01-concept", "work"); BLEND = os.path.join(GA, "..", "..", "..", "Starship-Unity-Lab", "ArtSource", "Exterior", "KestrelExterior.blend")
deps = {"transit01R1": dict(reverify(R1), deliveryDir="artifacts/gameplay-art/ART-FUT-TRANSIT-01-concept/staging", usedFiles={f: sha(os.path.join(R1, f)) for f in ("frames.json", "effect-spec.json", "hardware.json", "frames/J1_lane_approach.png", "frames/J2_window_align.png")}),
        "nav01R1": dict(reverify(N1), deliveryDir="artifacts/gameplay-art/ART-FUT-NAV-01-concept/staging"), "nav01R2": dict(reverify(N2), deliveryDir="artifacts/gameplay-art/ART-FUT-NAV-01-concept-r2/staging"),
        "navIconsReferenced (r2 where it has the key, else r1)": dict(icon(k) for k in ICONS),
        "main173Captures (layout reference only, historical)": {"ShippingAcceptance/20261026-160235-7b448f62/" + f: sha(os.path.join(CAP, f)) for f in ("stellar-10-03.png", "stellar-11-04.png")},
        "codexContracts": {"TransitConcept-20261026/presentation-contract.json (MAIN-182)": sha(os.path.join(EV, "TransitConcept-20261026", "presentation-contract.json")),
                           "TransitConcept-20261026/review.json (MAIN-182)": sha(os.path.join(EV, "TransitConcept-20261026", "review.json")),
                           "TransitPresentation-20261026/presentation-contract.json (MAIN-183)": sha(os.path.join(EV, "TransitPresentation-20261026", "presentation-contract.json"))},
        "k01Source (read-only)": {"Starship-Unity-Lab/ArtSource/Exterior/KestrelExterior.blend": sha(os.path.abspath(BLEND)),
                                  "ART-FUT-TRANSIT-01-concept/work/k01_tris.npz (dump by r1 source/dump_k01.py; work file, not shipped)": sha(os.path.join(T1W, "k01_tris.npz")),
                                  "ART-FUT-TRANSIT-01-concept/work/k01.json (same dump)": sha(os.path.join(T1W, "k01.json"))},
        "font (board text only, not shipped)": {os.path.basename(FONT): sha(FONT)}}
HUD = json.load(open(os.path.join(ST, "data", "hud-protection-reference.json"), encoding="utf-8")); HWD = json.load(open(os.path.join(ST, "data", "hardware-datums.json"), encoding="utf-8"))
man = {"schema": "claude-concept-manifest/1", "deliveryId": "ART-FUT-TRANSIT-01-concept-r2", "conceptOnly": True, "installable": False, "unrealVerified": False, "gpuVerified": False,
       "phase6RuntimeBinding": None, "newRuntimeKeys": None, "task": "MAIN-182 (six fixes) + MAIN-183 (map onto the read-only TransitPresentation contract)",
       "generated": datetime.datetime.now().astimezone().isoformat(timespec="seconds"), "dependencies": deps,
       "tools": {"python": platform.python_version(), "numpy": __import__("numpy").__version__, "pillow": __import__("PIL").__version__, "gpu": "none", "windows": "none"},
       "main182Items": {"1 HUD": ["boards/TRANSIT-01-r2-hud-cockpit.png", "boards/TRANSIT-01-r2-hud-external.png", "data/hud-protection-reference.json", "masks/*_ref.png"],
                        "2 states": ["boards/TRANSIT-01-r2-state-cases.png", "data/state-cases.json", "boards/TRANSIT-01-r2-timeline.png"],
                        "3 machine fields": ["data/frames-r2.json", "data/effect-spec-r2.json"],
                        "4 luminance / layers / curves": ["data/effect-spec-r2.json (measurement)", "data/time-curves.json", "layers/*.png", "boards/TRANSIT-01-r2-transition-frames.png", "boards/TRANSIT-01-r2-timeline.png"],
                        "5 hardware datums": ["boards/TRANSIT-01-r2-hardware-datums.png", "data/hardware-datums.json"], "6 delivery": ["manifest.json", "FILELIST.json", "SHA256SUMS.txt"]},
       "files": {"boards": sorted(rel(f) for f in glob.glob(os.path.join(ST, "boards", "*.png"))), "layers": sorted(rel(f) for f in glob.glob(os.path.join(ST, "layers", "*.png"))),
                 "masks": sorted(rel(f) for f in glob.glob(os.path.join(ST, "masks", "*.png"))), "data": sorted(rel(f) for f in glob.glob(os.path.join(ST, "data", "*.json"))), "source": sorted(rel(f) for f in glob.glob(os.path.join(ST, "source", "*.py")))},
       "supersedes": {"ART-FUT-TRANSIT-01-concept/staging/frames.json": "data/frames-r2.json", "ART-FUT-TRANSIT-01-concept/staging/effect-spec.json": "data/effect-spec-r2.json",
                      "ART-FUT-TRANSIT-01-concept/staging/hardware.json notes": "data/hardware-datums.json (r1 files kept byte-identical)"},
       "unchanged": ["r1 storyboards, frames and boards (not redrawn)", "cold radial quantum vs warm longitudinal lane-jump direction", "NAV-01 icons", "gameplay, navigation states, collision, interior, ladders, saves, source projects, Unreal / Unity"],
       "keyNumbers": {"hudWidgetDeltaL": {k: v["cruiseP05"]["correct (standard tier)"]["hudWidgets"]["deltaLmean"] for k, v in HUD["layouts"].items()},
                      "cruiseTiersPermittedArea": {k: v["cruiseP05"]["tiersPermittedArea"] for k, v in HUD["layouts"].items()},
                      "hardware": {k: v for k, v in HWD.items() if k.startswith("JC")}},
       "verified": ["r1 / NAV-01 r1 / NAV-01 r2 re-verified file by file", "HUD widget areas get 0 added luminance in the correct composites (CPU, on historical captures)", "every stage-6 runtimePhase is null in frames-r2.json"],
       "pending": ["real Slate / DPI masks, cockpit-glass mask and ship occluder in Unreal", "GPU luminance per the definition, exposure lock, flicker / fade timing, comfort of the streak density", "the landed gear pose and real ground clearance",
                   "berth / hangar envelopes for JC-A and JC-C", "whether a comfort option (low / off) is added at all"],
       "suggestions": ["take the standard tier as default candidate (r1 density measures 2-3 x brighter)", "measure with exposure locked; keep auto-exposure from reading the effect layer",
                       "JC-B as drawn reaches the inferred ground plane - if the reference pose is the landed one, drop JC-B or shrink it before any rule sample"]}
json.dump(man, open(os.path.join(ST, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
files = sorted(f for f in glob.glob(os.path.join(ST, "**", "*"), recursive=True) if os.path.isfile(f) and os.path.basename(f) not in ("SHA256SUMS.txt", "FILELIST.json") and "__pycache__" not in f)
json.dump({"delivery": man["deliveryId"], "generated": man["generated"], "count": len(files), "files": [{"file": rel(f), "sha256": sha(f), "bytes": os.path.getsize(f)} for f in files]},
          open(os.path.join(ST, "FILELIST.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
allf = files + [os.path.join(ST, "FILELIST.json")]
open(os.path.join(ST, "SHA256SUMS.txt"), "w", encoding="utf-8").write("".join("%s  %s\n" % (sha(f), rel(f)) for f in allf)); print("PACKAGE_R2_OK", len(allf))
