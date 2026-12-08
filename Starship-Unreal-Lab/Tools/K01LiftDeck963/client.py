"""Mount the two side-mounted saddles on the isolated MAIN962 loader."""
from pathlib import Path
import sys, os, shutil, subprocess
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01LiftDeck962 import client as old
from K01Mast955 import client as mast
game,art=old.game,old.art
out=old.out.parent/here.name
obs=out/"observer"


def build():
    pins=game.read(old.obs/"build.json")["sourceHashes"]
    normal=game.read(art.NORMAL/"acceptance-plan.json")["options"]["baseline_sources"]
    dirs=[old.obs,*sorted(out.parent.glob("K01*/observer"),reverse=True)]
    src={}
    for k,h in pins.items():
        choices=[art.LAB/"Plugins/WayfarerRuntime/Source"/k]
        if k in normal:choices.append(art.LAB/normal[k])
        choices.extend(d/Path(k).name for d in dirs if d!=obs)
        src[k]=next(p for p in choices if p.is_file() and game.digest(p)==h)
    obs.mkdir(parents=True,exist_ok=True)
    def edit(name,changes):
        k=old.prev.priv+name
        t=src[k].read_text("utf8")
        for a,b in changes:t=old.prev.replace(t,a,b)
        src[k]=obs/name;src[k].write_bytes(t.encode())
    edit("WayfarerMechanisms.cpp",[
        ('if(C && S(O,TEXT("actor"))==TEXT("contact_0063")){',
         '''const auto ContactId=S(O,TEXT("actor"));
            if(C && (ContactId==TEXT("contact_0063") || ContactId==TEXT("contact_0075") || ContactId==TEXT("contact_0077"))){'''),
        ('auto* DeckActor=Actors.FindRef(TEXT("part_00494"));',
         '''const TCHAR* MeshId=ContactId==TEXT("contact_0063")?TEXT("part_00494"):
                    ContactId==TEXT("contact_0075")?TEXT("part_00534"):TEXT("part_00540");
                auto* DeckActor=Actors.FindRef(MeshId);''')])
    anchor='            FrozenTrip.Reset();'
    edit("WayfarerAssets382Audit.inl",[
        (anchor,(here/"sweep.inl").read_text("utf8")+"\n"+anchor),
        ('if(Mesh && Mesh->GetStaticMesh() && Mesh->IsVisible())++FeetSeen;',
         '''if(Mesh && Mesh->GetStaticMesh() && Mesh->IsVisible()){
                            ++FeetSeen;
                            if(Ext>.9999f){
                                const bool Positive=A->ActorHasTag(TEXT("part_00534"));
                                const auto T=Mesh->GetComponentTransform();
                                FCollisionQueryParams Q(SCENE_QUERY_STAT(OuterSaddle),true);
                                auto Vertical=[&](double X){FHitResult Hit;
                                    return Mesh->LineTraceComponent(Hit,T.TransformPosition(FVector(X,0.,25.)),T.TransformPosition(FVector(X,0.,-25.)),Q);};
                                const double Side=Positive?1.:-1.;
                                if(!Need(Mesh->GetCollisionEnabled()!=ECollisionEnabled::NoCollision &&
                                    !Vertical(-Side*12.) && Vertical(Side*10.),TEXT("saddle contact follows outboard steel and clears former pad")))return Result(false);
                            }
                        }''')])
    expected={k:game.digest(f) for k,f in src.items()}
    if not (obs/"build.json").is_file() or game.read(obs/"build.json")["sourceHashes"]!=expected:
        with art.exterior.reserve("build"):
            game.guard.idle(old.host.H)
            old.host.observer.builder.build(obs,809,isolated_sources=src)
    return game.read(obs/"build.json")


def run():
    b=build()
    base=Path(game.read(old.out/"selected-assets.json")["directory"])
    template=(out.parent/"K01LiftDeck958/native_import.py").read_text("utf8")
    native=out/"native_import.py"
    assert template.count('name=="batch_002_part_00494"')==2
    native.write_bytes(template.replace('name=="batch_002_part_00494"','name in ("batch_002_part_00534","batch_002_part_00540")').encode())
    rows={k:dict(r,fbx=str(out/"model"/r["fbx"])) for k,r in game.read(out/"model/manifest.json")["parts"].items()}
    dest=old.stage_builder.stage(prior=base,out=out,here=here,packages=[r["asset"] for r in rows.values()],
        ancestors=[Path(game.read(mast.out/"guard-assets/selected-assets.json")["base"])],
        native_script=native,extra_recipe={"rows":rows},layer="z"*138+"LiftDeck963_127_P")
    before=Path(game.read(old.out/"captures.json")["after"])
    shots=out/"shipping"/dest.name/b["sha256"][:12]/"720"
    phase=shots/"phase-110.json"
    cam=game.read(before/"capture_summary.json")
    if not phase.is_file() or not game.read(phase)["passed"]:
        subprocess.run([sys.executable,"-X","utf8",str(old.prev.prior.out/"capture.py"),"capture","--obs",str(obs),
            "--mount",str(dest/"mounted"),"--eye",*map(str,cam["localEye"]),"--aim",*map(str,cam["localAim"]),
            "--fov",str(cam["fov"]),"--height","720","--poses","0.89:raising.png+1:load-rise.png","--out",str(shots)],check=True)
    res=game.read(phase)
    assert res["actualPackagedClient"] and not res["personalSaveAccessed"] and res["presentationMetrics"]["normalSessionUnchanged"]
    ref={s["file"]:s for s in game.read(before/"phase-110.json")["presentationMetrics"]["samples"]}
    for f in res["presentationMetrics"]["samples"]:
        for k in ("camera","rotation","fov","exposure","extension","vpWidth","vpHeight","parts"):
            assert f[k]==ref[f["file"]][k],k
    assert any(x["pass"] and x["name"]=="normal unloading returned freight to dock" for x in res["checks"])
    game.write(out/"captures.json",dict(before=str(before),after=str(shots),overlay=str(dest)))


if __name__=="__main__":
    if shell:=shutil.which("pwsh.exe"):os.environ.setdefault("WF_AUDIT_POWERSHELL",shell)
    art.use_host_shell()
    with art.background_scope(out,task="Outer cargo lift saddles and stow sweep"):run()
