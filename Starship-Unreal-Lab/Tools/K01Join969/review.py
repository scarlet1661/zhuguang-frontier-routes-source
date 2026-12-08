"""Match the two client captures to MAIN968 and prepare the player's comparison."""
from pathlib import Path
import sys,shutil
from PIL import Image,ImageDraw,ImageFont
from client import out,base,game,prior,art,cap
from Workflow.shared_markdown import insert_before
sel=Path(game.read(out/"selected-assets.json")["directory"])
dst=out/"review";dst.mkdir(exist_ok=True)
old=prior.out/"shipping"/base.name
new=out/"shipping"/sel.name
font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",20)
def check():
    for size,previous in ((1080,"detail"),(720,"close")):
        a=game.read(old/previous/"capture_summary.json");b=game.read(new/str(size)/"capture_summary.json")
        assert a["mountFilesSha256"]==game.digest(base/"mounted/files.json")
        assert b["mountFilesSha256"]==game.digest(sel/"mounted/files.json")
        for key in ("localEye","localAim","fov","height","seedSha256","binarySha256"):
            assert a[key]==b[key],key
        for s,t in zip(a["samples"],b["samples"] if size==1080 else b["samples"][:1]):
            for key in ("file","camera","rotation","exposure","extension","parts"):assert s[key]==t[key],key
        p=game.read(new/str(size)/"phase-110.json")
        assert p["passed"] and p["actualPackagedClient"] and not p["personalSaveAccessed"]
    recipe=game.read(sel/"recipe.json");j=game.read(out/"joints-check.json")
    assert recipe["rows"]["part_02488"]["sha256"]==j["meshSha256"] and j["afterTrianglePairs"]==0
    assert recipe["packages"]==["/Game/K01ShellMatch830/Meshes/part_02488"]
    assert game.read(sel/"reopen.json")==game.read(sel/"create.json")
def sheets():
    crop=(5,245,612,539)
    w,h=crop[2]-crop[0],crop[3]-crop[1]
    img=Image.new("RGB",(2*w+12,h+38),(25,30,31));draw=ImageDraw.Draw(img)
    for i,(src,title) in enumerate(((old/"detail","MAIN968 · 改前"),(new/"1080","MAIN969 · 改后"))):
        x=i*(w+12);draw.text((x+8,3),title,font=font,fill="white")
        with Image.open(src/"prime.png") as pic:img.paste(pic.crop(crop),(x,38))
    img.save(dst/"shoulder-before-after.png")
    grey=Image.new("RGB",(915,197),(26,30,32));draw=ImageDraw.Draw(grey)
    for i,(name,title) in enumerate((("grey-belly","船腹斜视"),("grey-side","侧视"),("grey-rail","同侧视 · 单看防擦梁"))):
        with Image.open(dst/(name+".png")) as pic:grey.paste(pic.resize((305,158),Image.Resampling.LANCZOS),(305*i,39))
        draw.text((305*i+7,5),title,font=font,fill="white")
    grey.save(dst/"angles.jpg",quality=94)
    game.write(dst/"sources.json",dict(mount=sel.name,before=str(old/"detail/prime.png"),
                 after=str(new/"1080/prime.png"),crop=crop,sha256=game.digest(dst/"shoulder-before-after.png")))
def playable():
    b=game.read(cap.obs/"build.json")
    art.prepare_playable(cap.obs/b["binary"],output=out,build_name="K01-Join969-"+sel.name,
        release_manifest=art.NORMAL/"static.json",overlay=sel/"mounted",
        shipping_symbols=cap.baseline.prev.prior.old.host.prior.mast.previous.prior.views.old.previous.symbols)
    info=game.read(out/"playable.json");entry=Path(info["workingDirectory"])/"逐光.exe"
    if not entry.is_file():shutil.copy2(game.read(prior.out/"playable.json")["launcher"],entry)
    game.write(out/"playable.json",dict(info,launcher=str(entry),installedOnDesktop=False))
if __name__=="__main__":
    if sys.argv[-1]=="playable":playable()
    else:
        check();sheets()
        note="""## MAIN969 · 红隼登船侧肩框与防擦梁接头（隔离）

- 在 MAIN968 上单换 part_02488。肩框从原侧面直接折回，防擦梁沿原截面过渡到圆钝端头。同一段复读 FBX 的两件三角面交线检查，MAIN968 有 137 对，候选 0 对。
- 普通 Shipping 复用船腹机位，720p、1080p；1080p 同姿态原片及局部对照在 Automation/Evidence/K01Join969/review。隔离客户端见同级 playable.json。"""
        insert_before(art.LAB.parent/"Starship-Interior/docs/并行开发.md","## MAIN968 ·",note,identity="## MAIN969 ·")
