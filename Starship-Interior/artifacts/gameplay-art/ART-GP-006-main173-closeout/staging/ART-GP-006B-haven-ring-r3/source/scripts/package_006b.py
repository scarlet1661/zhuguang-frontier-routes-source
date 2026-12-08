# ART-GP-006B (Claude): assemble the staging delivery (previews, drawn sections, boards, scripts) and write manifest.json with the
# production-handoff.json fields (same schema as ART-GP-006A), then SHA256SUMS.txt over everything in staging. Earlier
# deliveries are only read.
# Usage: python package_006b.py <batch dir> <unreal lab root>
import sys, os, json, glob, shutil, hashlib, datetime
ROOT, LAB = sys.argv[1:3]; ST = os.path.join(ROOT, "staging"); W = os.path.join(ROOT, "work")
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""): h.update(ch)
    return h.hexdigest()
def rel(p): return os.path.relpath(p, ST).replace("\\", "/")
for d in ("previews", "boards", os.path.join("source", "scripts")): os.makedirs(os.path.join(ST, d), exist_ok=True)
RV = json.load(open(os.path.join(W, "renders", "renders.json"))); DRAWN = json.load(open(os.path.join(W, "drawn", "drawn.json")))
for v in RV["views"]: shutil.copy2(os.path.join(W, "renders", v + ".png"), os.path.join(ST, "previews"))
for v in DRAWN: shutil.copy2(os.path.join(W, "drawn", v + ".png"), os.path.join(ST, "previews"))
RV["drawnFromObj"] = DRAWN; json.dump(RV, open(os.path.join(ST, "data", "renders.json"), "w"), indent=1)
for f in glob.glob(os.path.join(W, "boards", "*.png")): shutil.copy2(f, os.path.join(ST, "boards"))
for f in glob.glob(os.path.join(ROOT, "source", "*.py")): shutil.copy2(f, os.path.join(ST, "source", "scripts"))
B = json.load(open(os.path.join(ST, "data", "build.json"), encoding="utf-8")); CK = json.load(open(os.path.join(ST, "data", "check-006b.json"), encoding="utf-8"))
FV = json.load(open(os.path.join(ST, "data", "fbx-verify.json"), encoding="utf-8")); PX = json.load(open(os.path.join(ST, "data", "collision_proposals.json")))
CTP = os.path.join(LAB, "SourceData", "StellarEnvironment168", "contract.json"); HOP = os.path.join(LAB, "SourceData", "StellarEnvironment168", "production-handoff.json")
CT = json.loads(open(CTP, "rb").read().decode("utf-8-sig")); HO = json.loads(open(HOP, "rb").read().decode("utf-8-sig"))
assert HO["coordinateContractSha256"] == sha(CTP), "contract changed since the handoff"
A_MAN = os.path.join(ROOT, "..", "ART-GP-006A-haven", "staging", "manifest.json")
parts = []
for p in B["pieces"]:
    mp = next(m for m in B["collisionMap"] if m["part"] == p["id"]); l0 = next(l for l in p["lods"] if l["lod"] == 0)
    els = [{k: e[k] for k in ("id", "collisionRole", "strategy", "collisionIds", "boundsSiteM") if k in e} | ({"noCollisionReason": e["noCollisionReason"], "parent": e["parent"],
            "maxProudOfSolidProxiesM": e["maxProudOfSolidProxiesM"]} if e["collisionRole"] == "decoration" else {"coverage": e.get("coverage")}) for e in mp["elements"]]
    parts.append({"id": p["id"], "siteId": p["siteId"], "sourceFrame": p["sourceFrame"], "function": p["function"],
                  "fbxFile": l0["fbxFile"], "fbxSha256": l0["fbxSha256"], "reviewObjFile": l0["reviewObjFile"], "reviewObjSha256": l0["reviewObjSha256"],
                  "sourceToSiteMatrix": p["sourceToSiteMatrix"], "sourceToSiteMatrixNote": p["sourceToSiteMatrixNote"], "pivotSiteM": p["pivotSiteM"], "pivotUeCm": p["pivotUeCm"],
                  "fbxConvention": p["fbxConvention"], "boundsSiteM": l0["boundsSiteM"], "triangleCount": l0["triangleCount"], "materialSlots": p["materialSlots"],
                  "lods": [{k: l[k] for k in ("lod", "fbxFile", "fbxSha256", "reviewObjFile", "reviewObjSha256", "triangleCount", "vertexCount", "materialSlots", "boundsSiteM", "boundsLocalUeCm")} for l in p["lods"]],
                  "lodNote": "LOD1 vertices are a subset of LOD0 (angles halved); switch distances are engineering-owned; same pivot, placement and named slots",
                  "renderCollision": p["renderCollision"], "collisionRole": "solid", "collisionRoleNote": "part is a reachable structure; glow elements are listed as decoration with a reason",
                  "collisionIds": sorted({c for e in mp["elements"] for c in e["collisionIds"]}), "elements": els, "lodCoverage": mp["lodCoverage"], "sockets": {}})
