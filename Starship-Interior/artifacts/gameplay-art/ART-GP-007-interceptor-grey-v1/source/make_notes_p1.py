# ART-GP-007-P1 interface notes (Claude, MAIN221): corrections / clarifications for the FROZEN staging-p1, computed read-only from its own
# files (FBX node transforms, assembly translations, markers, collision boxes, open-pose data) into staging-p1-notes/interface-notes.json,
# plus manifest.json, FILELIST.txt and SHA256SUMS.txt.  staging-p1 is verified against its SHA256SUMS before and after; nothing in it is written.
# Usage: python make_notes_p1.py <staging-p1 dir> <notes dir> <ART-GP-007-P1-main221-engineering.json>
import sys, os, json, hashlib, shutil, math
S, N, ENG = sys.argv[1:4]; SRC_SUMS = "4758cb4b97a6cadf806bc49893f44f1acfe4b9f313b5f35a2ceb512ab7ea5eb1"
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
def J(p): return json.load(open(p, encoding="utf-8"))
def verify_frozen():
    assert sha(os.path.join(S, "SHA256SUMS.txt")) == SRC_SUMS, "staging-p1 SHA256SUMS changed"
    bad = [l[66:] for l in open(os.path.join(S, "SHA256SUMS.txt"), encoding="utf-8").read().splitlines() if sha(os.path.join(S, l[66:])) != l[:64]]
    assert not bad, bad; return len(open(os.path.join(S, "SHA256SUMS.txt"), encoding="utf-8").read().splitlines())
if os.path.exists(os.path.join(N, "SHA256SUMS.txt")): raise SystemExit("staging-p1-notes already packaged (frozen); refusing")
n_entries = verify_frozen()
sys.path.insert(0, os.path.join(S, "source")); sys.dont_write_bytecode = True
from g007_fbx import component
A, MK, CO, DC, E = J(os.path.join(S, "assembly.json")), J(os.path.join(S, "markers.json")), J(os.path.join(S, "collision-proposal.json")), J(os.path.join(S, "reports", "data-checks.json")), J(ENG)
def r(x, n=4): return round(float(x), n) + 0.0
# C1: what the FBX model nodes really carry
nodes = {}
for cid, c in A["components"].items():
    m = component(os.path.join(S, c["fbx"])); g = m["global"]
    nodes[cid] = {"LclTranslation": [r(x, 6) for x in m["lcl"].get("Lcl Translation", [0, 0, 0])[:3]], "LclRotationDeg": [r(x, 6) for x in m["lcl"].get("Lcl Rotation", [0, 0, 0])[:3]],
                  "LclScaling": [r(x, 6) for x in m["lcl"].get("Lcl Scaling", [1, 1, 1])[:3]], "UnitScaleFactor": g["UnitScaleFactor"][0],
                  "axes": {"up": [g["UpAxis"][0], g["UpAxisSign"][0]], "front": [g["FrontAxis"][0], g["FrontAxisSign"][0]], "coord": [g["CoordAxis"][0], g["CoordAxisSign"][0]]}}
rz = sorted({tuple(v["LclRotationDeg"]) for v in nodes.values()}); assert all(abs(x[2] - 180) < 1e-4 and abs(x[0]) < 1e-9 and abs(x[1]) < 1e-9 for x in rz), rz
assert all(v["LclTranslation"] == [0, 0, 0] and v["LclScaling"] == [1, 1, 1] for v in nodes.values())
# C2: translations are assembly-root relative; parent-relative values for a hierarchy (closed pose: every rotation 0, scale 1)
T = {cid: c["localTransform"]["translationCm"] for cid, c in A["components"].items()}; rot0 = all(c["localTransform"]["rotationDeg"] == [0, 0, 0] and c["localTransform"]["scale"] == [1, 1, 1] for c in A["components"].values())
assert rot0
rel = {cid: {"attachedTo": c["attachedTo"], "assemblyRootTranslationCm": T[cid],
             "parentLocalTranslationCm": None if c["attachedTo"] is None else [r(T[cid][i] - T[c["attachedTo"]][i]) for i in range(3)]} for cid, c in A["components"].items()}
# C3: thrust markers
thr = {k: {"exhaustDirection(forward)": v["forward"], "thrustForceDirection": [r(-x) for x in v["forward"]], "positionCm": v["positionCm"]} for k, v in MK["markers"].items() if k.startswith("thrust")}
assert all(v["exhaustDirection(forward)"] == [-1.0, 0.0, 0.0] for v in thr.values())
# C4: what the closed-pose boxes do not contain in the open / deployed proposal
wb = [b for b in CO["boxes"] if b["id"] == "weapon_body"][0]; bmin = [wb["centreCm"][i] - wb["halfExtentCm"][i] for i in range(3)]; bmax = [wb["centreCm"][i] + wb["halfExtentCm"][i] for i in range(3)]
allmin = min(b["centreCm"][2] - b["halfExtentCm"][2] for b in CO["boxes"] if b["axes"]["z"] == [0.0, 0.0, 1.0])
mz = {k: MK["markers"][k]["deployedCandidateCm"] for k in ("muzzle_l", "muzzle_r")}
outside = {"doorsAt90LowestZCm": DC["openCandidate"]["doorsAt90BottomCm"], "weaponBodyBoxMinZCm": r(bmin[2]), "lowestBoxBottomZCm": r(allmin),
           "doorDepthBelowBoxesCm": r(allmin - DC["openCandidate"]["doorsAt90BottomCm"]),
           "deployedMuzzleXCm": DC["openCandidate"]["deployedMuzzleFrontCm"], "weaponBodyBoxMaxXCm": r(bmax[0]), "barrelLengthOutsideBoxCm": r(DC["openCandidate"]["deployedMuzzleFrontCm"] - bmax[0])}
