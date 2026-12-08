"""Two standing detail views of the B reading zone using the verified K-01 crew code."""
from service_wall_client import SEED, STUDY, exterior, game
from upper_locker_camera import observe, RELEASE

OUT = STUDY / "berth-reading-zone-b"
CREW = STUDY / "berth-header-plain-a/interaction"
DETAILS = OUT / "detail-camera-framed"
VIEWS = {
    "reading-column.png": ((151, -111, 143), (114, -296, 145), 55),
    "book-niche.png": ((248, -127, 138), (329, -283, 119), 55),
}


def observer(views=VIEWS, details=DETAILS):
    (first, first_pose), (second, second_pose) = views.items()
    owner = observe.OWNER
    accepted = game.read(CREW / "observer/build.json")["sourceHashes"]
    assert game.read(CREW / "receipt.json")["result"] == "passed"
    base = observe.LAB / "Plugins/WayfarerRuntime/Source"
    fallback = game.read(RELEASE/"acceptance-plan.json")["options"].get("baseline_sources", {})
    source_pins = STUDY/"living-service-wall-b/b3-long-sweep/oblique-camera/source-pins"
    pins = {}
    for n, sha in accepted.items():
        if n == owner or game.digest(base/n) == sha:
            continue
        choices = [CREW/"source"/n, observe.LAB/fallback[n] if n in fallback else source_pins/n]
        pins[n], *_ = [p for p in choices if p.is_file() and game.digest(p) == sha]
    source = CREW/"source"/owner
    assert game.digest(source) == accepted[owner]
    text = source.read_text("utf-8")
    start = text.index('    if(FParse::Param(FCommandLine::Get(),TEXT("WayfarerDistribution725")))')
    end = text.index('    if(!ActionsDone)', text.index('Set(M,"syntheticCargoLayout",false);return M;',start))
    code = (observe.LAB/"Tools/K01Bedding/wall_camera.inl").read_text("utf-8")
    vector = lambda pos: "FVector("+",".join(map(str,pos))+")"
    for original, replacement in (
        ("FVector(0,15,160)",vector(first_pose[0])),
        ("FVector(122,-125,151)",vector(second_pose[0])),
        ("FVector(210,-234,98)",vector(first_pose[1])),
        ("FVector(220,-296,129)",vector(second_pose[1])),
        ("Step==0?76.:65.",f"Step==0?{first_pose[2]}.:{second_pose[2]}." if first_pose[2]!=second_pose[2] else f"{first_pose[2]}."),
        ("R.RefreshInput();\n        if(++Warm", """R.RefreshInput();
        static AActor* InspectionView=nullptr;
        static UCameraComponent* Lens=nullptr;
        if(!InspectionView){
            InspectionView=R.GetWorld()->SpawnActor<AActor>();
            Lens=NewObject<UCameraComponent>(InspectionView);
            InspectionView->SetRootComponent(Lens); Lens->RegisterComponent();
            Lens->PostProcessSettings=Pilot.Camera->PostProcessSettings;
            Lens->PostProcessBlendWeight=Pilot.Camera->PostProcessBlendWeight;
            Lens->bConstrainAspectRatio=false; Lens->Activate();
        }
        InspectionView->SetActorLocationAndRotation(Ship.TransformPosition(Eye),Angle);
        Lens->SetFieldOfView(Fov);PC->SetViewTarget(InspectionView);
        if(++Warm"""),
        ("Map PolygonCounts=Make({});", """FVector RenderEye; FRotator RenderAngle; PC->GetPlayerViewPoint(RenderEye,RenderAngle);
            if(!Need(FVector::Dist(RenderEye,Ship.TransformPosition(Eye))<.2 && RenderAngle.Equals(Angle,.05),TEXT("detail view matches measured position and angle")))return Result(false);
            Map PolygonCounts=Make({});"""),
        ('{"partTriangles",PolygonCounts}', '{"partTriangles",PolygonCounts},{"renderEye",Ship.InverseTransformPosition(RenderEye).ToString()}'),
        ("if(++Step==2){auto M=Result(true);", "if(++Step==2){PC->SetViewTarget(&Pilot);InspectionView->Destroy();InspectionView=nullptr;Lens=nullptr;auto M=Result(true);"),
        ('TEXT("part_00152"),TEXT("part_00153"),TEXT("part_00154"),TEXT("part_00155")',
         'TEXT("part_00156"),TEXT("part_00158"),TEXT("part_00153"),TEXT("part_02638")'),
        ('TEXT("aisle.png")',f'TEXT("{first}")'),
        ('TEXT("backrest-near.png")',f'TEXT("{second}")'),
    ):
        assert code.count(original)==1,original
        code=code.replace(original,replacement)
    dst = details/"source"/owner
    dst.parent.mkdir(exist_ok=True,parents=True)
    dst.write_bytes((text[:start]+code+text[end:]).encode("utf-8"))
    pins[owner]=dst
    assets=details/"observer"
    expected=dict(accepted,**{owner:game.digest(dst)})
    if not (assets/"build.json").exists() or game.read(assets/"build.json")["sourceHashes"]!=expected:
        exterior.observe_stop_request()
        with exterior.reserve("build"):
            game.guard.idle(game.host)
            observe.build(assets,754,isolated_sources=pins)
    report=game.read(assets/"build.json")
    assert report["hostRestored"] and report["sourceHashes"]==expected
    assert game.digest(assets/report["binary"])==report["sha256"]
    return assets/report["binary"]


