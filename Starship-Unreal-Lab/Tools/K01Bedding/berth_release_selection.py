"""Select the final, photographed berth packages without releasing the galley study."""
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import tempfile

from galley_upper_client import use_host_shell
from service_wall_client import game

LAB = Path(__file__).resolve().parents[2]
STUDY = LAB / "Automation/Evidence/K01BeddingStudy"
FINAL = STUDY / "berth-reading-zone-b-pillow-joint/mounted"
OUT = LAB / "Automation/Evidence/K01Berth808"
PREFIX = "WayfarerCandidate/Content/Paks/"

WHOLE = {
    "K01WallBRetainedARetainedA_783_P", "K01WallBWeaveR2_784_P",
    "K01BerthOpticsARetainedA_787_P", "K01BerthFocusRetainedA_788_P",
    "K01LampReferenceWithoutOpalRetainedA_798_P", "K01RefLampOpal_798_P",
    "K01BerthPostcardRetainedA_799_P", "K01BerthPlainHeaderRetainedARetainedA_802_P",
    "K01BerthContinuousTextile_803_P", "K01BerthReadingBRetainedARetainedA_804_P",
    "K01ReadingColumnOpal_804_P", "K01ReadingColumnWash_804_P",
    "K01BerthReadingBTrimRetainedA_805_P", "K01BerthReadingJointsRetainedA_806_P",
    "K01BerthPillowJoint_807_P",
}
# The header already owns the two upper backing plates at 80..388 cm. These
# three lower/return panels complete the same span. The transparent retirement
# material is used by B's disabled legacy sign and old bookshelf fixtures.
SPLIT = {
    "K01LivingServiceRailRetainedA_791_P": {"batch_012_part_02370"},
    "K01LivingWallB3RetainedA_792_P": {"batch_012_part_02373"},
    "K01GalleyFlushARetainedA_795_P": {"batch_001_part_00198"},
    "K01UpperLockerA_796_P": {"M_GalleyDoorRetired"},
}


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def io_chunks(toc):
    # UE5.8 FIoStoreTocHeader, 12-byte FIoChunkId and final FIoStoreTocEntryMeta.
    data = toc.read_bytes()
    assert data[:16] == b"-==--==--==--==-" and data[16] >= 8
    offset, n = struct.unpack_from("<II", data, 20)
    result = {}
    for i in range(n):
        chunk = data[offset+12*i:offset+12*i+12]
        start = len(data) - 24*n + 24*i
        if chunk[-1] != 6:  # container header changes when the member set changes
            result[chunk.hex()] = data[start:start+20].hex()
    assert result
    return result


def extracted(pak, folder):
    folder.mkdir()
    proc = subprocess.run(
        [str(game.engine/"UnrealPak.exe"), str(pak), "-Extract", str(folder),
         "-unattended", "-NoCrashDialog", "-notraceserver", "-stdout", "-UTF8Output",
         "-abslog="+str(folder.parent/(folder.name+".log"))],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, creationflags=subprocess.CREATE_NO_WINDOW,
    )
    if proc.returncode:
        raise RuntimeError(proc.stdout.decode("utf8",errors="replace")[-3000:])
    return {p.relative_to(folder).as_posix():digest(p) for p in folder.rglob("*") if p.is_file()}


def stems(path):
    return {Path(line.split('"')[3]).stem for line in path.read_text("utf8").splitlines()}


def source_index(pinned):
    found = {}
    for response in STUDY.rglob("io.txt"):
        src = response.parent
        manifest = src/"files.json"
        if not manifest.is_file():
            continue
        members = read(manifest)
        key = next((p for p in members if p.endswith(".pak") and members[p] == pinned.get(p)), None)
        if key and len(members)==3:
            found.setdefault(Path(key).stem.lstrip("z"), src)
    return found


