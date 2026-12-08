"""Take matched runtime photos of the merged stern, shoulders and radiator interface."""
from pathlib import Path
import os
import shutil
import sys

from shell828_assets import LAB, OUT, NAMES
sys.path.insert(0,str(LAB/"Tools/K01Bedding"))
from living_photo821 import observer_client, game
from galley_upper_client import use_host_shell
from service_wall_b3_client import background_scope, packet

PHOTO = OUT/"photography"
PREVIOUS = OUT.parent/"K01HullOutlet827/photography"
SEED = OUT.parent/"Surface577/terminal-r10/shipping/720/crew-seed.json"
IMAGES = ["stern-whole.png","stern-shoulder-roof.png"]
RINGS = ("part_02475","part_02476")


def camera(side=False):
    source = (PREVIOUS/"outlet-camera.inl").read_text("utf8")
    # Retain the original camera, exposure, screenshot pipeline and warm-up.
    # The second station looks down across the full stern towards the near shoulder.
    changes = {
        "const FVector Ring(-1117,470,128);":"const FVector Ring(-590,410,205);" if side else "const FVector Ring(-930,115,205);",
        "Ring+(FullEye-Ring)*0.47":"FVector(-1250,1940,610)" if side else "FVector(-2160,1270,1000)",
        "Close?40.f:64.f":"Close?47.f:64.f",
        'TEXT("part_02475"),TEXT("part_02476")':",".join(f'TEXT("{p}")' for p in (*RINGS,*NAMES)),
        "starboard-outlet-close.png":IMAGES[1],
    }
    for original, new in changes.items():
        assert source.count(original)==1,original
        source = source.replace(original,new)
    if side:
        source=source.replace("const bool Close=Step==1;","const bool Close=true;")
        source=source.replace(IMAGES[1],"starboard-fold.png").replace("if (++Step==2)","if (++Step==1)")
    return observer_client(PHOTO/("side-observer" if side else "observer"),source)


def shoot(state, height, side=False, fit=False, merged=False):
    assert state in ("before","after") and height in (720,1080)
    previous = PREVIOUS/"after-overlay"
    frozen = game.read(PREVIOUS/"after/1080/captures.json")
    for name,sha in game.read(previous/"files.json").items():
        assert game.digest(previous/name)==sha
    overlay = previous if state=="before" else packet(previous,OUT/"bundle",PHOTO/"after-overlay")
    if fit:
        assert state=="after"
        fitted=OUT/("final" if merged else "stern-fit")/"photography"
        fitted.mkdir(exist_ok=True,parents=True)
        overlay=packet(previous,OUT/"final/bundle",fitted/"after-overlay") if merged else packet(overlay,OUT/"stern-fit/bundle",fitted/"after-overlay")
        if merged:
            listed=game.read(overlay/"files.json")
            assert not set(listed).intersection(game.read(OUT/"bundle/files.json"))
            assert not set(listed).intersection(game.read(OUT/"stern-fit/bundle/files.json"))
    exe = camera(side)
    root = PHOTO/"starboard" if side else PHOTO
    target = (fitted/("starboard" if side else "") if fit else root)/state/str(height)
    pins = dict(observer=game.digest(exe),overlay=game.digest(overlay/"files.json"),seed=game.digest(SEED))
    old = frozen["samples"][0]
    geometry = None if state=="before" else game.read(OUT/"reopen.json")
    if fit:
        geometry.update(game.read(OUT/"stern-fit/reopen.json"))

    def check(metrics):
        assert metrics["passed"] and metrics["normalEntry"] and metrics["normalSessionUnchanged"]
        if side:
            full, = metrics["samples"]
            close=full
            assert close["file"]=="starboard-fold.png"
        else:
            full,close = metrics["samples"]
            assert [full["file"],close["file"]] == IMAGES
            assert all(full[k]==old[k] for k in ("camera","rotation","exposure","fov","external"))
        assert close["exposure"]==old["exposure"] and close["fov"]==47 and close["external"]
        assert set(full["meshParts"]) == set(NAMES).union(RINGS)
        assert full["meshParts"] == close["meshParts"]
        for key, part in full["meshParts"].items():
            if key in RINGS:
                assert part == old["meshParts"][key]
            else:
                assert part["mesh"].split(".")[0] == NAMES[key] and part["collision"] == 0,(key,part)
                if geometry:
                    assert part["triangles"] == sum(geometry[key]["lods"][0]["triangles"]),(key,part)
        if geometry:
            baseline = game.read(root/"before"/str(height)/"captures.json")["samples"]
            for prior,row in zip(baseline,metrics["samples"],strict=True):
                assert all(row[k]==v for k,v in prior.items() if k!="meshParts")
                for key in NAMES:
                    assert all(row["meshParts"][key][k]==v for k,v in prior["meshParts"][key].items() if k!="triangles")

    if not (target/"captures.json").is_file():
        game.capture("Distribution725",binary=exe,folder=target,height=height,seed=SEED,base_version=821,
                     bundle_dir=overlay,fixed_step=True,expected_images=["starboard-fold.png"] if side else IMAGES,distribution_check=check)
        game.write(target/"inputs.json",pins)
    assert game.read(target/"inputs.json")==pins
    phase = game.read(target/"phase-110.json")
    check(phase["presentationMetrics"])
    assert phase["actualPackagedClient"] and not any(phase[k] for k in ("personalSaveAccessed","nativeWindow","osInput"))
    safety = game.read(target/"client-safety.json")
    assert safety["exitCode"]==safety["windows"]==safety["endpoints"]==0
    for name,sha in game.read(target/"captures.json")["images"].items():
        assert game.digest(target/name)==sha
    print(target,flush=True)