VMAP = {"far_station": "same-view approach (far, whole station)", "ring_front": "ring face along the transit axis", "habitat_close": "habitat block close view", "hub_close": "hub close view",
        "spine_root": "spine root at the heavy-berth wall (clearance over the 006A cradle)", "spine_node": "spine node collar", "mast": "far mast", "above": "top", "underside": "station underside",
        "lod0_far": "LOD0 far", "lod1_far": "LOD1 far", "collision_ring": "collision proposals over LOD0", "collision_spine_root": "collision proposals over LOD0", "piece_map": "piece map",
        "piece_map_ring": "piece map (ring face)", "section_y000": "1:1 section y = 0 (drawn from the review OBJs)", "section_x1050": "1:1 section x = 1050 (hub)",
        "detail_tube_top": "1:1 tube profile detail at the ring top", "detail_spine_root": "1:1 spine root detail with the measured cradle clearance"}
man = {"schemaVersion": 1, "deliveryId": "ART-GP-006B-haven-ring-r1", "task": "ART-GP-006 / MAIN-169 remaining order #1: haven spine and ring sectors",
       "status": "review-only", "statusNote": "staged for Codex review; NOT installed; nothing written to Unreal Content, Unity or saves",
       "generated": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
       "coordinateContract": "Starship-Unreal-Lab/SourceData/StellarEnvironment168/contract.json", "coordinateContractRevision": CT["revision"], "coordinateContractSha256": sha(CTP),
       "productionHandoff": "Starship-Unreal-Lab/SourceData/StellarEnvironment168/production-handoff.json", "productionHandoffSha256": sha(HOP),
       "companionSlices": [{"deliveryId": "ART-GP-006A-haven-near-r1", "path": "../ART-GP-006A-haven/staging", "manifestSha256": sha(A_MAN), "relation": "same site and frame; read-only context and cross-slice checks"}],
       "sites": [{"id": "haven", "sourceFrame": "station165", "units": "Blender metres (site-local); UE centimetres", "blenderToUnrealCm": CT["frames"]["station165"]["blenderToUnrealCm"],
                  "blenderToGameplay": CT["frames"]["station165"]["blenderToGameplay"], "origin": "ship reference point in the original hangar (unchanged)",
                  "designChangeFromConcept": B["spine"]}],
       "parts": parts, "materials": B["materials"], "textures": [], "texturesNote": "parameter materials only (same slot names / values as ART-GP-006A); UV0 box projection, 4 m per unit",
       "collisionProposals": {"file": "data/collision_proposals.json", "sha256": sha(os.path.join(ST, "data", "collision_proposals.json")), "obj": "data/collision_proposals.obj",
                              "objSha256": sha(os.path.join(ST, "data", "collision_proposals.obj")), "count": len(PX), "byShape": {s: sum(1 for r in PX if r["shape"] == s) for s in ("box", "convex")},
                              "format": "id, name, partIds, elementId, shape box (centre / half / axisX / axisZ) or convex (pointsSiteM), units m, sourceFrame station165",
                              "rules": ["ring tube + glazed bands: convex hulls of 11.25 deg sectors (8 per arc); the ring hole and the spoke openings stay open",
                                        "each braced spine / mast truss: one convex envelope along its own axis; the K-01 frontal section (5.75 x 12.84 m) fits no braced panel",
                                        "collars, mast head, spokes, habitat blocks: own OBB; hub drum, hub band, beacon: convex hulls; no padding",
                                        "decoration: habitat window plates (glow), reason + measured proud distance per element"]},
       "sourceFiles": [{"file": rel(f), "sha256": sha(f)} for f in sorted(glob.glob(os.path.join(ST, "source", "**", "*"), recursive=True)) if os.path.isfile(f)],
       "views": [{"id": v, "file": "previews/%s.png" % v, "handoffView": VMAP.get(v, v)} for v in RV["views"] + DRAWN] + [{"id": "board1", "file": "boards/v006B-1-views.png"}, {"id": "board2", "file": "boards/v006B-2-technical.png"}],
       "checks": {"fbxReadBack": {"passed": FV["passed"], "file": "data/fbx-verify.json"}, "deliveredFiles": {"passed": CK["passed"], "file": "data/check-006b.json"},
                  "coplanarFloat64AllOrientations": {k: v["positiveAreaPairs"] for k, v in B["coplanarFloat64"].items()},
                  "coplanarRawFbxHorizontal": {k: v["positiveAreaPairs"] for k, v in CK["coplanarRawFbx"].items()}, "vertexCoverage": CK["vertexCoverageAllLods"],
                  "scope": "CPU geometry only: frozen keep-out volumes (contract r2) + fixed-orientation whole-hull translation along the haven departure polyline (Codex stellar_geometry); "
                           "cross-slice coplanar checks with ART-GP-006A; not Unreal import, engine collision response, rotation / mechanism sweeps, GPU or LOD switching"},
       "acceptanceState": "artist identity verified; CPU geometry self-checked - awaiting Codex review"}
json.dump(man, open(os.path.join(ST, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
files = sorted(f for f in glob.glob(os.path.join(ST, "**", "*"), recursive=True) if os.path.isfile(f) and not f.endswith(("SHA256SUMS.txt", ".blend1")) and "__pycache__" not in f)
open(os.path.join(ST, "SHA256SUMS.txt"), "w", encoding="utf-8").write("".join("%s  %s\n" % (sha(f), rel(f)) for f in files))
print("PACKAGE_006B_OK files", len(files), {d: sum(1 for f in files if rel(f).startswith(d + "/")) for d in ("fbx", "obj", "data", "source", "previews", "boards")})