def retained(src, name, keep):
    all_assets = stems(src/"io.txt")
    assert all_assets > keep
    old, = src.glob("*.pak")
    dst=OUT/("retained-"+name)
    dst.mkdir(exist_ok=True)
    new=dst/(old.stem.replace("_P","BerthOnly_P")+".pak")
    if not (dst/"files.json").exists():
        for kind in ("io","pak"):
            path=src/(kind+".txt")
            rows=[s for s in path.read_text("utf8").splitlines() if Path(s.split('"')[3]).stem in keep]
            assert rows and all(Path(s.split('"')[1]).is_file() for s in rows)
            (dst/path.name).write_text("\n".join(rows)+"\n",encoding="utf8")
        cooked=next(p for p in Path(rows[0].split('"')[1]).parents if p.name=="Windows")
        meta=cooked/"HostProject/Metadata"
        command=dst/"commands.txt"
        command.write_text(f'-Output="{new.with_suffix(".utoc")}" -ContainerName={new.stem} -ResponseFile="{dst/"io.txt"}"\n',encoding="utf8")
        tool=str(game.engine/"UnrealPak.exe")
        opts=["-unattended","-NoCrashDialog","-notraceserver","-notracethreading","-traceautostart=0"]
        game.run_tool([tool,game.project,"-CreateGlobalContainer="+str(dst/"global.utoc"),
                       "-CookedDirectory="+str(cooked),"-Commands="+str(command),
                       "-ScriptObjects="+str(meta/"scriptobjects.bin"),
                       "-PackageStoreManifest="+str(meta/"packagestore.manifest"),*opts],game.host,"iostore",dst)
        game.run_tool([tool,str(new),"-Create="+str(dst/"pak.txt"),*opts],game.host,"pak",dst)
        game.write(dst/"files.json",{p.name:digest(p) for p in
                                     (new,new.with_suffix(".utoc"),new.with_suffix(".ucas"))})
    assert all(digest(dst/p)==h for p,h in read(dst/"files.json").items())
    assert stems(dst/"io.txt") == stems(dst/"pak.txt") == keep
    old_chunks = io_chunks(old.with_suffix(".utoc"))
    subset = io_chunks(new.with_suffix(".utoc"))
    assert subset.items() <= old_chunks.items() and len(subset) >= len(keep)
    with tempfile.TemporaryDirectory(dir=dst) as scratch:
        old_files = extracted(old, Path(scratch)/"source")
        new_files = extracted(new, Path(scratch)/"selection")
        # Extraction can strip a longer common mount prefix in the smaller pak.
        # Both response files must address identical full virtual filenames.
        old_selected = {Path(p).name:v for p,v in old_files.items() if Path(p).stem in keep}
        selected_leaves = {Path(p).name:v for p,v in new_files.items()}
        old_virtual = {s.split('"')[3] for s in (src/"pak.txt").read_text("utf8").splitlines()
                       if Path(s.split('"')[3]).stem in keep}
        new_virtual = {s.split('"')[3] for s in (dst/"pak.txt").read_text("utf8").splitlines()}
        assert new_virtual == old_virtual and len(new_virtual) == len(selected_leaves)
        assert selected_leaves == old_selected and {Path(p).stem for p in new_files} == keep
    return dst, dict(exports=sorted(keep), ioChunks=subset, extractedPakSHA256=new_files,
                     original=src.relative_to(LAB).as_posix(), originalFiles=read(src/"files.json"))


def main():
    use_host_shell()
    OUT.mkdir(exist_ok=True)
    original = read(FINAL/"files.json")
    sources = source_index(original)
    stock = read(LAB/"Automation/Evidence/K01Bedding786/normal/installed.json")["hashes"]
    mapping, selected, subsets, omitted = {}, {}, {}, []
    for pak in sorted(p for p in original if p.endswith(".pak")):
        name = Path(pak).stem.lstrip("z")
        if name not in WHOLE and name not in SPLIT:
            omitted.append(name)
            continue
        base_files = {Path(pak).stem+"."+ext:original[Path(pak).stem+"."+ext] for ext in ("pak","utoc","ucas")}
        assert all(digest(FINAL/n)==h for n,h in base_files.items())
        if name in SPLIT:
            src = sources[name]
            assert read(src/"files.json")==base_files and all(digest(src/n)==h for n,h in base_files.items())
            folder, subsets[name] = retained(src, name, SPLIT[name])
            bundle = read(folder/"files.json")
            selected[name]=sorted(SPLIT[name])
        else:
            folder, bundle = FINAL, base_files
            if name == "K01ReadingColumnWash_804_P":
                selected[name] = ["WayfarerPlay"]
            else:
                selected[name] = sorted(stems(sources[name]/"io.txt"))
        for n,h in bundle.items():
            asset=folder/n
            if name in SPLIT:
                # UE uses the numeric suffix before _P to assign mount priority.
                # Both the legacy pak and its I/O sidecars use the same mounted
                # stem. A release alias preserves the identical tested chunks.
                base,number,patch=Path(pak).stem.rsplit("_",2)
                assert number.isdecimal() and patch=="P"
                alias=folder/(base+"BerthOnly_"+number+"_P"+asset.suffix)
                if not alias.exists(): os.link(asset,alias)
                asset=alias
            key = PREFIX+asset.name
            assert key not in stock and key not in mapping and digest(asset) == h
            mapping[key] = dict(path=asset.relative_to(LAB).as_posix(),sha256=h)
    assert selected.keys()==WHOLE|SPLIT.keys()
    # The tested lamp map is derived from the MAIN786 map in two steps.
    light1=read(STUDY/"berth-reading-lamp-c/reference-fit/light/map-diff.json")
    light2=read(STUDY/"berth-reading-zone-b/left/r2/light/map-diff.json")
    assert light1["desktopBuild"]==786 and light1["otherExportsByteIdentical"]==light2["unchangedExports"]==8818
    assert light1["afterZenExport"]==light2["baseline"]
    assert light1["originalContainer"] in stock.values()
    result=dict(baselineVersion=786, sourceMountSha256=digest(FINAL/"files.json"),files=mapping,
                selectedExports=selected, mixedContainerProof=subsets, excludedContexts=omitted,
                readingLight=dict(desktopMapContainer=light1["originalContainer"],unchangedExports=8818,
                                  component=light2["component"],actor=light2["actor"],
                                  zenExportLineage=[light1["beforeZenExport"],light2["baseline"],light2["result"]]))
    text=json.dumps(result,ensure_ascii=False,indent=2)+"\n"
    tmp=OUT/"selection.json.tmp"
    tmp.write_text(text,encoding="utf8")
    tmp.replace(OUT/"selection.json")
    print("selected",len(mapping),"files /",len(selected),"bundles",digest(OUT/"selection.json"),flush=True)


if __name__=="__main__":
    main()
