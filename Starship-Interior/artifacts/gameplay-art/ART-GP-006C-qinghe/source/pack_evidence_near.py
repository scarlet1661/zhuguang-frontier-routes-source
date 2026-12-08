# ART-GP-006C (Claude, MAIN-176 items 1-2): assemble evidence-near, a supplement NEXT TO the delivered near pack and its previews (neither
# is modified). Re-checks both of their SHA256SUMS first and records the SHA of each dependency; copies the generator's exact element map
# (scratch rebuild, proven identical to the delivered pack by near_evidence.py), flattens the triangle -> element -> proposal map and the
# 144 decoration triangles into CSV, adds the per-view render parameters (recorded by render_params_dump.py) joined with each preview's
# SHA-256 and the camera target from the render script, then writes manifest.json, FILELIST.json and SHA256SUMS.txt for this folder only.
# Usage: python pack_evidence_near.py <ART-GP-006C-qinghe dir> <scratch rebuild staging>
import sys, os, json, glob, shutil, hashlib, datetime, csv, re
ROOT, SCR = sys.argv[1:3]; OUT = os.path.join(ROOT, "evidence-near"); D = os.path.join(OUT, "data"); SN, PN = os.path.join(ROOT, "staging-near"), os.path.join(ROOT, "previews-near")
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
def sums(d):
    rows = [ln.split(None, 1) for ln in open(os.path.join(d, "SHA256SUMS.txt"), encoding="utf-8") if ln.strip()]
    bad = [f.strip() for h, f in rows if sha(os.path.join(d, f.strip())) != h]; assert not bad, (d, bad)
    return {f.strip(): h for h, f in rows}
SNS, PNS = sums(SN), sums(PN)
EV = json.load(open(os.path.join(D, "element-triangle-proposal-map.json"), encoding="utf-8")); assert EV["passed"] and EV["reproduction"]["allIdentical"]
assert EV["delivered"]["sha256sumsSha256"] == sha(os.path.join(SN, "SHA256SUMS.txt")) and EV["delivered"]["manifestSha256"] == sha(os.path.join(SN, "manifest.json"))
shutil.copy2(os.path.join(SCR, "data", "element-map.json"), os.path.join(D, "element-map.json"))
with open(os.path.join(D, "element-triangle-ranges.csv"), "w", encoding="utf-8", newline="") as fh:
    w = csv.writer(fh); w.writerow(["lodObject", "element", "role", "triangleRanges", "faceRanges", "ownProposals", "solidTrianglesInOwnProposal"])
    for on, l in EV["lods"].items():
        ids = l["proposalIds"]; tp = l["triangleProposal"]
        for e in l["elements"]:
            tri = [t for a, b in e["triangleRanges"] for t in range(a, b)]
            w.writerow([on, e["id"], e["role"], " ".join("%d-%d" % (a, b - 1) for a, b in e["triangleRanges"]), " ".join("%d-%d" % (a, b - 1) for a, b in e["faceRanges"]),
                        " ".join(e["proposals"]), "%d/%d" % (sum(tp[t] >= 0 for t in tri), len(tri)) if e["role"] == "solid" else "decoration"])
with open(os.path.join(D, "decoration-triangles.csv"), "w", encoding="utf-8", newline="") as fh:
    w = csv.writer(fh); w.writerow(["lodObject", "triangle", "fbxPolygon", "element", "parent", "corner0_m", "corner1_m", "corner2_m", "maxOutsideNearestProposalM", "reason"])
    for on, l in EV["lods"].items():
        for d in l["decoration"]: w.writerow([on, d["triangle"], d["face"], d["element"], d["parent"], *d["key"].split(";"), d["maxOutsideNearestProposalM"], d["reason"]])
