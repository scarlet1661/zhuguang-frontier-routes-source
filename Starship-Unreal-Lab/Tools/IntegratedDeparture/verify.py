"""Verify regular Shipping with disposable profiles at the actual release selection."""
import argparse
from pathlib import Path
import sys
import tempfile
from production import compiler, load, EVIDENCE, LAB, OUT

ROOT = OUT.parent
STAGE = ROOT / "normal/static.json"
TOOLS = LAB / "Tools"
sys.path.insert(0, str(TOOLS))


def package(production):
    stage = load(STAGE)
    root = Path(stage["root"])
    executable = Path(stage["exe"])
    assert executable.relative_to(root).as_posix() in stage["hashes"]
    assert compiler.file_sha(executable) == load(production/"build.json")["sha256"]
    assert stage["sourceHashes"] == load(production/"production-selection.json")["sourceHashes"]
    content = load(production/"content-selection.json")["files"]
    for key, row in content.items():
        assert compiler.file_sha(root/key) == row["sha256"], key
    return stage, executable


def menu(stage, exe):
    sys.path.insert(0, str(TOOLS/"SessionEntry1007"))
    from SessionEntry1007 import review
    r = review.r
    review.OUT = r.OUT = ROOT
    r.BASE = stage
    r.prepare()
    with r.background_scope(ROOT, task="Desktop release first-person departure"), r.acceptance_session():
        result = r.run(exe, "local", 69, 1080, review.previous.FLAGS, review.previous.SEED)
    metrics = result["metrics"]
    assert metrics["frameCount"] == 135 and metrics["inputFrame"] == 84
    assert metrics["maxEyeShiftCm"] < .01 and metrics["maxTurnDegrees"] < .01
    review.media(ROOT/"shipping/local", metrics)
    from PIL import Image
    sheet=Image.new("RGB",(1440,270))
    for i,input_file in enumerate(("first-present.png","before-continue.png","after-continue.png")):
        image_path=ROOT/"shipping/local"/input_file
        if i==0 and not image_path.is_file():image_path=sorted(image_path.parent.glob("opening-*.png"))[0]
        with Image.open(image_path) as im:
            sheet.paste(im.convert("RGB").resize((480,270),Image.Resampling.LANCZOS),(i*480,0))
    sheet.save(ROOT/"review/sequence.jpg",quality=94)
    print(ROOT/"review/launch-to-helm-1080p.mp4",flush=True)


def online(stage, exe):
    sys.path.insert(0, str(TOOLS/"SharedFreightLane"))
    from check_settlement import run
    from K01Bedding.publish_berth_wall import exact_link
    base = Path(stage["root"])
    sha = compiler.file_sha(exe)
    receipt = ROOT/"shipping/online-receipts.json"
    if receipt.is_file() and load(receipt).get("executable") == sha:
        return
    from check_local_pilots import check
    startup=ROOT/"shipping/local-pilots/startup.json"
    if not startup.exists() or load(startup).get("exeSha256")!=sha:
        check(stage,startup.parent)
    # The two clients generate snapshots and temporary pilot identities below
    # their package, so give the test its own hardlinked read-only distribution.
    with tempfile.TemporaryDirectory(dir=LAB/"Builds", prefix="QA-IntegratedLane-") as temp:
        root=Path(temp)
        for key in stage["hashes"]:
            part=Path(key)
            assert not part.is_absolute() and not {"..","userdata","playerdata","saved"} & {s.lower() for s in part.parts}
            if len(part.parts)>1 and part.suffix.lower()!=".pdb":
                exact_link(base/part,root/part)
        spec=dict(root=str(root),exe=str(root/exe.relative_to(base)),sha256=sha)
        folder=ROOT/"shipping/online"
        if folder.exists():
            import uuid
            folder=folder.with_name("online-"+uuid.uuid4().hex[:8])
        run(berths=True,spec=spec,output=folder,drop_after_docking=True)
    proof=load(folder/"receipt.json")
    proof.update(passed=True,nativeReceipt=compiler.rel(folder/"receipt.json"),
                 ledger=compiler.rel(folder/"lane.sqlite"),events=compiler.rel(folder/"events.json"),
                 ordinaryTwoPilotStartup=compiler.rel(startup))
    compiler.dump(receipt,proof)
    print(receipt,flush=True)


def reuse_online(stage,exe):
    prior=OUT
    current=OUT.with_name("production-r9")
    old=load(prior/"effective-host-inputs.json")["sourceHashes"]
    new=load(current/"effective-host-inputs.json")["sourceHashes"]
    assert old.keys()==new.keys()
    changed=sorted(k for k in old if old[k]!=new[k])
    assert set(x.rsplit("/",1)[1] for x in changed)=={
        "HelmInstallAudit.inl","WayfarerCabinPresentation.cpp","WayfarerInstrument225.h","WayfarerKestrelDisplayFace.inl"}
    def content_hashes(d):
        return {k:v["sha256"] for k,v in load(d/"content-selection.json")["files"].items()}
    assert content_hashes(prior)==content_hashes(current)
    previous=OUT.parent/"shipping/online-receipts.json"
    actual=load(previous)
    assert actual["passed"] and actual["executable"]==load(prior/"build.json")["sha256"]
    assert actual["lostCommittedReceipt"]==actual["replayedReceipt"] and actual["serverReceipts"]==2
    proof=dict(comparisonPassed=True,candidateExecutable=compiler.file_sha(exe),testedExecutable=actual["executable"],
               priorReceipt=compiler.rel(previous),priorReceiptSHA256=compiler.file_sha(previous),
               changedSources=changed,identicalRuntimeSources=len(old)-len(changed),identicalLaunchAndServerContent=True)
    compiler.dump(ROOT/"shipping/online-carry-forward.json",proof)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("operation",choices=("menu","online","reuse-online"))
    parser.add_argument("--four-screens",action="store_true")
    args=parser.parse_args()
    production=OUT
    if args.four_screens:
        ROOT=ROOT/"four-screens"
        production=OUT.with_name("production-r9")
    {"menu":menu,"online":online,"reuse-online":reuse_online}[args.operation](*package(production))
