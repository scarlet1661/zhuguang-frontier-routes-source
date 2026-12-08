"""Isolated native commandlet parameters and the verified batch-05 asset selection."""
from pathlib import Path
import os
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from TL26Survey.batch03.scope import ART, LAB, ORIGINAL, read, sha, write

EV = LAB / "Automation/Evidence"
BASE = EV / "TL26Batch04RampLips"
REVISION = os.environ.get("WF_TL26_ENTRY_REVISION", "original")
if REVISION == "r1":
    PACK = "candidate-b5-r1-entry-stowage"
    HANDOFF = "handoff-b5-r1-entry-stowage.json"
    MANIFEST = "a4b04634a422c84407baf35e0c9b394f7ad08e0412a621b814ade977e2e9d7c4"
    COMMIT = "026651b5"
    FBX = "d35408a52b0ca97109218d4a76372fa8a82575e050b86effad191a7afbe25180"
    TAG = "TL26Batch05EntryR1"
elif REVISION == "r2":
    PACK = "candidate-b5-r2-entry-stowage"
    HANDOFF = "handoff-b5-r2-entry-stowage.json"
    MANIFEST = "9e19ed84ec153ff14c447170f900bc159dfeef0a1ed48b5ca988cc6186422d5c"
    COMMIT = "6c2c75c8"
    FBX = "0d4f43c443464964a6d9f22f0e8eb77c02aa43f334ff92680e9e56d463414260"
    TAG = "TL26Batch05EntryR2"
    BASE = EV / "TL26Batch05EntryR1"
elif REVISION == "b6":
    PACK = "candidate-b6-port-side-hung-suit"
    HANDOFF = "handoff-b6-port-side-hung-suit.json"
    MANIFEST = "a941a47b881e1def035d58e9f7bd2bb319a5faf781fdffa201090805e5c684fa"
    COMMIT = "3ae4c24d"
    FBX = "fedbe1b632c0880b185d49c64c21f9ddcfda319ce8025455e0f07645487312ef"
    TAG = "TL26Batch06PortSuit"
    BASE = EV / "TL26Batch05EntryR2"
elif REVISION == "b6-r1":
    PACK = "candidate-b6-r1-suit-drape"
    HANDOFF = "handoff-b6-r1-suit-drape.json"
    MANIFEST = "7c3da04c22458109a1494ef4bda870a9b6ed552529bb3280f20b5dc49546c279"
    COMMIT = "29f42ed4"
    FBX = "45b3c05f5ee97867865d2bd2525befd9e195684d5e33e51126bc4547a8722c02"
    TAG = "TL26Batch06SuitDrapeR1"
    BASE = EV / "TL26Batch06PortSuit"
elif REVISION == "original":
    PACK = "candidate-b5-entry-stowage"
    HANDOFF = "handoff-b5-entry-stowage.json"
    MANIFEST = "b9588d148e68adb5561831acf080bafa257a016013fbe9ca29144f41e305e649"
    COMMIT = "22683105"
    FBX = "d3723b3b6c1aca99ff78960da471183970745e77232144b9c958d4eb7eed6482"
    TAG = "TL26Batch05Entry"
else:
    raise ValueError(f"Unknown entry stowage revision {REVISION!r}")
OUT = EV / TAG
HOST = LAB / "Automation/Work" / (TAG + "Host")
PRIVATE = "/Game/Wayfarer/Inspection" + TAG
HELM = "candidate-b4-g2-helm-console"
PART = "SM_TL26_Interior_Crew"


def prepare():
    folder = ART / PACK
    handoff = ART / HANDOFF
    hand = read(handoff)
    manifest = folder / "SHA256SUMS.txt"
    assert sha(manifest) == hand["deliver"]["sha256sums"] == MANIFEST
    assert not any(hand["flags"].values())
    inventory = {}
    for line in manifest.read_text("utf-8-sig").splitlines():
        digest, filename = line.split(maxsplit=1)
        rel = Path(filename.lstrip("*"))
        assert not rel.is_absolute() and ".." not in rel.parts and rel not in inventory
        assert sha(folder / rel) == digest, filename
        inventory[rel] = digest
    assert set(inventory) == {p.relative_to(folder) for p in folder.rglob("*") if p.is_file() and p != manifest}
    assert len(inventory) + 1 == hand["deliver"]["files"]
    revision = subprocess.check_output(["git", "-C", str(ART), "rev-parse", "--verify", COMMIT + "^{commit}"], text=True).strip()
    delta = read(folder / "data/replacement.json")
    row, = delta["replace"]
    assert row["part"] == PART and not delta["add"] and not hand["add"]
    candidate, helm = row["candidate"], row["base"]
    assert tuple((folder / "fbx").glob("*.fbx")) == (folder / candidate["file"],)
    helm_file = ART / HELM / "fbx" / (PART + ".fbx")
    assert sha(helm_file) == helm["sha256"] == "852e782290fbfd71e48c1a02a9abd3e2deeb8bd246f638abc3af00e0628dbcc6"
    assert candidate["sha256"] == inventory[Path(candidate["file"])] == FBX
    counts = {"original": 5181, "r1": 5181, "r2": 5253, "b6": 6159, "b6-r1": 7765}
    assert (helm["triangles"], candidate["triangles"]) == (1935, counts[REVISION])
    previous = read(BASE / "selection.json")
    before = previous["after"]
    assert len(before) == 49 and before[PART]["slot"] == "MI_TL26_Surface"
    spec = dict(before[PART], pack=PACK, file=PACK + "/" + candidate["file"],
                asset=PRIVATE + "/Meshes/" + PART, triangles=candidate["triangles"], sha256=candidate["sha256"])
    after = dict(before, **{PART: spec})
    write(OUT / "selection.json", dict(before=before, after=after, imports=[spec],
          baselineSelectionSHA256=sha(BASE/"selection.json"), collisionSHA256=previous["collisionSHA256"]))
    write(OUT / "package-receipt.json", dict(commit=revision, manifest=MANIFEST, checkedEntries=len(inventory),
          handoffSHA256=sha(handoff), helmBaseSHA256=helm["sha256"], fbxSHA256=candidate["sha256"],
          previousMountedCrew=before[PART], otherMeshesInherited=len(before)-1, authorFlags=hand["flags"]))
