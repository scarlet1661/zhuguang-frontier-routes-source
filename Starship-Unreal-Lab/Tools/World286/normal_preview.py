"""Build the normal, portable flight preview using the verified World279 sky."""
import ctypes
import importlib.util
from pathlib import Path
import sys

sys.dont_write_bytecode=True
TOOLS=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(TOOLS/"Flight275"))
import playable as previous
from playable import E,HOST,LAB,SOURCE,read,sha,write

OUT=E/"Flight286-20261101/normal"
DEST=LAB/"Builds/Wayfarer-Playable-286"
SKY=E/"World279-20261101"
VERSION=286

def archived_paths():
    return HOST,DEST

def build():
    original=read(SKY/"plan.json")
    assert original["revision"]==2 and str(HOST)==original["host"] and previous.candidate.hashes(HOST)==original["hostCode"]
    code=previous.candidate.hashes(LAB)
    revised=OUT.name=="normal-r2" or VERSION==288
    allowed={"WayfarerRuntime/"+k for k in ("Private/WayfarerWorldReference.cpp","Public/WayfarerWorldReference.h",
        "Private/WayfarerFlightVisuals.cpp","Public/WayfarerFlightSpace.h")} if revised else set()
    if VERSION==288:
        ready=read(E/"Dock288-20261101/shipping/ready.json")
        assert ready["task"]=="MAIN288" and ready["testOnly"] and read(E/"Dock288-20261101/native.json")["passed"]
        allowed.update(("WayfarerRuntime/Private/WayfarerFlight.cpp","WayfarerRuntime/Public/WayfarerFlight.h"))
        assert {p:code[p] for p in allowed}==ready['sourceChanges']
    assert code.keys()==original["code"].keys() and {p for p,d in code.items() if d!=original["code"][p]}==allowed
    assert sha(HOST/"Config/DefaultGame.ini")==original["config"]
    for size in (1080,720):
        r=read(SKY/f"shipping-{size}.json")
        assert r["passed"] and r["phases"]==[35,36] and r["pid"] is None
    assert not DEST.exists() and not OUT.exists()
    previous.idle()
    private=Path("WayfarerRuntime/Private")
    differences={p for p in original["code"] if original["code"][p]!=original["hostCode"][p]}
    assert differences=={(private/n).as_posix() for n in ("WayfarerPackageAudit.cpp","WayfarerRuntimeAuditCommandlet.cpp")}
    extra=set(original["hostCode"])-set(original["code"])
    assert extra=={(private/n).as_posix() for n in ("Observe.inl","StarScene.inl","LodObserver.h","FlightRuntime.inl","StationRuntime.inl","StationViews.inl")}
    # Only two audit sources include the six host-only headers. Restore the
    # real sources for this build, then restore the QA host byte-for-byte.
    save=(private/"WayfarerSaveStore.cpp").as_posix()
    changes={p:(LAB/SOURCE/p).read_bytes() for p in differences|allowed}
    store=(LAB/SOURCE/save).read_bytes()
    old=b'FPaths::ProjectSavedDir()/TEXT("WayfarerRuntime/campaign-unreal.json")'
    assert store.count(old)==1
    changes[save]=store.replace(old,b'FPaths::ProjectDir()/TEXT("PlayerData/campaign-unreal.json")')
    OUT.mkdir(parents=True)
    before={p:(HOST/SOURCE/p).read_bytes() for p in changes}
    try:
        for p,data in changes.items():
            (OUT/(Path(p).name+".before")).write_bytes(before[p])
            (HOST/SOURCE/p).write_bytes(data)
        active=previous.candidate.hashes(HOST)
        assert all(active[k]==v for k,v in code.items() if k!=save)
        assert previous.candidate.guard.normal_token(previous.candidate.guard.kernel.GetCurrentProcess())
        previous.preview.OUT,previous.preview.DEST,previous.preview.paths=OUT,DEST,archived_paths
        previous.preview.build()
        root=DEST/"Windows"
        note=root/"开始游玩.txt"
        note.write_text(f"逐光 · 可玩预览 {VERSION}\n\n双击「逐光.exe」。分享时请保留完整 Windows 文件夹。\n\n"
            "入座后按 C 启航，V 切换驾驶座和外部视角，X 制动并手动接管，C 恢复导航。开往异港时，远星指示转向，真实方向上的天体可随航程进入视野。\n"
            "存档沿用 WayfarerCandidate/PlayerData。请用菜单「保存并退出」。\n","utf-8-sig")
        static=read(OUT/"static.json")
        static["hashes"][note.name]=sha(note);static["version"]=VERSION
        write(OUT/"static.json",static)
        write(OUT/"plan.json",dict(task=f"MAIN{VERSION}",candidate=str(DEST),normalGameplaySourcesMatch=True,daylightRevision=revised,
            sourceChanges={p:code[p] for p in sorted(allowed)},
            portablesave=save,configSHA=original["config"],testOnly=False,desktopEligible=False))
    finally:
        for p,data in before.items():(HOST/SOURCE/p).write_bytes(data)
        assert previous.candidate.hashes(HOST)==original["hostCode"]
    # Check the cooked payloads in this exact archive, not just the build host.
    sys.path.insert(0,str(TOOLS/"World278"))
    import container_check as cc
    cc.OUT=OUT
    _,_,rows=cc.list_container(DEST/"Windows",str(VERSION))
    ref=read(SKY/"container-review.json")
    flags=cc.archived_config(DEST/"Windows","279")["flags"]
    assert flags==ref["config"]["flags"]
    index={r["Filename"]:r for r in rows if r["ChunkType"]=="ExportBundleData"}
    for rel,expected in ref["assets"].items():
        match=[v for k,v in index.items() if k.endswith("/WayfarerCandidate/"+rel)]
        assert len(match)==1 and sum(int(r["Size"]) for r in rows if r["PackageId"]==match[0]["PackageId"])==expected["bytes"],rel
    assert not any(x in name.lower() for name in index for x in ("/world282/","/world284/","/mining274/"))
    write(OUT/"contents.json",dict(flags=flags,skyAssets=list(ref["assets"]),isolatedMiningAbsent=True,passed=True))

