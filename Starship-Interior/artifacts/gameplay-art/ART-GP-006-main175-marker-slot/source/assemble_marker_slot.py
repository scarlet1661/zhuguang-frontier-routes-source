# ART-GP-006 MAIN-175 marker slot patch (Claude): manifest.json for the one-asset patch, built from the ART-GP-006A-haven-r4 entry of
# SM_AGP006_Haven_Berth07Marker with only the slot list, slot mapping, FBX / OBJ hashes changed; the baseline, the interface (id,
# revision, SHA) and the unchanged collision files are referenced by SHA. Then copies the scripts into staging/source/scripts and writes
# FILELIST.json + SHA256SUMS.txt. Usage: python assemble_marker_slot.py <patch root> <closeout staging> <interface json>
import sys, os, json, glob, hashlib, shutil, datetime
R, CS, IF = sys.argv[1:4]; ST = os.path.join(R, "staging"); A4 = os.path.join(CS, "ART-GP-006A-haven-r4")
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""): h.update(ch)
    return h.hexdigest()
def rel(p, base): return os.path.relpath(p, base).replace("\\", "/")
ifc = json.load(open(IF, encoding="utf-8")); man4 = json.load(open(os.path.join(A4, "manifest.json"), encoding="utf-8"))
part = json.loads(json.dumps(next(p for p in man4["parts"] if p["id"] == ifc["assetId"])))
ON = "SM_AGP006_Haven_Berth07Marker_LOD0"; fbx4 = os.path.join(A4, "fbx", ON + ".fbx"); fbx = os.path.join(ST, "fbx", ON + ".fbx"); obj = os.path.join(ST, "obj", ON + ".obj")
assert sha(fbx4) == ifc["baseFbxSha256"] == part["fbxSha256"], "baseline FBX is not the one the interface names"
D = {k: json.load(open(os.path.join(ST, "data", f), encoding="utf-8")) for k, f in (("cmp", "before-after-raw-fbx.json"), ("sockRaw", "socket-readback-raw-patch.json"),
                                                                                       ("sockBl", "socket-readback-blender-patch.json"), ("matBl", "material-readback-blender.json"), ("slots", "slot-assignment.json"))}
assert D["cmp"]["passed"] and D["sockRaw"]["passed"] and D["sockBl"]["passed"] and D["matBl"]["passed"]
slots = [s["name"] for s in ifc["slots"]]
part["fbxSha256"] = sha(fbx); part["reviewObjSha256"] = sha(obj); part["materialSlots"] = slots
part["materialSlotMapping"] = [{"index": s["index"], "name": s["name"], "geometry": s["geometry"], "triangles": s["triangles"], "elements": ["board_P", "board_N"] if s["index"] == 0 else ["guides_P", "guides_N"]} for s in ifc["slots"]]
for l in part["lods"]:
    l.update({"fbxSha256": part["fbxSha256"], "reviewObjSha256": part["reviewObjSha256"], "materialSlots": slots})
part["socketConvention"] = part["socketConvention"] + " (unchanged by the MAIN-175 slot patch: same nodes, parents, translations and rotations - data/before-after-raw-fbx.json)"
mats4 = man4["materials"]; materials = {"MI_AGP006_Berth07Green": mats4["MI_AGP006_Berth07Green"],
                                        "MI_AGP006_Berth07Guide": dict(mats4["MI_AGP006_Berth07Green"], note="exact copy of the MI_AGP006_Berth07Green recipe (interface: no colour / brightness / flash / flow change); runtime intensity is engineering-owned")}
