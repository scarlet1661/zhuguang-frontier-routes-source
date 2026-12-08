"""Select the photographed galley as an additive patch over the MAIN808 berth."""
import json
from pathlib import Path
import tempfile

from berth_release_selection import FINAL, LAB, PREFIX, STUDY, digest, extracted, game, io_chunks, read, stems

EVIDENCE = LAB / "Automation/Evidence"
OUT = EVIDENCE / "K01Galley809"
PHOTO = STUDY / "galley-upper-locker-a/mounted"
WHOLE = {
    "K01GalleyDrinkDetail_762_P", "K01GalleyFixedTapA_763_P", "K01GalleyFixedTapFitA_764_P",
    "K01GalleyCounterClosed_765_P", "K01GalleyUnifiedTop_767_P", "K01GalleyInsetA_771_P",
    "K01GalleyReveal_772_P",
}
SPLIT = {
    "K01LivingServiceRailRetainedA_791_P": {"batch_012_part_02379"},
    "K01LivingWallB3RetainedA_792_P": {"batch_012_part_02376"},
    "K01GalleyFlushARetainedA_795_P": {
        "batch_001_part_00199", "batch_001_part_00200", "batch_012_part_02377", "batch_012_part_02380",
    },
    "K01UpperLockerA_796_P": {
        "batch_001_part_00172", "batch_001_part_00173", "batch_001_part_00174", "batch_001_part_00175",
        "batch_001_part_00176", "batch_006_part_01340", "batch_006_part_01341", "batch_013_part_02554",
        "batch_013_part_02555", "batch_013_part_02556", "batch_013_part_02563", "batch_013_part_02564",
        "batch_015_text_part_02558", "SIGN_Galley",
    },
}


def index_responses(mounted):
    result = {}
    for root in (STUDY, EVIDENCE / "K01GalleySinkStudy", EVIDENCE / "K01GalleyDrinkStudy"):
        for response in root.rglob("io.txt"):
            directory = response.parent
            manifest = directory / "files.json"
            if not manifest.is_file():
                continue
            entries = read(manifest)
            if len(entries) == 3 and entries.items() <= mounted.items():
                pak, = (key for key in entries if key.endswith(".pak"))
                result.setdefault(pak, directory)
    return result


def entries(response):
    return {row.split('"')[3]: row for row in response.read_text("utf8").splitlines()}


def kitchen_subset(src, photo_src, keep):
    """Retain identical virtual filenames and verified cooked bytes with a private container ID."""
    original, = (f for f in read(src / "files.json") if f.endswith(".pak"))
    photo_name, = (f for f in read(photo_src / "files.json") if f.endswith(".pak"))
    base, version, suffix = Path(original).stem.rsplit("_", 2)
    name = f"{base}GalleyOnly_{version}_{suffix}"
    dst = OUT / ("kitchen-" + version)
    dst.mkdir(parents=True, exist_ok=True)
    responses = {}
    for kind in ("io", "pak"):
        original_rows = entries(src / (kind + ".txt"))
        photographed = entries(photo_src / (kind + ".txt"))
        chosen = {k:v for k,v in original_rows.items() if Path(k).stem in keep}
        assert {Path(k).stem for k in chosen} == keep
        assert chosen.keys() == {k for k in photographed if Path(k).stem in keep}
        responses[kind] = list(chosen.values())
    new = dst / (name + ".pak")
    if not (dst / "files.json").is_file():
        for kind, rows in responses.items():
            assert all(Path(row.split('"')[1]).is_file() for row in rows), kind
            (dst / (kind + ".txt")).write_text("\n".join(rows) + "\n", encoding="utf8")
        first = Path(responses["io"][0].split('"')[1])
        cooked = next(p for p in first.parents if p.name == "Windows")
        meta = cooked / "HostProject/Metadata"
        command = dst / "commands.txt"
        command.write_text(f'-Output="{new.with_suffix(".utoc")}" -ContainerName={name} -ResponseFile="{dst/"io.txt"}"\n', encoding="utf8")
        tool = str(game.engine / "UnrealPak.exe")
        flags = ["-unattended", "-NoCrashDialog", "-notraceserver", "-notracethreading", "-traceautostart=0"]
        game.run_tool([tool, game.project, "-CreateGlobalContainer="+str(dst/"global.utoc"),
                       "-CookedDirectory="+str(cooked), "-Commands="+str(command),
                       "-ScriptObjects="+str(meta/"scriptobjects.bin"),
                       "-PackageStoreManifest="+str(meta/"packagestore.manifest"), *flags], game.host, "iostore", dst)
        game.run_tool([tool, str(new), "-Create="+str(dst/"pak.txt"), *flags], game.host, "pak", dst)
        game.write(dst/"files.json", {p.name:digest(p) for p in (new, new.with_suffix(".utoc"), new.with_suffix(".ucas"))})
    for kind, rows in responses.items():
        assert (dst/(kind+".txt")).read_text("utf8").splitlines() == rows
    chunks = io_chunks(new.with_suffix(".utoc"))
    assert len(chunks) >= len(keep)
    candidates = [src/original]
    if src != photo_src:
        candidates.append(photo_src/photo_name)
    with tempfile.TemporaryDirectory(dir=dst) as tmp:
        leaves = extracted(new, Path(tmp)/"selected")
        leaves = {Path(key).name:value for key,value in leaves.items()}
        assert len(leaves) == len(responses["pak"]) and {Path(key).stem for key in leaves} == keep
        for idx, source_pak in enumerate(candidates):
            assert chunks.items() <= io_chunks(source_pak.with_suffix(".utoc")).items()
            raw = extracted(source_pak, Path(tmp)/str(idx))
            assert leaves == {Path(k).name:v for k,v in raw.items() if Path(k).stem in keep}
    return dst, dict(exports=sorted(keep), ioChunks=chunks, extractedPakSHA256=leaves,
                     source=original, photographedSource=photo_name)


