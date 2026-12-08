"""Compose the accepted cockpit, entry presentation and freight lane on the released desktop."""
import argparse
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile

LAB = Path(__file__).resolve().parents[2]
EVIDENCE = LAB / "Automation/Evidence"
OUT = EVIDENCE / "IntegratedDeparture/production"
sys.path.insert(0, str(LAB / "Tools/K01HelmIntegration"))
import build_desktop as compiler


def load(path):
    return json.loads(path.read_bytes())


def select(flightdeck=False):
    base = load(EVIDENCE / "K01HelmDesktop/production/production-selection.json")
    deployed = load(EVIDENCE / "K01HelmDesktop/normal/static.json")
    original = load(EVIDENCE / "TitleDeparture1002/normal/static.json")
    lane = load(EVIDENCE / "LaneBerths/ordinary/build.json")
    assert base["sourceHashes"] == deployed["sourceHashes"]
    baseline = base["sourceHashes"]
    prior = original["sourceHashes"]
    changes = sorted(k for k, v in lane["sourceHashes"].items() if prior.get(k) != v)
    assert len(changes) == 16 and prior.keys() <= lane["sourceHashes"].keys()
    observer = "WayfarerRuntime/Private/WayfarerPackageAudit.cpp"
    assert {k for k in changes if k in baseline and baseline[k] != prior.get(k)} == {observer}
    files = dict(base["sourcePaths"])
    for k in changes:
        path = EVIDENCE / "LaneBerths/runtime" / k
        raw = path.read_bytes()
        if compiler.sha(raw) != lane["sourceHashes"][k]:
            raise ValueError("Unverified freight source " + k)
        if k == observer:
            include = b'#include "WayfarerCockpit600Audit.inl"'
            marker = b'    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerCockpit600")))'
            hook = b'    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("K01HelmInspect"))){if(auto Result=KestrelHelmInstallation(R,*Person)){PresentationMetrics=Result;Check(TEXT("K01 helm installation"),B(Result,"passed"));Finish(R);}return;}'
            before = (LAB / base["baseSourcePaths"][k]).read_bytes()
            def merge(src):
                nl = b'\r\n' if b'\r\n' in src else b'\n'
                assert src.count(include) == src.count(marker) == 1 and hook not in src
                return src.replace(include, include + nl + b'#include "HelmInstallAudit.inl"').replace(marker, hook + nl + marker)
            assert compiler.sha(merge(before)) == baseline[k]
            path = OUT / "source" / k
            compiler.write(path, merge(raw))
        files[k] = compiler.rel(path)
    if flightdeck:
        private="WayfarerRuntime/Private/"
        for name in ("WayfarerKestrelDisplayFace.inl","WayfarerInstrument225.h","HelmInstallAudit.inl"):
            k=private+name
            source=Path(__file__).with_name(name) if name=="HelmInstallAudit.inl" else LAB/"Plugins/WayfarerRuntime/Source"/k
            path=OUT/"source"/k
            compiler.write(path,source.read_bytes())
            files[k]=compiler.rel(path)
            changes.append(k)
        k=private+"WayfarerCabinPresentation.cpp"
        src=(LAB/files[k]).read_bytes()
        first=b"    auto Projection=WFUI225::Read(Game);"
        second=b"const auto Value=WFUI225::Semantic(Projection,J==3?0:J);"
        assert src.count(first)==src.count(second)==1
        nl=b"\r\n" if b"\r\n" in src else b"\n"
        src=src.replace(first,first+nl+b"    if(HelmModuleCount>0 && Projection.Docked && Game.Flight.Destination!=Game.Flight.State.Dock)Projection.Distance=Game.NavigationDistance();")
        src=src.replace(second,b"const auto Value=HelmModuleCount>0?SWayfarerInstrument225::KestrelReadout(Projection,J):WFUI225::Semantic(Projection,J);")
        path=OUT/"source"/k
        compiler.write(path,src)
        files[k]=compiler.rel(path)
        changes.append(k)
        changes.sort()
    hashes = {k: compiler.file_sha(LAB / path) for k, path in sorted(files.items())}
    assert sorted(k for k,v in hashes.items() if baseline.get(k) != v) == changes
    exe = "WayfarerCandidate/Binaries/Win64/WayfarerCandidate-Win64-Shipping.exe"
    selection = dict(baselineVersion=1008, baselineExecutableSHA256=deployed['hashes'][exe],
                     testOnly=False, baseSourceHashes=baseline, baseSourcePaths=base["sourcePaths"],
                     sourceHashes=hashes, sourcePaths=files, changedFiles=changes,
                     freightBaseSHA256=lane["sha256"], mergedObserver=observer)
    compiler.dump(OUT / "production-selection.json", selection)
    features = {
        "currentReleasedCockpit": "K01HelmDesktop/normal/acceptance-verified.json",
        "restoreLastViewAndPosition": "FirstPersonTitle1003/verified.json",
        "visorPreparationAndTakeover": "VisorDeparture1004/verified.json",
        "seatForegroundDepthOfField": "VisorFocus1005/capture.json",
        "nativeEntryAndOptInServerDiscovery": "SessionEntry1006/verified.json",
        "animatedInitialStarChartAndTakeover": "SessionEntry1007/shipping/local/receipt.json",
        "backgroundCruiseAndTwoPilotEncounter": "SharedFreightLane/voyages/02bdcf456dfc/receipt.json",
        "retryWithUnacknowledgedCommittedReceipt": "SharedFreightLane/settlements/d18a129ac55e/receipt.json",
        "concurrentArrivalsAndPersistedBerths": "LaneBerths/arrivals/21178b1704c4/receipt.json",
    }
    evidence = {k:dict(path=compiler.rel(EVIDENCE/p),sha256=compiler.file_sha(EVIDENCE/p)) for k,p in features.items()}
    compiler.dump(OUT / "feature-provenance.json", dict(priorEvidence=evidence,
                  baselineSourceFiles=len(baseline),selectedSourceFiles=len(hashes),
                  changedFrom1008=changes, sharedChangedSource=[observer]))
    return selection


