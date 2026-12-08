# ART-GP-006 MAIN-172 fix (Claude): assemble ART-GP-006A-haven-r3 = ART-GP-006A-haven-r2 (hull-fix staging, read-only) with only the
# Berth07Marker FBX (socket yaw), the editable .blend (Sockets collection) and the scripts replaced; build.json / manifest.json
# updated for that piece; evidence folders. finalize_main172.py adds check results, FILELIST.json and SHA256SUMS.txt.
# Usage: python assemble_main172.py <main172 root> <gameplay-art dir>
import sys, os, json, glob, shutil, hashlib, datetime
M, GA = sys.argv[1:3]; ST = os.path.join(M, "staging"); W = os.path.join(M, "work")
R2 = os.path.join(GA, "ART-GP-006-hullfix-main171", "staging", "ART-GP-006A-haven-r2"); N = os.path.join(ST, "ART-GP-006A-haven-r3"); S = os.path.join(W, "006A-stage")
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""): h.update(ch)
    return h.hexdigest()
def cp(a, b): os.makedirs(os.path.dirname(b), exist_ok=True); shutil.copy2(a, b)
for f in glob.glob(os.path.join(R2, "**", "*"), recursive=True):
    if os.path.isfile(f) and not f.endswith("SHA256SUMS.txt"): cp(f, os.path.join(N, os.path.relpath(f, R2)))
FB = "fbx/SM_AGP006_Haven_Berth07Marker_LOD0.fbx"; cp(os.path.join(S, FB), os.path.join(N, FB))
cp(os.path.join(S, "source", "ART-GP-006A_haven_near.blend"), os.path.join(N, "source", "ART-GP-006A_haven_near.blend"))
for f in ("build_haven.py", "socket_check.py", "identity_r3.py", "combined_check.py", "assemble_main172.py", "finalize_main172.py"): cp(os.path.join(M, "source", f), os.path.join(N, "source", "scripts", f))
sb = json.load(open(os.path.join(S, "data", "build.json"), encoding="utf-8")); bb = json.load(open(os.path.join(N, "data", "build.json"), encoding="utf-8"))
newp = next(p for p in sb["pieces"] if p["id"] == "SM_AGP006_Haven_Berth07Marker")
for p in bb["pieces"]:
    if p["id"] == newp["id"]: p["sockets"] = newp["sockets"]; p["lods"][0]["fbxSha256"] = sha(os.path.join(N, FB))
bb["main172"] = {"change": "Berth07Marker sockets: local +X = facing (NegY yawed 180 deg); FBX re-exported, geometry identical (data/main172-identity.json)"}
json.dump(bb, open(os.path.join(N, "data", "build.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
man = json.load(open(os.path.join(R2, "manifest.json"), encoding="utf-8"))
man["supersedes"] = {"deliveryId": man["deliveryId"], "path": "artifacts/gameplay-art/ART-GP-006-hullfix-main171/staging/ART-GP-006A-haven-r2", "manifestSha256": sha(os.path.join(R2, "manifest.json"))}
man["deliveryId"] = "ART-GP-006A-haven-near-r3"; man["generated"] = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
man["statusNote"] = "MAIN-172: berth-07 socket orientation (socket +X = facing, NegY yawed 180 deg) on top of the r2 hull fix; only that FBX re-exported; NOT installed"
for p in man["parts"]:
    if p["id"] == newp["id"]:
        p["sockets"] = newp["sockets"]; p["fbxSha256"] = sha(os.path.join(N, FB)); p["lods"][0]["fbxSha256"] = p["fbxSha256"]
        p["socketConvention"] = ("each SOCKET_* is a child of the mesh model; its local +X is the outward normal of the visible board side (UE +X for PosY, UE -X for NegY), +Z up; "
                                 "position and orientation both come from the FBX node and match manifest facingUe - engineering may use either, they agree (data/socket-check-after.json)")
for p in man["parts"]:
    for l in p["lods"]: assert sha(os.path.join(N, l["fbxFile"])) == l["fbxSha256"] and sha(os.path.join(N, l["reviewObjFile"])) == l["reviewObjSha256"], (p["id"], l["lod"])
json.dump(man, open(os.path.join(N, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for src, dst in (("sockets-before-r2.json", "data/socket-check-before-r2.json"), ("identity-r3.json", "data/main172-identity.json")): cp(os.path.join(W, src), os.path.join(N, dst))
cp(os.path.join(W, "combined-006A-006B.json"), os.path.join(ST, "evidence", "combined-006A-006B.json"))
for f in glob.glob(os.path.join(M, "source", "*.py")): cp(f, os.path.join(ST, "source", os.path.basename(f)))
print("ASSEMBLE_MAIN172_OK", sum(1 for f in glob.glob(os.path.join(N, "**", "*"), recursive=True) if os.path.isfile(f)))
