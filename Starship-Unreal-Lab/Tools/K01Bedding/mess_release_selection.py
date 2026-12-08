"""Inventory the photographed K-01 galley/dining additions atop the published MAIN809."""
from pathlib import Path
import sys

LAB = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(LAB/"Tools"))
from Workflow.builds import digest, load, write

EV = LAB/"Automation/Evidence"
AREA = EV/"K01BeddingStudy/galley-dining-b"
FINAL = AREA/"mess-warming-c/hot-icon"
BASE = EV/"K01Galley809/normal"
OUTPUT = EV/"K01GalleyDining820/selection.json"
MOUNT = "b3174db4a1d67c3fb726bd96627fe3c3f88834d32efc90c3a1a3dee734d8cf76"
PREFIX = "WayfarerCandidate/Content/Paks/"
BUNDLES = ("bundle", "finish/bundle", "open-doors/bundle", "flush-cabinet/bundle", "handle-b/bundle",
           "handle-curve/bundle", "seat-b-fine/bundle", "seat-b-fine/textile/bundle", "mess-backwall-a2/bundle",
           "mess-warming-c/bundle", "mess-warming-c/indicator-r1/bundle", "mess-warming-c/hot-icon/bundle")
DOOR_FINISHES = ((EV/"DoorPaint749/finish", "comparison.json", ("door",)),
                 (EV/"DoorCoat750", "frames.json", ("door","details","closed","edges")))


def cooked_entries(path, prefix):
    result = set()
    for line in path.read_text("utf8").splitlines():
        source, sep, virtual = line.removeprefix('"').removesuffix('"').partition('" "')
        if not sep or not virtual.startswith(prefix):
            raise ValueError(f"Unexpected cooked content entry in {path}: {line}")
        rel = virtual.removeprefix(prefix)
        if ".." in Path(rel).parts or Path(rel).suffix not in (".uasset",".ubulk",".uexp"):
            raise ValueError(f"Unexpected cooked content filename: {rel}")
        result.add(rel)
    return result


def photographed(folder, mount=None):
    phase = load(folder/"phase-110.json")
    metrics = phase["presentationMetrics"]
    assert phase["actualPackagedClient"] and metrics["passed"] and metrics["normalSessionUnchanged"]
    assert not any(phase[k] for k in ("personalSaveAccessed","nativeWindow","osInput"))
    receipt = load(folder/"captures.json")
    record = {"receipt":(folder/"captures.json").relative_to(LAB).as_posix(),"sha256":digest(folder/"captures.json")}
    if mount:
        assert load(folder/"inputs.json")["bundle"] == mount
        assert metrics["actualBoundE"] and metrics["returnedOff"]
    assert all(digest(folder/name) == sha for name,sha in receipt["images"].items())
    return record


def add_door_finishes(package_files, owners, layers, baseline):
    mounts, reviews = {}, {}
    for base,index,views in DOOR_FINISHES:
        folder = base/"bundle"
        manifest_path = folder/"files.json"
        manifest = load(manifest_path)
        stem, = (Path(name).stem for name in manifest if name.endswith(".pak"))
        assert set(manifest) == {stem+s for s in (".pak",".utoc",".ucas")}
        io = cooked_entries(folder/"io.txt", "../../../HostProject/Content/")
        assert io == cooked_entries(folder/"pak.txt", "../../../WayfarerCandidate/Content/")
        virtuals = sorted(p for p in io if p.endswith(".uasset"))
        assert virtuals and set(virtuals).isdisjoint(owners)
        rel = manifest_path.relative_to(LAB).as_posix()
        layers[stem] = dict(source=rel,assets=virtuals)
        owners.update(dict.fromkeys(virtuals,stem))
        mounts[stem] = dict(path=rel,sha256=digest(manifest_path))
        for name,sha in manifest.items():
            dest = PREFIX+name
            assert dest not in package_files and dest not in baseline and sha == digest(folder/name)
            package_files[dest] = dict(path=(folder/name).relative_to(LAB).as_posix(),sha256=sha)
        index_path = base/"review"/index
        receipts = []
        for h in (720,1080):
            for view in views:
                capture = base/"shipping/after"/str(h)/view/"captures.json"
                receipt = load(capture)
                assert receipt["ordinaryClient"] and receipt["safety"]["exitCode"] == 0
                assert receipt["loadedContentFiles"] == manifest
                assert all(digest(capture.parent/name) == sha for name,sha in receipt["images"].items())
                receipts.append(dict(path=capture.relative_to(LAB).as_posix(),sha256=digest(capture)))
        for sizes in load(index_path).values():
            for pair in sizes.values():
                if isinstance(pair,dict) and "beforeSHA256" in pair:
                    assert all(digest(Path(pair[state])) == pair[state+"SHA256"] for state in ("before","after"))
        reviews[stem] = dict(originals=index_path.relative_to(LAB).as_posix(),sha256=digest(index_path),captures=receipts)
    return mounts,reviews