RP = json.load(open(os.path.join(D, "preview-render-params.json"), encoding="utf-8"))
src = open(os.path.join(PN, "source", "render_qinghe.py"), encoding="utf-8").read()
ns = {}; exec(re.search(r"^EYE = .*?\]\n", src, re.S | re.M).group(0), ns)                      # the literal camera list of the render script
TGT = {n: t for n, _, t, _ in ns["VIEWS"]}; m = re.search(r'shoot\("overview_lod1", (\(.*?\)), (\(.*?\)), (\d+)\)', src); TGT["overview_lod1"] = eval(m.group(2))
with open(os.path.join(D, "preview-views.csv"), "w", encoding="utf-8", newline="") as fh:
    w = csv.writer(fh); w.writerow(["file", "previewSha256", "cameraBlenderM", "targetBlenderM", "cameraRotationEulerDeg", "horizontalFovDeg", "resolution", "samples", "denoise", "viewTransform", "look", "exposure", "gamma"])
    for v in RP["views"]:
        n = v["file"][:-4]; w.writerow([v["file"], PNS["previews/" + v["file"]], " ".join("%g" % c for c in v["cameraLocationM"]), " ".join("%g" % c for c in TGT[n]), " ".join("%g" % c for c in v["cameraRotationEulerDeg"]),
                                        v["fovDeg"], "%dx%d" % tuple(v["resolution"][:2]), v["samples"], v["denoise"], v["viewTransform"], v["look"], v["exposure"], v["gamma"]])
os.makedirs(os.path.join(OUT, "source"), exist_ok=True)
for s in ("near_evidence.py", "render_params_dump.py", "pack_evidence_near.py", "build_qinghe.py", "proxy_tools.py", "exact_hull.py", "coplanar_raw_ref.py"):
    shutil.copy2(os.path.join(ROOT, "source", s), os.path.join(OUT, "source", s))
T = EV["totals"]
man = {"schemaVersion": 1, "deliveryId": "ART-GP-006C-qinghe-near-evidence-r1", "task": "MAIN-176 items 1-2: exact element / triangle / collision-proposal evidence and preview render parameters for the delivered near pack",
       "status": "supplement for Codex review; adds no geometry, changes no delivered file",
       "dependsOn": [{"path": "staging-near", "deliveryId": "ART-GP-006C-qinghe-near-r1", "manifestSha256": sha(os.path.join(SN, "manifest.json")), "sha256sumsSha256": sha(os.path.join(SN, "SHA256SUMS.txt")), "files": len(SNS), "reverifiedAllMatch": True},
                     {"path": "previews-near", "sha256sumsSha256": sha(os.path.join(PN, "SHA256SUMS.txt")), "files": len(PNS), "reverifiedAllMatch": True}],
       "results": {"solidFacilityTriangles": T["solidTriangles"], "solidInOwnElementProposal": T["solidCoveredByOwnElement"], "solidOnlyInOtherElementProposal": T["solidCoveredOnlyByOtherElement"],
                   "solidUncovered": T["solidUncovered"], "decorationTriangles": T["decorationTriangles"], "decorationElements": ["work_tower_windows (GrainElevator LOD0 and LOD1, 72 triangles each)"],
                   "terrain": "4 chunks, each covered by its own triangleSurface proposal made of the very triangles of the chunk (no mapping needed)",
                   "correction": "staging-near verify-006c.json reported decorationBounds 60 per GrainElevator LOD (bounds exclusion); the exact element map gives 72 per LOD - 12 window triangles lie inside the tower proxy and were counted there"},
       "unverified": ["Unreal import / native collision of the near pack", "whether Codex accepts the window decoration (0.15 m proud of the tower proxy, lowest at z 4.68 m)", "GPU / in-engine appearance; the previews are Blender Cycles CPU only"],
       "generated": datetime.datetime.now().astimezone().isoformat(timespec="seconds")}
json.dump(man, open(os.path.join(OUT, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
files = sorted(f for f in glob.glob(os.path.join(OUT, "**", "*"), recursive=True) if os.path.isfile(f) and os.path.basename(f) not in ("SHA256SUMS.txt", "FILELIST.json") and "__pycache__" not in f)
rel = lambda f: os.path.relpath(f, OUT).replace("\\", "/")
json.dump({"supplement": "evidence-near", "delivery": man["deliveryId"], "count": len(files), "files": [{"file": rel(f), "sha256": sha(f), "bytes": os.path.getsize(f)} for f in files]},
          open(os.path.join(OUT, "FILELIST.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
allf = files + [os.path.join(OUT, "FILELIST.json")]
open(os.path.join(OUT, "SHA256SUMS.txt"), "w", encoding="utf-8").write("".join("%s  %s\n" % (sha(f), rel(f)) for f in allf))
print("EVIDENCE_NEAR_OK", len(allf))
