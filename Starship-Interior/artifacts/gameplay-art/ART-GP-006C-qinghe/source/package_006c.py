# ART-GP-006C (Claude): assemble one Qinghe pack's staging - previews, boards, scripts - and write manifest.json with the fields
# production-handoff.json requires (schemaVersion, coordinateContractSha256, deliveryId, status, sites, parts, materials, textures,
# collisionProposals, sourceFiles, views; per part id / siteId / sourceFrame / fbxFile / fbxSha256 / reviewObjFile / reviewObjSha256 /
# sourceToSiteMatrix / boundsSiteM / triangleCount / materialSlots / lods / collisionRole / collisionIds / noCollisionReason), then
# FILELIST.json and SHA256SUMS.txt over everything in the pack staging. Never touches the delivered ART-GP-005 files.
# Usage: python package_006c.py <batch dir> <pack: near | far> <pack staging> <previews dir> <unreal lab root>
import sys, os, json, glob, shutil, hashlib, datetime
ROOT, PACK, ST, PV, LAB = sys.argv[1:6]
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""): h.update(ch)
    return h.hexdigest()
def rel(p): return os.path.relpath(p, ST).replace("\\", "/")
for d in ("previews", "boards", os.path.join("source", "scripts")): os.makedirs(os.path.join(ST, d), exist_ok=True)
VIEWS = {"eye_airlock": "human eye at the boarding stair / airlock, toward the terraces (az 150)", "eye_service": "human eye at the service desk, toward the grain elevator",
         "eye_pad_edge": "human eye at the pad edge, toward the revetment and greenhouses", "approach": "same-view approach (0, -430, 150)", "chase": "chase on the approach line (0, -36, 8.5)",
         "overview": "oblique overview LOD0", "overview_lod1": "oblique overview with LOD1 where a piece has one"} if PACK == "near" else \
        {"approach": "same-view approach (0, -430, 150), near r2 + far", "chase": "chase on the approach line (0, -36, 8.5)", "overview": "oblique overview of near r2 + far",
         "high_overview": "high overview (2600, -5200, 2600) of the valley, viaduct and ridges", "eye_viaduct": "human eye at the pad edge toward the viaduct",
         "eye_turbines": "human eye at the pad edge toward the ridge turbines", "seam_rise": "low view straddling the near / far border x = -650 m on the terrace side (no fog, nothing in front)",
         "seam_valley": "low view straddling the near / far border x = +650 m on the valley side (no fog, nothing in front)"}
for v in VIEWS:
    if os.path.exists(os.path.join(PV, v + ".png")): shutil.copy2(os.path.join(PV, v + ".png"), os.path.join(ST, "previews"))
