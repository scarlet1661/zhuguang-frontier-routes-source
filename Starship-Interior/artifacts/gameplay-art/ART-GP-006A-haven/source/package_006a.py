# ART-GP-006A (Claude): assemble the staging delivery - previews, boards, scripts - and write manifest.json with the fields that
# production-handoff.json requires (schemaVersion, coordinateContractSha256, deliveryId, status, sites, parts, materials,
# textures, collisionProposals, sourceFiles, views; per part id / siteId / sourceFrame / fbxFile / fbxSha256 / reviewObjFile /
# reviewObjSha256 / sourceToSiteMatrix / boundsSiteM / triangleCount / materialSlots / lods / collisionRole / collisionIds /
# noCollisionReason), then SHA256SUMS.txt over everything in staging. Never touches earlier deliveries.
# Usage: python package_006a.py <batch dir> <unreal lab root>
import sys, os, json, glob, shutil, hashlib, datetime
ROOT, LAB = sys.argv[1:3]; ST = os.path.join(ROOT, "staging"); W = os.path.join(ROOT, "work")
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""): h.update(ch)
    return h.hexdigest()
def rel(p): return os.path.relpath(p, ST).replace("\\", "/")
for d in ("previews", "boards", os.path.join("source", "scripts")): os.makedirs(os.path.join(ST, d), exist_ok=True)
RV = json.load(open(os.path.join(W, "renders-v3", "renders.json"))); DRAWN = json.load(open(os.path.join(W, "drawn", "drawn.json")))
for v in RV["views"]: shutil.copy2(os.path.join(W, "renders-v3", v + ".png"), os.path.join(ST, "previews"))
for v in DRAWN: shutil.copy2(os.path.join(W, "drawn", v + ".png"), os.path.join(ST, "previews"))
RV["drawnFromObj"] = DRAWN; json.dump(RV, open(os.path.join(ST, "data", "renders.json"), "w"), indent=1)
for f in glob.glob(os.path.join(W, "boards", "*.png")): shutil.copy2(f, os.path.join(ST, "boards"))
for f in glob.glob(os.path.join(ROOT, "source", "*.py")): shutil.copy2(f, os.path.join(ST, "source", "scripts"))
B = json.load(open(os.path.join(ST, "data", "build.json"), encoding="utf-8")); CK = json.load(open(os.path.join(ST, "data", "check-006a.json"), encoding="utf-8"))
FV = json.load(open(os.path.join(ST, "data", "fbx-verify.json"), encoding="utf-8")); PX = json.load(open(os.path.join(ST, "data", "collision_proposals.json")))
CTP = os.path.join(LAB, "SourceData", "StellarEnvironment168", "contract.json"); HOP = os.path.join(LAB, "SourceData", "StellarEnvironment168", "production-handoff.json")
CT = json.loads(open(CTP, "rb").read().decode("utf-8-sig")); HO = json.loads(open(HOP, "rb").read().decode("utf-8-sig"))
assert HO["coordinateContractSha256"] == sha(CTP), "contract changed since the handoff"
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
                  "lodNote": "LOD switch distances are engineering-owned (screen size / GPU); every LOD shares the pivot, placement and named slots",
                  "renderCollision": p["renderCollision"], "collisionRole": "solid",
                  "collisionRoleNote": "part is a reachable structure; its glow / lettering elements are listed as decoration with a reason",
                  "collisionIds": sorted({c for e in mp["elements"] for c in e["collisionIds"]}), "elements": els, "lodCoverage": mp["lodCoverage"], "sockets": p["sockets"]})
views = json.load(open(os.path.join(ST, "data", "renders.json")))
VMAP = {"approach": "same-view approach", "far_approach": "same-view approach (far)", "approach_chase": "chase on the approach line (docked chase inside the shut, unlit hangar snapshot is not renderable)",
        "apron_eye": "eye height at the hangar mouth apron (outside the protected box), oblique to the wall",
        "groupB_close": "berth / service close view", "side_rear": "side/rear", "underside": "station underside", "plan_z45": "top: 1:1 plan slices (z 45 / 35.6) + keepout overlay (drawn from the review OBJs)",
        "section_x000": "1:1 near section x = 0 (berth 07; drawn from the review OBJs)", "section_x140": "1:1 near section x = 140 (maintenance group)", "section_x256": "1:1 near section x = 256 (heavy group)",
        "lod0_far": "LOD0 at ~1.2 km", "lod1_far": "LOD1 at ~1.2 km",
        "collision_groupB": "collision proposals over LOD0", "collision_approach": "collision proposals over LOD0", "piece_map": "piece map", "piece_map_far": "piece map (far)"}