def review(fit=False,merged=False):
    from PIL import Image, ImageDraw, ImageFont
    from importlib.util import module_from_spec, spec_from_file_location
    spec=spec_from_file_location("outlet_comparison",PREVIOUS/"compare.py")
    comparison=module_from_spec(spec)
    spec.loader.exec_module(comparison)
    boxes={"stern":(482,450,890,872),"shoulder":(1100,420,1600,820),"radiator":(702,245,1200,440),
           "hangarReference":(23,90,270,225)}
    report={}
    destination=OUT/("final" if merged else "stern-fit")/"photography" if fit else PHOTO
    captured=game.read(destination/"after/1080/captures.json")
    baseline=game.read(OUT/"stock.json")
    before=game.read(PHOTO/"before/1080/captures.json")["samples"][0]["meshParts"]
    assert all(before[p]["triangles"]==sum(baseline[p]["lods"][0]["triangles"]) for p in NAMES)
    for name in IMAGES:
        a=(PREVIOUS/"after/1080" if name==IMAGES[0] else PHOTO/"before/1080")/name
        b=destination/"after/1080"/name
        assert game.digest(b)==captured["images"][name]
        old,new=comparison.rgb(a),comparison.rgb(b)
        assert old.size==new.size==(1920,1080)
        regions=boxes if name==IMAGES[1] else {"whole":(0,0,1920,1080)}
        differences={k:comparison.measure(old,new,box) for k,box in regions.items()}
        if name==IMAGES[1]:
            assert all(differences[k]["pixelsAbove12"]>100 for k in ("stern","shoulder","radiator")),differences
            assert differences["hangarReference"]["pixelsAbove12"]<100
            if fit:
                first=comparison.rgb(PHOTO/"after/1080"/name)
                fit_diff={k:comparison.measure(first,new,box) for k,box in regions.items()}
                assert fit_diff["stern"]["pixelsAbove12"]>1000,fit_diff
                assert all(fit_diff[k]["pixelsAbove12"]<100 for k in ("radiator","shoulder","hangarReference")),fit_diff
                differences["firstPassVsSternFit"]=fit_diff
        else:
            repeated=comparison.rgb(PHOTO/"before/1080"/name)
            differences["archiveVsRepeatedB827"]=comparison.measure(old,repeated,(0,0,*old.size))
            assert differences["whole"]["pixelsAbove12"] > differences["archiveVsRepeatedB827"]["pixelsAbove12"]
        board=Image.new("RGB",(2244,676),"#19232a")
        draw=ImageDraw.Draw(board)
        font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",25)
        for i,(frame,label) in enumerate(((old,"B827　改前"),(new,"828　改后"))):
            draw.text((i*1124+14,5),label,font=font,fill="#f1f3f4")
            board.paste(frame.resize((1120,630),Image.Resampling.LANCZOS),(i*1124,46))
        pair=destination/(Path(name).stem+"-pair.png")
        board.save(pair)
        report[name]=dict(before=str(a),after=str(b),beforeSHA=game.digest(a),afterSHA=game.digest(b),
                          comparison=str(pair),regions=differences)
    game.write(destination/"review.json",report)


def side_review():
    from PIL import Image, ImageDraw, ImageFont
    root=PHOTO/"starboard"
    board=Image.new("RGB",(2244,676),"#19232a")
    font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",25)
    draw=ImageDraw.Draw(board)
    for i,(state,label) in enumerate((("before","B827　改前"),("after","828　右舷动力肩"))):
        folder=root/state/"1080"
        path=folder/"starboard-fold.png"
        assert game.digest(path)==game.read(folder/"captures.json")["images"][path.name]
        with Image.open(path) as frame:
            assert frame.size==(1920,1080)
            board.paste(frame.resize((1120,630),Image.Resampling.LANCZOS),(i*1124,46))
        draw.text((14+i*1124,5),label,font=font,fill="#f1f3f4")
    board.save(root/"starboard-fold-pair.png")


if __name__=="__main__":
    if shell:=shutil.which("pwsh.exe"):
        os.environ.setdefault("WF_AUDIT_POWERSHELL",shell)
    use_host_shell()
    PHOTO.mkdir(exist_ok=True,parents=True)
    with background_scope(PHOTO,task="K01 faceted shell matched Shipping photography"):
        if sys.argv[1]=="review":
            review()
        elif sys.argv[1]=="review-fit":
            review(fit=True)
        elif sys.argv[1]=="after-fit":
            for height in (1080,720):
                shoot("after",height,fit=True)
            review(fit=True)
        elif sys.argv[1]=="after-final":
            for height in (1080,720):
                shoot("after",height,fit=True,merged=True)
            review(fit=True,merged=True)
        elif sys.argv[1]=="starboard":
            for state in ("before","after"):
                shoot(state,1080,side=True)
            side_review()
        elif sys.argv[1]=="starboard-review":
            side_review()
        else:
            for height in (1080,720):
                shoot(sys.argv[1],height)