def selection():
    mount_files = FINAL/"mounted/files.json"
    assert digest(mount_files) == MOUNT and load(FINAL/"playable.json")["bundleSha256"] == MOUNT
    mounted = load(mount_files)
    prior = load(BASE/"installed.json")
    assert prior["installed"] and prior["version"] == 809
    static = load(BASE/"static.json")
    assert static["version"] == 809 and prior["hashes"] == static["hashes"]
    package_files, owners, layers = {}, {}, {}
    for sub in BUNDLES:
        folder = AREA/sub
        manifest = load(folder/"files.json")
        pak, = (name for name in manifest if name.endswith(".pak"))
        stem = Path(pak).stem
        assert set(manifest) == {stem+s for s in (".pak",".utoc",".ucas")}
        io = cooked_entries(folder/"io.txt", "../../../HostProject/Content/")
        loose = cooked_entries(folder/"pak.txt", "../../../WayfarerCandidate/Content/")
        assert io == loose and io
        virtuals = sorted(p for p in io if p.endswith(".uasset"))
        for name in virtuals:
            owners[name] = stem
        layers[stem] = dict(source=(folder/"files.json").relative_to(LAB).as_posix(),assets=virtuals)
        for name,sha in manifest.items():
            dest = PREFIX + name
            assert dest not in prior["hashes"] and dest not in package_files
            assert mounted[name] == sha == digest(FINAL/"mounted"/name) == digest(folder/name)
            package_files[dest] = dict(path=(FINAL/"mounted"/name).relative_to(LAB).as_posix(),sha256=sha)
    # Same-version independent texture/mesh containers can sort either way.
    # Every duplicate path must resolve to the same photographed highest-priority layer.
    by_priority = {}
    for name in sorted(layers, key=lambda p:(int(p.rsplit("_",2)[1]),p.lower())):
        by_priority.update(dict.fromkeys(layers[name]["assets"], name))
    assert by_priority == owners
    assert {a.removeprefix(PREFIX) for a in package_files} == set(mounted)
    assert len(layers)==12 and len(package_files)==36
    suffix = owners["Wayfarer/Meshes/batch_001_part_00197.uasset"]
    assert suffix.endswith("K01WarmSurfaceIcon_820_P")
    assert owners["Wayfarer/Meshes/batch_001_part_00199.uasset"].endswith("K01GalleyDoorAssembly_813_P")
    # The old board-only rack was built on this same kitchen wall. The cumulative
    # 811 design explicitly inherited its fitted niche and authored B13 in its stead.
    pocket = AREA.parent/"galley-berth-pocket-c/fitted/model"
    galley = load(AREA/"galley/model/geometry.json")
    assert galley["inputs"]["fittedPocket"] == digest(pocket/"K01-Galley-Berth-Pocket-C.blend")
    assert "B13 Work board, lifting bore and draining holder" in galley["components"]
    evidence = {f"final{h}":photographed(FINAL/"shipping"/str(h),MOUNT) for h in (720,1080)}
    for label,sub in (("galleyOpen","open-doors/shipping/720"), ("galleyOpen1080","open-doors/shipping/1080"),
                      ("flushCabinet","flush-cabinet/shipping/720"),("curvedShelf","handle-curve/shipping/720"),
                      ("seatWeave","seat-b-fine/front-camera/after/1080"),
                      ("photoWall","mess-backwall-a2/shipping/after/720")):
        evidence[label] = photographed(AREA/sub)
    door_mounts,door_reviews = add_door_finishes(package_files,owners,layers,prior["hashes"])
    return dict(baselineVersion=809, baselineInstalledSHA256=digest(BASE/"installed.json"),
                baselineStaticSHA256=digest(BASE/"static.json"), photographedMount=mount_files.relative_to(LAB).as_posix(),
                mountSHA256=MOUNT, files=package_files, layers=layers, effectiveAssets=owners, evidence=evidence,
                doorFinishMounts=door_mounts,doorFinishEvidence=door_reviews,
                earlierKitchenPocket=dict(blendSHA256=galley["inputs"]["fittedPocket"],replacement="B13 Work board, lifting bore and draining holder"),
                shippingBinarySeparate=True, historicalPackagesAlreadyInBase="K01Galley809/normal/static.json")


if __name__=="__main__":
    result = selection()
    write(OUTPUT,result)
    print(len(result["layers"]),len(result["effectiveAssets"]),len(result["files"]),digest(OUTPUT))