man = {"schemaVersion": 1, "deliveryId": "ART-GP-006A-haven-near-r1", "task": "ART-GP-006 / MAIN-169 first engineering slice (haven near berth groups + repair cradle)",
       "status": "review-only", "statusNote": "staged for Codex review; NOT installed; nothing written to Unreal Content, Unity or saves",
       "generated": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
       "coordinateContract": "Starship-Unreal-Lab/SourceData/StellarEnvironment168/contract.json", "coordinateContractRevision": CT["revision"], "coordinateContractSha256": sha(CTP),
       "productionHandoff": "Starship-Unreal-Lab/SourceData/StellarEnvironment168/production-handoff.json", "productionHandoffSha256": sha(HOP),
       "sites": [{"id": "haven", "sourceFrame": "station165", "units": "Blender metres (site-local); UE centimetres", "blenderToUnrealCm": CT["frames"]["station165"]["blenderToUnrealCm"],
                  "blenderToGameplay": CT["frames"]["station165"]["blenderToGameplay"], "origin": "ship reference point in the original hangar (unchanged)",
                  "preserved": ["original 07 hangar assembly (nodes, geometry, signs, door / stair / cargo animation, interaction, collision) - not in this delivery",
                                "both original corridors", "existing signs: the berth-07 boards are blank mounting panels with sockets; digits / state stay runtime-drawn"],
                  "notInThisSlice": ["haven spine and ring sectors (next slice; shown grey as concept context only)"]}],
       "parts": parts, "materials": B["materials"], "textures": [], "texturesNote": "parameter materials only (no texture files); UV0 is a box projection, 4 m per unit, for later tiling panels",
       "collisionProposals": {"file": "data/collision_proposals.json", "sha256": sha(os.path.join(ST, "data", "collision_proposals.json")), "obj": "data/collision_proposals.obj",
                              "objSha256": sha(os.path.join(ST, "data", "collision_proposals.obj")), "count": len(PX), "byShape": {s: sum(1 for r in PX if r["shape"] == s) for s in ("box", "convex")},
                              "format": "id, name, partIds, elementId, shape box (centre / half / axisX / axisZ) or convex (pointsSiteM), units m, sourceFrame station165",
                              "rules": ["boxes / beams / panels: the primitive's own OBB; spheres and cylinders: convex hull of their vertices; no padding",
                                        "braced truss (cradle link): one convex envelope along the truss, K-01 frontal section (5.75 x 12.84 m) fits no braced panel",
                                        "door assemblies: one OBB per bay side (leaves + seam + band); platforms, gantry posts, rails, trolley, cable and hook each separate",
                                        "decoration (lamp lenses, number plates, guide light bars, window strip): no collision, reason + measured proud distance per element"]},
       "sourceFiles": [{"file": rel(f), "sha256": sha(f)} for f in sorted(glob.glob(os.path.join(ST, "source", "**", "*"), recursive=True)) if os.path.isfile(f)],
       "views": [{"id": v, "file": "previews/%s.png" % v, "handoffView": VMAP.get(v, v)} for v in views["views"] + views["drawnFromObj"]] + [{"id": "board1", "file": "boards/v006A-1-views.png"}, {"id": "board2", "file": "boards/v006A-2-technical.png"}],
       "checks": {"fbxReadBack": {"passed": FV["passed"], "file": "data/fbx-verify.json"}, "deliveredFiles": {"passed": CK["passed"], "file": "data/check-006a.json"},
                  "coplanarFloat64AllOrientations": {k: v["positiveAreaPairs"] for k, v in B["coplanarFloat64"].items()},
                  "coplanarRawFbxHorizontal": {k: v["positiveAreaPairs"] for k, v in CK["coplanarRawFbx"].items()}, "vertexCoverage": CK["vertexCoverageAllLods"],
                  "scope": "CPU geometry only: frozen keep-out volumes (contract r2) + fixed-orientation whole-hull translation along the haven departure polyline (Codex stellar_geometry); "
                           "not Unreal import, engine collision response, rotation / mechanism sweeps, GPU or LOD switching"},
       "acceptanceState": "artist identity verified; CPU geometry self-checked - awaiting Codex review"}
json.dump(man, open(os.path.join(ST, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
files = sorted(f for f in glob.glob(os.path.join(ST, "**", "*"), recursive=True) if os.path.isfile(f) and not f.endswith(("SHA256SUMS.txt", ".blend1")) and "__pycache__" not in f)
open(os.path.join(ST, "SHA256SUMS.txt"), "w", encoding="utf-8").write("".join("%s  %s\n" % (sha(f), rel(f)) for f in files))
print("PACKAGE_006A_OK files", len(files), {d: sum(1 for f in files if rel(f).startswith(d + "/")) for d in ("fbx", "obj", "data", "source", "previews", "boards")})