def content():
    spec = load(EVIDENCE / "SessionEntry1007/isolated.json")
    base = load(EVIDENCE / "K01HelmDesktop/normal/static.json")
    files = {}
    def add(key, path):
        files[key] = dict(path=compiler.rel(path), sha256=compiler.file_sha(path))
    def scoped_launcher(key, source, token):
        original = source.read_bytes()
        assert original.count(token)==1 and b"-WayfarerDesktopProfile" not in original
        path=OUT/"content"/key
        replacement=token+(b" -WayfarerDesktopProfile" if key.endswith(".cmd") else b', "-WayfarerDesktopProfile"')
        compiler.write(path,original.replace(token,replacement))
        add(key,path)
    for k,h in spec["hashes"].items():
        if not k.endswith(".png") or base["hashes"].get(k) == h:
            continue
        assert k.startswith(("WayfarerCandidate/Content/Slate/VisorDeparture/", "WayfarerCandidate/Content/Slate/SessionEntry/"))
        add(k, Path(spec["root"]) / k)
        assert files[k]["sha256"] == h
    assert len(files) == 7
    kit = Path(load(EVIDENCE / "LaneBerths/isolated.json")["root"])
    script_root = LAB / "Tools/SharedFreightLane"
    launchers = {"LAN-Host.cmd": "host.cmd", "LAN-Join.cmd": "join.cmd", "Local-Two-Pilots.cmd": "local_pilots.cmd"}
    for key, source in launchers.items():
        original = (script_root / source).read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
        assert (kit / key).read_bytes() == original
        if key=="LAN-Join.cmd":
            scoped_launcher(key,kit/key,b"-WayfarerSharedLane")
        else:
            add(key, kit / key)
    for name in ("host", "local_pilots", "entry_gateway", "freight_lane", "freight_receipts", "lane_order_api", "lane_berths"):
        original = (script_root if name in ("host","local_pilots") else LAB/"Server")/(name+".py")
        key = "server/"+name+".py"
        assert (kit / key).read_bytes() == original.read_bytes()
        if name=="local_pilots":
            scoped_launcher(key,original,b'"-WayfarerSharedLane"')
        else:
            add(key, original)
    result = dict(baselineVersion=1008, files=files)
    compiler.dump(OUT / "content-selection.json", result)


def detach_staged_binaries():
    # Released candidates hardlink these two large artifacts. The shared
    # compiler writes its outputs in place; separate the build copy first.
    for suffix in ("exe","pdb"):
        file=OUT/("WayfarerCandidate-Win64-Shipping."+suffix)
        if not file.is_file() or file.stat().st_nlink==1:
            continue
        with tempfile.NamedTemporaryFile(dir=file.parent,delete=False) as temp:
            transient=Path(temp.name)
        try:
            shutil.copy2(file,transient)
            os.replace(transient,file)
        finally:
            transient.unlink(missing_ok=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("operation", choices=("select","build","refresh-content"))
    parser.add_argument("--four-screens", action="store_true")
    args = parser.parse_args()
    if args.four_screens:
        OUT=OUT.with_name("production-r9")
    content()
    selected = select(args.four_screens)
    if args.operation == "build":
        detach_staged_binaries()
        compiler.OUT = OUT
        compiler.HOST = Path(os.environ["LOCALAPPDATA"]) / "Temp/ZGIntegratedDeparture1009"
        compiler.build(selected)
    if args.operation in ("build","refresh-content"):
        receipt = load(OUT / "build.json")
        assert receipt["selectionSHA256"]==compiler.file_sha(OUT/"production-selection.json")
        receipt.update(baseContent=1008, freightBaseSHA256=selected["freightBaseSHA256"],
                       contentSelectionSHA256=compiler.file_sha(OUT/"content-selection.json"))
        compiler.dump(OUT / "build.json", receipt)