col = [{"file": "ART-GP-006A-haven-r4/data/" + f, "sha256": sha(os.path.join(A4, "data", f))} for f in ("collision_proposals.json", "collision_proposals.obj")]
man = {"schemaVersion": 1, "deliveryId": "ART-GP-006-main175-marker-slot", "status": "review-only", "statusNote": "minimal material-slot patch of ONE asset; NOT installed, NOT verified on GPU / in Unreal",
       "generated": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
       "interface": {"id": ifc["interfaceId"], "revision": ifc["revision"], "path": "Starship-Unreal-Lab/SourceData/StellarEnvironment168/berth07-material-interface-v1.json", "sha256": sha(IF)},
       "baseline": {"deliveryId": man4["deliveryId"], "path": "artifacts/gameplay-art/ART-GP-006-main173-closeout/staging/ART-GP-006A-haven-r4", "manifestSha256": sha(os.path.join(A4, "manifest.json")),
                    "closeoutSha256sumsSha256": sha(os.path.join(CS, "SHA256SUMS.txt")), "replacedFbx": {"file": "fbx/" + ON + ".fbx", "sha256": sha(fbx4)},
                    "replacedReviewObj": {"file": "obj/" + ON + ".obj", "sha256": sha(os.path.join(A4, "obj", ON + ".obj"))}},
       "coordinateContract": man4["coordinateContract"], "coordinateContractRevision": man4["coordinateContractRevision"], "coordinateContractSha256": man4["coordinateContractSha256"],
       "parts": [part], "materials": materials, "textures": [],
       "collision": {"changed": False, "unchangedFiles": col, "berth07CollisionIds": part["collisionIds"], "roles": "boards solid (proposals board_P / board_N), guide strips decoration - unchanged", "renderCollision": part["renderCollision"]},
       "unchanged": ifc["unchanged"], "install": "replace only this FBX in the A-r4 set; every other A-r4 / B-r3 file and both collision files stay as delivered",
       "checks": {"rawFbxBeforeAfter": {"file": "data/before-after-raw-fbx.json", "passed": D["cmp"]["passed"], "polygonOrderUnchanged": D["cmp"]["geometry"]["polygonOrderUnchanged"]},
                  "slotAssignment": "data/slot-assignment.json", "materialReadBackBlender": {"file": "data/material-readback-blender.json", "passed": D["matBl"]["passed"]},
                  "socketReadBackRaw": {"file": "data/socket-readback-raw-patch.json", "passed": D["sockRaw"]["passed"]}, "socketReadBackBlender": {"file": "data/socket-readback-blender-patch.json", "passed": D["sockBl"]["passed"]},
                  "baselineReadBacks": {"raw": "ART-GP-006A-haven-r4/data/socket-readback-raw-r4.json", "blender": "ART-GP-006A-haven-r4/data/socket-readback-blender-r4.json"},
                  "scope": "CPU file checks only; no Unreal import, no GPU, no lighting / text rendering"},
       "notInstalled": True, "gpuVerified": False}
os.makedirs(os.path.join(ST, "source", "scripts"), exist_ok=True)
for f in glob.glob(os.path.join(R, "source", "*.py")): shutil.copy2(f, os.path.join(ST, "source", "scripts", os.path.basename(f)))
man["sourceFiles"] = [{"file": rel(f, ST), "sha256": sha(f)} for f in sorted(glob.glob(os.path.join(ST, "source", "**", "*"), recursive=True)) if os.path.isfile(f)]
json.dump(man, open(os.path.join(ST, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
files = sorted(f for f in glob.glob(os.path.join(ST, "**", "*"), recursive=True) if os.path.isfile(f) and os.path.basename(f) not in ("SHA256SUMS.txt", "FILELIST.json"))
json.dump({"delivery": man["deliveryId"], "generated": man["generated"], "count": len(files), "files": [{"file": rel(f, ST), "sha256": sha(f), "bytes": os.path.getsize(f)} for f in files]},
          open(os.path.join(ST, "FILELIST.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
allf = files + [os.path.join(ST, "FILELIST.json")]
open(os.path.join(ST, "SHA256SUMS.txt"), "w", encoding="utf-8").write("".join("%s  %s\n" % (sha(f), rel(f, ST)) for f in allf))
print("ASSEMBLE_MARKER_SLOT_OK", len(allf), part["fbxSha256"], part["reviewObjSha256"])