def check(size):
    assert read(OUT/"contents.json")["passed"]
    spec=importlib.util.spec_from_file_location("preview_flight_check",TOOLS/"Mining274/flight.py")
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.PREVIEW=module.OUT=OUT
    module.DEST=DEST; module.paths=archived_paths
    sys.argv=[__file__,str(size)]
    module.main()
    r=read(OUT/f"flight{size}.json");r.update(task=f"MAIN{VERSION}",source=f"Normal portable preview {VERSION}, accelerated optical pairs")
    write(OUT/f"flight{size}.json",r);write(Path(r["output"])/"status.json",r)

def install():
    assert read(OUT/"contents.json")["passed"] and read(OUT/"visual-review.json")["passed"]
    previous.OUT,previous.DEST,previous.paths=OUT,DEST,archived_paths
    if VERSION==288:
        assert read(OUT/"visual-review.json")['berthViewsAccepted']
        previous.OLD=E/"Flight286-20261101/normal-r2/installed.json"
        previous.install(286,288)
    else:
        previous.OLD=E/"Flight275-20261031/playable/installed.json"
        previous.install(275,286)

if __name__=="__main__":
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    if sys.argv[1:2]==["--daylight"]:
        OUT=OUT.with_name("normal-r2");DEST=DEST.with_name(DEST.name+"-r2");del sys.argv[1]
    elif sys.argv[1:2]==['--berth']:
        VERSION=288;OUT=E/'Dock288-20261101/normal';DEST=LAB/'Builds/Wayfarer-Playable-288';del sys.argv[1]
    if sys.argv[1:]==["build"]:build()
    elif sys.argv[1:] in (["1080"],["720"]):check(int(sys.argv[1]))
    elif sys.argv[1:]==["install"]:install()
    else:raise SystemExit("build | 1080 | 720 | install")