if os.path.exists(os.path.join(PV, "render-params.json")): shutil.copy2(os.path.join(PV, "render-params.json"), os.path.join(ST, "data", "render-params.json"))
for f in glob.glob(os.path.join(ROOT, "source", "*.py")): shutil.copy2(f, os.path.join(ST, "source", "scripts"))
B = json.load(open(os.path.join(ST, "data", "build.json"), encoding="utf-8")); VF = json.load(open(os.path.join(ST, "data", "verify-006c.json"), encoding="utf-8"))
FV = json.load(open(os.path.join(ST, "data", "fbx-verify.json"), encoding="utf-8")); PX = json.load(open(os.path.join(ST, "data", "collision_proposals.json")))
CTP = os.path.join(LAB, "SourceData", "StellarEnvironment168", "contract.json"); HOP = os.path.join(LAB, "SourceData", "StellarEnvironment168", "production-handoff.json")
CT = json.loads(open(CTP, "rb").read().decode("utf-8-sig")); HO = json.loads(open(HOP, "rb").read().decode("utf-8-sig"))
assert HO["coordinateContractSha256"] == sha(CTP), "contract changed since the handoff"
parts = []
for p in B["pieces"]:
    mp = next(m for m in B["collisionMap"] if m["part"] == p["id"]); l0 = next(l for l in p["lods"] if l["lod"] == 0); terrain = "_Terrain_" in p["id"]
    els = [{k: e[k] for k in ("id", "collisionRole", "strategy", "collisionIds", "boundsSiteM") if k in e} | ({"noCollisionReason": e["noCollisionReason"], "parent": e["parent"],
            "maxProudOfSolidProxiesM": e.get("maxProudOfSolidProxiesM"), "proudMeasuredAgainst": e.get("proudMeasuredAgainst")} if e["collisionRole"] == "decoration" else {"coverage": e.get("coverage")}) for e in mp["elements"]]
    ids = sorted({c for e in mp["elements"] for c in e["collisionIds"]}); allDeco = all(e["collisionRole"] == "decoration" for e in mp["elements"])
    parts.append({"id": p["id"], "siteId": p["siteId"], "sourceFrame": p["sourceFrame"], "function": p["function"],
                  "fbxFile": l0["fbxFile"], "fbxSha256": l0["fbxSha256"], "reviewObjFile": l0["reviewObjFile"], "reviewObjSha256": l0["reviewObjSha256"],
                  "sourceToSiteMatrix": p["sourceToSiteMatrix"], "sourceToSiteMatrixNote": p["sourceToSiteMatrixNote"], "pivotSiteM": p["pivotSiteM"], "pivotUeCm": p["pivotUeCm"],
                  "fbxConvention": p["fbxConvention"], "boundsSiteM": l0["boundsSiteM"], "triangleCount": l0["triangleCount"], "materialSlots": p["materialSlots"],
                  "lods": [{k: l[k] for k in ("lod", "fbxFile", "fbxSha256", "reviewObjFile", "reviewObjSha256", "triangleCount", "vertexCount", "materialSlots", "boundsSiteM", "boundsLocalUeCm")} for l in p["lods"]],
                  "lodNote": "LOD switch distances are engineering-owned (screen size / GPU); every LOD shares the pivot, placement and named slots",
                  "renderCollision": p["renderCollision"], "collisionRole": "surface" if terrain else ("decoration" if allDeco else "solid"),
                  "collisionRoleNote": ("terrain chunk: its own visible triangles are the collision (complex-as-simple), seams bit-identical with the neighbouring chunks; no height limit, no invisible wall"
                                        if terrain else "reachable structure; glow / glazing elements are listed as decoration with a reason"),
                  "collisionIds": ids, "noCollisionReason": next((e["noCollisionReason"] for e in mp["elements"] if e["collisionRole"] == "decoration"), None) if allDeco else None,
                  "elements": els, "lodCoverage": mp["lodCoverage"], "sockets": p["sockets"], **({"terrainGrid": p["terrainGrid"]} if terrain else {})})
