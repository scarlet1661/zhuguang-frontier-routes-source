"""Build the flush mess table and cabinet over the verified playable galley."""
import os
import shutil
from pathlib import Path

from galley_appliance_build import OUT as BASE, RELEASE, TOOLS, observe, game
from service_wall_client import STUDY
from service_wall_b3_client import background_scope
from galley_upper_client import use_host_shell

OUT = STUDY / "galley-dining-b/flush-cabinet/runtime"


def sources():
    root = observe.LAB / "Plugins/WayfarerRuntime/Source"
    base = game.read(BASE / "observer-final/build.json")["sourceHashes"]
    fallback = [game.read(folder / "acceptance-plan.json")["options"].get("baseline_sources", {})
                for folder in (RELEASE, observe.EV / "K01Bedding786/normal")]
    earlier = STUDY / "living-service-wall-b/b3-long-sweep/oblique-camera/source-pins"
    pins = {}
    for key, digest in base.items():
        if (root / key).is_file() and game.digest(root / key) == digest:
            continue
        options = [BASE / "source-final" / key, earlier / key]
        options += [observe.LAB / m[key] for m in fallback if key in m]
        pins[key] = next(p for p in options if p.is_file() and game.digest(p) == digest)

    def stage(relative, build):
        key = "WayfarerRuntime/" + relative
        src = pins.get(key, root / key)
        assert game.digest(src) == base[key]
        dest = OUT / "source" / key
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(build(src.read_text("utf-8")).encode("utf-8"))
        pins[key] = dest

    def edit(src, old, new):
        assert src.count(old) == 1, old[:80]
        return src.replace(old, new)

    def doors(src):
        start = src.index("struct FGalleyLeafSpec")
        c = src[start:]
        c = edit(c, "{27.50,1.08,1.08}}\n};",
            '''{27.50,1.08,1.08}},
    {TEXT("galley_cabinet"),TEXT("part_01362"),{388.4,208.2,6.0},-FVector::UpVector,84.f,
     {353.4,209.04,44.075},{34.42,.72,35.575},{328.35,208.32,66.15},FVector::ZeroVector}
};
int GalleyIndex(const FString& Id)
{
    for(int I=0;I<UE_ARRAY_COUNT(GalleySpec);++I)if(Id==GalleySpec[I].Action)return I;
    return INDEX_NONE;
}''')
        c = c.replace("I<2;", "I<UE_ARRAY_COUNT(GalleySpec);")
        c = edit(c, "Meshes[2];", "Meshes[UE_ARRAY_COUNT(GalleySpec)];")
        c = edit(c, "        auto* H=NewObject<USceneComponent>(this);",
                 '        if(I==2&&(!Meshes[I]||Meshes[I]->GetMaterialIndex(TEXT("mat_0233"))==INDEX_NONE))continue;\n        auto* H=NewObject<USceneComponent>(this);')
        c = edit(c, "D.Pull=Box(S.Pull,S.HalfPull);", "D.Pull=S.HalfPull.IsNearlyZero()?D.Face.Get():Box(S.Pull,S.HalfPull);")
        c = edit(c, "return GalleyDoors[Id==GalleySpec[0].Action?0:1].Open;",
                 "const int I=GalleyIndex(Id);\n    return I!=INDEX_NONE&&GalleyDoors[I].Open;")
        c = edit(c, "const int I=Id==GalleySpec[0].Action?0:1;",
                 "const int I=GalleyIndex(Id);\n    if(I==INDEX_NONE)return;")
        c = edit(c, "||PawnInPath(S.Pull,S.HalfPull)", "||(!S.HalfPull.IsNearlyZero()&&PawnInPath(S.Pull,S.HalfPull))")
        return src[:start] + c

    def observer(src):
        start = src.index('    if(FParse::Param(FCommandLine::Get(),TEXT("WayfarerDistribution725"))){')
        end = src.index("    if(!ActionsDone)", src.index("if(++Step==9)", start))
        return src[:start] + (TOOLS / "meal_step_runtime_observer.inl").read_text("utf-8") + "\n" + src[end:]

    stage("Private/WayfarerBunkPresentation.cpp", doors)
    stage("Public/WayfarerCabinPresentation.h", lambda s: edit(s,"FGalleyDoor GalleyDoors[2];","FGalleyDoor GalleyDoors[3];"))
    stage("Private/WayfarerGameRuntime.cpp", lambda s: edit(s, 'Id==TEXT("galley_oven"))&&Cabin',
          'Id==TEXT("galley_oven")||Id==TEXT("galley_cabinet"))&&Cabin'))
    stage("Private/WayfarerClientHUD.cpp", lambda s: edit(s, '        if(Id==TEXT("galley_oven")',
          '        if(Id==TEXT("galley_cabinet") && Runtime->Cabin)return Runtime->Cabin->GalleyDoorIsOpen(Id)?TEXT("E 关柜门"):TEXT("E 开柜门");\n        if(Id==TEXT("galley_oven")'))
    stage("Private/WayfarerAssets382Audit.inl", observer)
    return pins, dict(base, **{k: game.digest(v) for k, v in pins.items()})


def build():
    from Build516.benchmark import H
    folder = OUT / "observer"
    pins, wanted = sources()
    receipt = folder / "build.json"
    if not receipt.is_file() or game.read(receipt)["sourceHashes"] != wanted:
        observe.exterior.observe_stop_request()
        game.guard.idle(H)
        with observe.exterior.reserve("build"):
            observe.build(folder, 754, isolated_sources=pins)
    report = game.read(receipt)
    assert report["hostRestored"] and report["sourceHashes"] == wanted
    assert report["sha256"] == game.digest(folder / report["binary"])
    print(folder / report["binary"], flush=True)


if __name__ == "__main__":
    if exe := shutil.which("pwsh.exe"):
        os.environ.setdefault("WF_AUDIT_POWERSHELL", exe)
    use_host_shell()
    with background_scope(OUT, task="K01 isolated mess cabinet E interaction"):
        build()