def photograph(before=False):
    binary=observer()
    target=OUT/("before/detail-framed/1080" if before else "shipping/detail-framed/1080")
    overlay=(STUDY/"berth-header-fabric-continuous" if before else OUT)/"mounted"
    if before:
        geo={}
        for source in ("bedside-wall-b","berth-reading-lamp-c/reference-fit","berth-postcard-c","berth-shelf-fold-a","berth-header-plain-a"):
            geo.update(game.read(STUDY/source/"geometry.json")["assets"])
    else:
        geo=game.read(OUT/"geometry.json")["assets"]
    def check(m):
        assert m["passed"] and m["normalEntry"] and m["normalSessionUnchanged"]
        for row, (name,(eye,aim,fov)) in zip(m["samples"],VIEWS.items(),strict=True):
            xyz=lambda s: tuple(float(t.split("=")[1]) for t in s.split())
            assert row["file"]==name and xyz(row["cameraLocal"])==eye and xyz(row["targetLocal"])==aim and row["fov"]==fov
            assert all(abs(v-k)<.02 for v,k in zip(xyz(row["renderEye"]),eye))
            assert all(geo[tag]["triangles"]==count for tag,count in row["partTriangles"].items())
            assert row["fabric"]=="M_K01_WovenBolster",row
    pins={"client":game.digest(binary),"mount":game.digest(overlay/"files.json"),"seed":game.digest(SEED)}
    if before and not (target/"captures.json").exists() and (target/"phase-110.json").is_file():
        # The locked before case may have already exited successfully before the
        # host-side recorder checked the full, cumulative triangle reference.
        phase=game.read(target/"phase-110.json")
        safe=game.read(target/"client-safety.json")
        assert phase["actualPackagedClient"] and phase["passed"] and not phase["personalSaveAccessed"]
        assert safe["exitCode"]==safe["endpoints"]==safe["windows"]==0
        check(phase["presentationMetrics"])
        game.write(target/"captures.json",dict(testOnly=True,installed=False,clientSha256=pins["client"],
                   images={n:game.digest(target/n) for n in VIEWS},samples=phase["presentationMetrics"]["samples"]))
        game.write(target/"inputs.json",pins)
    if not (target/"captures.json").exists():
        game.capture("Distribution725",binary=binary,folder=target,bundle_dir=overlay,height=1080,seed=SEED,base_version=786,
                     fixed_step=True,expected_images=list(VIEWS),distribution_check=check)
        game.write(target/"inputs.json",pins)
    result=game.read(target/"captures.json")
    assert pins==game.read(target/"inputs.json") and result["clientSha256"]==pins["client"]
    assert all(game.digest(target/n)==h for n,h in result["images"].items())
    return result["images"]


if __name__=="__main__":
    import sys
    from service_wall_b3_client import background_scope
    from galley_upper_client import use_host_shell
    use_host_shell()
    with background_scope(DETAILS,task="K-01 B applique and book niche inspection"):
        if "before" in sys.argv:
            print(photograph(before=True),flush=True)
        elif "after" in sys.argv:
            images=photograph()
            paired=game.read(OUT/"paired.json")
            paired.update(details=images, detailAfter="shipping/detail-framed/1080",detailBefore="before/detail-framed/1080")
            game.write(OUT/"paired.json",paired)
            print(images,flush=True)
        else:
            print(observer(),flush=True)