man = {"schemaVersion": 1, "deliveryId": "ART-GP-006C-qinghe-%s-r1" % PACK, "task": "ART-GP-006 / MAIN-169 remaining order #2: Qinghe (agri_surface) terrain and facilities - %s pack" % PACK,
       "status": "review-only", "statusNote": "staged for Codex review; NOT installed; nothing written to Unreal Content, Unity or saves; CPU checks only, no GPU",
       "generated": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
       "coordinateContract": "Starship-Unreal-Lab/SourceData/StellarEnvironment168/contract.json", "coordinateContractRevision": CT["revision"], "coordinateContractSha256": sha(CTP),
       "productionHandoff": "Starship-Unreal-Lab/SourceData/StellarEnvironment168/production-handoff.json", "productionHandoffSha256": sha(HOP),
       "pack": {"id": PACK, "chunks": [p["id"] for p in B["pieces"] if "_Terrain_" in p["id"]], "chunkEdgesM": B["terrain"]["chunkEdgesM"],
                "otherPack": "far" if PACK == "near" else "near", "seams": "same deterministic grid in both packs: chunk borders share bit-identical vertices"},
       "sites": [{"id": "agri_surface", "sourceFrame": "surface005", "units": "Blender metres (port-local); UE centimetres", "blenderToUnrealCm": CT["frames"]["surface005"]["blenderToUnrealCm"],
                  "blenderToGameplay": CT["frames"]["surface005"]["blenderToGameplay"], "origin": "ship reference point on the delivered pad (unchanged)", "padZ": B["terrain"]["padZ"],
                  "preserved": ["delivered ART-GP-005: Floor, PadMarkings, CargoGuide, WalkGuide, Fence, ServiceDesk, VistaFarm - kept as installed, not in this delivery",
                                "the port's six UBox colliders, boarding / cargo paths, approach corridor and descent column"],
                  "replaces": ["SM_AGP005_VistaGround", "SM_AGP005_VistaHills"], "replaceNote": "replace only after Codex acceptance of BOTH packs (the far pack carries the horizon)"}],
       "parts": parts, "materials": B["materials"], "textures": [], "texturesNote": "parameter materials only; terrain carries a linear vertex colour layer Col (R rock, G field, B wet) and UV0 = site XY / 10 m",
       "collisionProposals": {"file": "data/collision_proposals.json", "sha256": sha(os.path.join(ST, "data", "collision_proposals.json")), "obj": "data/collision_proposals.obj",
                              "objSha256": sha(os.path.join(ST, "data", "collision_proposals.obj")), "count": len(PX), "byShape": {s: sum(1 for r in PX if r["shape"] == s) for s in ("box", "convex", "triangleSurface")},
                              "rules": ["terrain: triangleSurface rows naming each chunk's own review OBJ (complex-as-simple), chunked, identical seams",
                                        "facilities: boxes / beams the primitive's own OBB, cylinders / prisms / wall segments the exact convex hull of their vertices; no padding",
                                        "decoration (tower windows, ...): no collision, reason + measured proud distance"]},
       "sourceFiles": [{"file": rel(f), "sha256": sha(f)} for f in sorted(glob.glob(os.path.join(ST, "source", "**", "*"), recursive=True)) if os.path.isfile(f) and "__pycache__" not in f],
       "views": [{"id": v, "file": "previews/%s.png" % v, "handoffView": d} for v, d in VIEWS.items() if os.path.exists(os.path.join(ST, "previews", v + ".png"))] +
                [{"id": b, "file": "boards/%s" % f} for b, f in (("board1", "v006C-1-views.png"), ("board2", "v006C-2-technical.png")) if os.path.exists(os.path.join(ST, "boards", f))],
       "viewsNote": "CPU previews (Blender Cycles CPU) are rendered only while no Unreal / Shipping process runs (run_bl.ps1 gate); if missing here they follow in a separate previews folder - see README",
       "checks": {"fbxReadBack": {"passed": FV["passed"], "file": "data/fbx-verify.json"}, "delivered": {"passed": VF["passed"], "file": "data/verify-006c.json"},
                  "coplanarFloat64AllOrientations": {k: v["positiveAreaPairs"] for k, v in B["coplanarFloat64"].items()},
                  "scope": "CPU geometry only: contract r2 keep-outs + r2 approach corridor / descent column, fixed-orientation hull swept along the agri departure polyline (Codex stellar_geometry), "
                           "complete facility triangle coverage, exact intersections and raw horizontal coplanar pairs with the delivered 005 pad pieces; not Unreal import, engine collision, GPU or LOD switching"},
       "acceptanceState": "artist identity verified; CPU geometry self-checked - awaiting Codex review"}