def main():
    mounted = read(FINAL/"files.json")
    photo = read(PHOTO/"files.json")
    assert digest(FINAL/"files.json") == "95b61e90c6dd19c05c8686b8780e680c1b5e64b033e63fa85f33471046648628"
    assert digest(PHOTO/"files.json") == read(PHOTO.parent/"shipping/galley/after/720/upper-inputs.json")["overlay"] == "cf2cf66f16128144b1ad8d3468a59fe33c72fe568e34dc3e3600a71c7a84e791"
    berth = EVIDENCE/"K01Berth808/selection.json"
    assert digest(berth) == "2eba62b35402a44672773d51c254fe4c398f136e29b4e16e89c0f197adea7986"
    protected = set().union(*read(berth)["selectedExports"].values())
    baseline = read(berth.parent/"normal/installed.json")
    assert baseline["version"] == 808
    sources = index_responses(mounted)
    originals = index_responses(photo)
    by_label = {Path(p).stem.lstrip("z"):p for p in sources}
    mapping, selected, proofs = {}, {}, {}
    owners = {}
    for pak, src in originals.items():
        label = Path(pak).stem.lstrip("z")
        version = int(label.rsplit("_", 2)[1])
        for asset in stems(src/"io.txt"):
            if version > owners.get(asset, (-1, ""))[0]:
                owners[asset] = version,label
    for label in sorted(WHOLE | SPLIT.keys()):
        pak = by_label[label]
        src = sources[pak]
        photo_pak = pak.replace("RetainedA", "")
        photographed = originals[photo_pak]
        for folder, manifest, reference, original_name in ((src,mounted,FINAL,pak), (photographed,photo,PHOTO,photo_pak)):
            for ext in (".pak",".utoc",".ucas"):
                key = Path(original_name).with_suffix(ext).name
                assert digest(folder/key) == digest(reference/key) == manifest[key]
        if label in WHOLE:
            folder = FINAL
            files = read(src/"files.json")
            assert files.items() <= photo.items()
            exports = stems(src/"io.txt")
        else:
            exports = SPLIT[label]
            folder, proofs[label] = kitchen_subset(src, photographed, exports)
            files = read(folder/"files.json")
        selected[label] = sorted(exports)
        assert not (protected & exports), (label,protected & exports)
        for f, sha in files.items():
            key = PREFIX + f
            assert key not in baseline["hashes"] and key not in mapping and digest(folder/f) == sha
            mapping[key] = dict(path=(folder/f).relative_to(LAB).as_posix(), sha256=sha)
    winners = {}
    for label in sorted(selected, key=lambda key:int(key.rsplit("_",2)[1])):
        winners.update({asset:label for asset in selected[label]})
    for asset, owner in winners.items():
        assert owners[asset][1] == owner.replace("RetainedA", ""), (asset,owner,owners[asset])
    # Any omitted lower-cabinet experiment must be superseded at the same virtual path.
    skipped = {"K01GalleyDrainboardFit_766_P", "K01GalleyFrontC_768_P", "K01GalleyLouverHem_769_P"}
    for name in skipped:
        for asset in stems(sources[by_label[name]]/"io.txt"):
            assert owners[asset][0] > int(name.rsplit("_",2)[1]) and asset in winners
    result = dict(baselineVersion=808, sourceMountSha256=digest(FINAL/"files.json"),
                  photographedGalleyMountSHA256=digest(PHOTO/"files.json"), files=mapping, selectedExports=selected,
                  effectiveExports=winners, mixedContainerProof=proofs, supersededContainers=sorted(skipped),
                  evidence=dict(photographedGalleyMount=(PHOTO/"files.json").relative_to(LAB).as_posix(),
                                berthSelectionSHA256=digest(berth), baselineReceiptSHA256=digest(berth.parent/"normal/installed.json")))
    tmp = OUT/"selection.json.tmp"
    tmp.write_text(json.dumps(result, ensure_ascii=False, indent=2)+"\n",encoding="utf8")
    tmp.replace(OUT/"selection.json")
    print("Selected",len(winners),"effective exports,",len(mapping),"files;",digest(OUT/"selection.json"))


if __name__ == "__main__":
    main()
