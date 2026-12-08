"""Pair original pixels with the isolated ship capture at the same lid position."""
import sys
import shutil
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from K01Rail970.client import cap, art, game, base, out, previous
from Workflow.shared_markdown import insert_before

sel = Path(game.read(out/"selected-assets.json")["directory"])
old = previous.out/"shipping"/base.name
new = out/"shipping"/sel.name
dst = out/"review"
dst.mkdir(exist_ok=True)
font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",20)

def pair_and_check(*,out=out,old=old,new=new,base=base,sel=sel,dst=dst,
                   labels=("改前 · MAIN969","改后 · MAIN970")):
    for size in (720,1080):
        a = game.read(old/str(size)/"capture_summary.json")
        b = game.read(new/str(size)/"capture_summary.json")
        for key in ("binarySha256","seedSha256","localEye","localAim","height","fov"):
            assert a[key]==b[key],key
        for m, folder in ((a,base),(b,sel)):
            assert m["mountFilesSha256"]==game.digest(folder/"mounted/files.json")
        before = next(s for s in a["samples"] if s["file"]=="prime.png")
        after = next(s for s in b["samples"] if s["file"]=="prime.png")
        for key in ("fov","exposure","extension","rotation","camera","parts"):
            assert before[key]==after[key],key
        state = game.read(new/str(size)/"phase-110.json")
        assert state["passed"] and state["actualPackagedClient"] and not state["personalSaveAccessed"]
    assert game.read(sel/"create.json")==game.read(sel/"reopen.json")
    fit = game.read(out/"fit.json")
    assert fit["output"] == game.read(sel/"recipe.json")["rows"]["part_02488"]["sha256"]
    sources = [old/"1080/prime.png",new/"1080/prime.png"]
    crop=(5,245,612,539)
    sheet=Image.new("RGB",(1226,332),(25,30,31))
    draw=ImageDraw.Draw(sheet)
    for i,(src,label) in enumerate(zip(sources,labels)):
        x=i*619
        draw.text((x+10,4),label,font=font,fill="white")
        with Image.open(src) as pic:
            assert pic.size==(1920,1080)
            sheet.paste(pic.crop(crop),(x,38))
    sheet.save(dst/"rail-before-after.png")
    grey=Image.new("RGB",(915,197),(25,30,31))
    draw=ImageDraw.Draw(grey)
    for i,(name,label) in enumerate((("grey-belly","船腹斜视"),("grey-side","侧视"),("grey-rail","同侧视 · 只看梁体"))):
        with Image.open(dst/(name+".png")) as pic:
            grey.paste(pic.resize((305,158),Image.Resampling.LANCZOS),(305*i,39))
        draw.text((305*i+8,4),label,font=font,fill="white")
    grey.save(dst/"angles.jpg",quality=94)
    game.write(dst/"sources.json",dict(before=str(sources[0]),after=str(sources[1]),crop=crop,
               camera=after["camera"],exposure=after["exposure"],extension=after["extension"]))

def playable(*,out=out,sel=sel,previous_out=previous.out,prefix="K01-Rail970-"):
    build=game.read(cap.obs/"build.json")
    art.prepare_playable(cap.obs/build["binary"],output=out,build_name=prefix+sel.name,
                         release_manifest=art.NORMAL/"static.json",overlay=sel/"mounted",
                         shipping_symbols=cap.baseline.prev.prior.old.host.prior.mast.previous.prior.views.old.previous.symbols)
    info=game.read(out/"playable.json")
    launcher=Path(info["workingDirectory"])/"逐光.exe"
    if not launcher.is_file():
        shutil.copy2(game.read(previous_out/"playable.json")["launcher"],launcher)
    game.write(out/"playable.json",dict(info,launcher=str(launcher),installedOnDesktop=False))

if __name__=="__main__":
    if sys.argv[-1]=="playable":
        playable()
    elif sys.argv[-1]=="record":
        assert (dst/"rail-before-after.png").is_file() and (out/"playable.json").is_file()
        note="""## MAIN970 · 红隼防擦梁靠门端内收（隔离）

- 沿用 MAIN969，局部修整 part_02488 内的米白防擦梁。梁头缩短 3.8 cm，最后 8 cm 沿船宽的最大外凸由 6.38 cm 收至 0.54 cm。肩框维持原形，本段两件交线 0。
- 隔离 Shipping 已拍船腹同机位 720p 与 1080p，同曝光与盖板姿态复用 MAIN969 改前。实拍对照及多视角灰模在 Automation/Evidence/K01Rail970/review。隔离客户端见同级 playable.json。"""
        insert_before(art.LAB.parent/"Starship-Interior/docs/并行开发.md","## MAIN969 ·",note,identity="## MAIN970 ·")
    else:
        pair_and_check()