NOTES = {"schema": "gp007-interface-notes/1", "id": "ART-GP-007-P1-notes", "request": "MAIN221: interface clarifications only; no model, material, pivot, FBX or package change",
         "appliesTo": {"package": "ART-GP-007-interceptor-grey-v1/staging-p1", "sha256sums": SRC_SUMS, "entriesVerified": n_entries, "status": "frozen, unchanged"},
         "engineeringReceipt": {"path": "Starship-Unreal-Lab/Docs/ArtContracts/ART-GP-007-P1-main221-engineering.json", "sha256": sha(ENG),
                                "note": "Codex's own receipt (native import, generated query collision, door / barrel motion); the author package flags stay as delivered"},
         "corrections": [
    {"id": "C1-fbx-model-node", "kind": "correction",
     "wrongText": {"assembly.json": "coordinates.fbx: '... every model node at identity'", "manifest.json": "coordinates.fbx (same sentence, copied)"},
     "correct": "Each model node has Lcl Translation 0 and Scaling 1 but Lcl Rotation (0, 0, 180), written with GlobalSettings Up +Z / Front +Y / Coord -X - Blender's -Y-forward axis "
                "convention. Unreal's native FBX import converts the axis system and absorbs this rotation (native result: UE = file x (1, -1, 1)). Do NOT add another rotation "
                "after import. staging-p1/README.md section 1 already says this; only the JSON sentence was wrong.",
     "measuredNodes": nodes},
    {"id": "C2-translation-space", "kind": "clarification",
     "rule": "assembly.json components[*].localTransform.translationCm is relative to the ASSEMBLY ROOT (closed-pose AABB centre), not to attachedTo. attachedTo only names the intended "
             "parent. When building a hierarchy, attach with KeepWorld, or use parentLocal = child - parent (valid while every rotation is 0 and scale 1, as in the closed pose). "
             "Never add the root-relative value again under the parent. Hinge pointCm, marker positionCm and deployedCandidateCm are assembly-root coordinates too.",
     "closedPoseRotationsZeroScaleOne": rot0, "components": rel},
    {"id": "C3-thrust-direction", "kind": "clarification",
     "rule": "thrust_*.forward is the EXHAUST direction (-X, out of the nozzle). The thrust force on the craft is the opposite, -forward = +X. muzzle_*.forward (+X) is the candidate "
             "shot direction and the muzzles move with weapon_barrels (use a socket on that component; do not bake deployedCandidateCm as fixed world points). sensor_origin is an "
             "inside-fin reference point only, not a validated line-of-sight origin.",
     "thrustMarkers": thr},
    {"id": "C4-collision-scope", "kind": "clarification",
     "rule": "The 16 boxes in collision-proposal.json cover the CLOSED pose only (bay doors shut, barrels retracted): coarse movement / obstacle query proposal, not damage zones and "
             "not the open or deployed pose. Open doors and deployed barrels need their own moving collision attached to those components (Codex's receipt adds one box per door "
             "and leaves barrel collision to the future gameplay actor).",
     "notCoveredInOpenProposal": outside}],
         "unchanged": "model, triangles, materials, pivots, hinges, markers, boxes, door split (two leaves, 0-90 deg), barrel travel 0-99.83 cm, 12 m sample scale",
         "flags": {"prototypeOnly": True, "finalGameplayDimensions": False, "unrealVerified": False, "gpuVerified": False, "installed": False,
                   "flagsNote": "author flags as delivered in staging-p1; Codex's native-import pass is recorded in its own receipt, GPU and installation are still open"}}
os.makedirs(os.path.join(N, "source"), exist_ok=True)
json.dump(NOTES, open(os.path.join(N, "interface-notes.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
shutil.copy2(os.path.abspath(__file__), os.path.join(N, "source", os.path.basename(__file__)))
assert os.path.exists(os.path.join(N, "README.md")), "write README.md first"
FILES = sorted(os.path.relpath(os.path.join(dp, f), N).replace("\\", "/") for dp, _, fs in os.walk(N) for f in fs)
MAN = {"request": NOTES["request"], "author": "Claude", "date": "2026-10-29", "kind": "documentation supplement", "appliesTo": NOTES["appliesTo"], **NOTES["flags"],
       "files": [{"path": f, "bytes": os.path.getsize(os.path.join(N, f)), "sha256": sha(os.path.join(N, f))} for f in FILES]}
json.dump(MAN, open(os.path.join(N, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
ALL = FILES + ["manifest.json"]
with open(os.path.join(N, "FILELIST.txt"), "w", encoding="utf-8", newline="\n") as fh:
    for f in ALL: fh.write("%s\t%d\n" % (f, os.path.getsize(os.path.join(N, f))))
with open(os.path.join(N, "SHA256SUMS.txt"), "w", encoding="utf-8", newline="\n") as fh:
    for f in ALL + ["FILELIST.txt"]: fh.write("%s  %s\n" % (sha(os.path.join(N, f)), f))
bad = [l for l in open(os.path.join(N, "SHA256SUMS.txt"), encoding="utf-8").read().splitlines() if sha(os.path.join(N, l[66:])) != l[:64]]
print("NOTES_P1", "files", len(ALL) + 2, "mismatches", len(bad), "SHA256SUMS", sha(os.path.join(N, "SHA256SUMS.txt")), "staging-p1 entries still verified", verify_frozen(),
      "outside", outside, flush=True)