if PACK == "far":                                                                         # MAIN-177: dependencies, seams, editable terrain, LOD seam strategy, follow-ups
    NR1, NR2 = os.path.join(ROOT, "staging-near"), os.path.join(ROOT, "staging-near-r2"); SR = json.load(open(os.path.join(ST, "data", "seam", "seam-report.json"), encoding="utf-8"))
    man["dependsOn"] = [{"staging": "staging-near-r2", "deliveryId": "ART-GP-006C-qinghe-near-r2", "manifestSha256": sha(os.path.join(NR2, "manifest.json")), "sha256sumsSha256": sha(os.path.join(NR2, "SHA256SUMS.txt")),
                         "use": "the 4 central terrain chunks (normals continuous with this pack)"},
                        {"staging": "staging-near", "deliveryId": "ART-GP-006C-qinghe-near-r1", "manifestSha256": sha(os.path.join(NR1, "manifest.json")), "sha256sumsSha256": sha(os.path.join(NR1, "SHA256SUMS.txt")),
                         "use": "every near file near-r2 does not replace (OBJ, facilities, proposals)"}]
    man["pack"]["seams"] = "same deterministic grid and the same complete-neighbourhood normal rule as near-r2: every shared vertex (near / far, far / far) has identical position, normal, UV and colour - data/seam"
    man["checks"]["seams"] = {"passed": SR["passed"], "file": "data/seam/seam-report.json", "csv": "data/seam/seam-vertices.csv", "byKind": SR["byKind"]}
    man["checks"]["nearPackIntersections"] = {"passed": VF["nearPack"]["passed"], "file": "data/verify-006c.json#nearPack"}
    man["editableTerrain"] = {"file": "source/ART-GP-006C_qinghe.blend", "collection": "AGP006C_TerrainComplete_36chunks",
                              "note": "the 32 far chunks of this pack + the 4 near chunks rebuilt by the same generator for editing only (their export is staging-near-r2); the generator script "
                                      "source/scripts/build_qinghe.py rebuilds the whole 575 x 575 grid from its parameters"}
    man["lodSeamStrategy"] = ["terrain chunks ship one LOD each; the grid already widens 3 % per line outward (5 m inside +-650 m, ~500 m cells at 18 km), so the far chunks are the coarse level",
                              "any engine-side reduction (auto LOD / Nanite / HLOD) must keep every chunk's border vertices fixed, or the bit-identical seams open; until measured, keep terrain at LOD0",
                              "facility LOD1 (where present) shares pivot, placement and material slots; switch distances stay engineering-owned (contract lod.frozenDistances = false)"]
    man["horizon"] = "terrain reaches +-18 km (ridges to the skyline); contract r2 freezes no horizon radius - the grid extent is one generator parameter; no fog or occluder hides any edge"
    if os.path.exists(os.path.join(ST, "data", "followup-detail-candidates.json")): man["followUpCandidates"] = {"file": "data/followup-detail-candidates.json", "note": "positions and purposes only - nothing modelled, no collision, no gameplay"}
    if os.path.exists(os.path.join(ST, "data", "render-params.json")): man["viewsParams"] = "data/render-params.json (camera, film, colour management, world and lights read from the scene at render time)"
json.dump(man, open(os.path.join(ST, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
files = sorted(f for f in glob.glob(os.path.join(ST, "**", "*"), recursive=True) if os.path.isfile(f) and not f.endswith(("SHA256SUMS.txt", ".blend1")) and "__pycache__" not in f and os.path.basename(f) != "FILELIST.json")
json.dump({"delivery": man["deliveryId"], "generated": man["generated"], "count": len(files), "files": [{"file": rel(f), "sha256": sha(f), "bytes": os.path.getsize(f)} for f in files]},
          open(os.path.join(ST, "FILELIST.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
allf = files + [os.path.join(ST, "FILELIST.json")]
open(os.path.join(ST, "SHA256SUMS.txt"), "w", encoding="utf-8").write("".join("%s  %s\n" % (sha(f), rel(f)) for f in allf))
print("PACKAGE_006C_OK", PACK, len(allf), {d: sum(1 for f in files if rel(f).startswith(d + "/")) for d in ("fbx", "obj", "data", "source", "previews", "boards")})
