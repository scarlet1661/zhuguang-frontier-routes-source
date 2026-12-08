"""Show both corrections in the original uncropped playing view and in matched crops."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import sys,shutil
from client import game,art,base,out,prior,capture
from Workflow.shared_markdown import insert_before
sel=Path(game.read(out/"selected-assets.json")["directory"])
new=out/"shipping"/sel.name
before=prior.out/"shipping"/base.name
review=out/"review";review.mkdir(exist_ok=True)
font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",21)
def compare(mode):
    a,b=[game.read(q/mode/"capture_summary.json") for q in (before,new)]
    assert b["mountFilesSha256"]==game.digest(sel/"mounted/files.json")
    assert a["mountFilesSha256"]==game.digest(base/"mounted/files.json")
    assert all(a[k]==b[k] for k in ("binarySha256","localEye","localAim","fov","seedSha256"))
    proof=game.read(new/mode/"phase-110.json")
    assert proof["passed"] and proof["actualPackagedClient"] and not proof["personalSaveAccessed"]
    assert len(a["samples"])==len(b["samples"])
    fields=("file","camera","rotation","exposure","extension","parts")
    assert all(all(s[k]==t[k] for k in fields) for s,t in zip(a["samples"],b["samples"]))

def sheets():
    compare("close")
    im=Image.new("RGB",(1040,540),(26,31,33));d=ImageDraw.Draw(im)
    for iy,(filename,state) in enumerate((("tick-090.png","敞开"),("tick-102.png","半开"))):
        for ix,(src,ver) in enumerate(((before,"MAIN967 改前"),(new,"MAIN968 改后"))):
            pic=Image.open(src/"close"/filename).convert("RGB")
            x,y=ix*520,iy*270
            d.text((x+10,y+5),ver+"  ·  "+state,font=font,fill="white")
            im.paste(pic.crop((120,185,560,383)).resize((520,234),Image.Resampling.LANCZOS),(x,y+35))
    im.save(review/"sill-comparison.jpg",quality=96)
    from K01LiftDeck965.review import check,video
    shots,_=check(new/"close")
    video(new/"close",range(78,121),shots,review/"closing.mp4",15)
    game.write(review/"comparison-sources.json",{"before":str(before/"close"),"after":str(new/"close"),
              "poses":["tick-090.png","tick-102.png"],"crop":[120,185,560,383],
              "sheetSha256":game.digest(review/"sill-comparison.jpg")})

def playable():
    sweep=game.read(out/"sill-sweep.json")
    assert not sweep["candidateContacts"] and not sweep["trackedLoaderCandidatePairs"]
    assert sweep["foldedSlideLateralClearanceLowerBoundCm"]>0 and sweep["stairAnchorMaxErrorCm"]<.025
    assert sweep["testedUnderlipSha256"]==game.read(sel/"recipe.json")["rows"]["batch_005_part_01125"]["sha256"]
    obs=capture.obs;baseline=capture.baseline
    b=game.read(obs/"build.json")
    art.prepare_playable(obs/b["binary"],output=out,build_name="K01-Belly968-"+sel.name,
                         release_manifest=art.NORMAL/"static.json",overlay=sel/"mounted",
                         shipping_symbols=baseline.prev.prior.old.host.prior.mast.previous.prior.views.old.previous.symbols)
    info=game.read(out/"playable.json");entry=Path(info["workingDirectory"])/"逐光.exe"
    if not entry.is_file():shutil.copy2(game.read(prior.out/"playable.json")["launcher"],entry)
    game.write(out/"playable.json",dict(info,launcher=str(entry),installedOnDesktop=False))
def finish():
    compare("detail")
    record=game.read(review/"comparison-sources.json")
    assert Path(record["after"])==new/"close" and record["sheetSha256"]==game.digest(review/"sill-comparison.jpg")
    assert (review/"closing.mp4").stat().st_size>0 and (review/"sill-comparison.jpg").is_file()
    assert Path(game.read(out/"playable.json")["launcher"]).is_file()
    note="""## MAIN968 · 红隼登船肩梁收口和门槛下衬（隔离）

- 重整 part_02488 靠门端的防擦梁与上框下缘。part_01125 原来伸出门槛的单面片换为固定门槛左右两端的短折边，中部给舷梯收放留空。最外缘从船体 Y 417 收至 349.5 cm，门槛外缘 350 cm。
- 普通 Shipping 船腹原机位与 MAIN967 同姿态对照。两扇腹盖各 201 姿态与新折边穿面为零。按客户端 121 个收回姿态复核舷梯梁、货台、两侧支座，未出现新增穿面。实拍见 Automation/Evidence/K01Belly968/review，隔离入口见同级 playable.json。"""
    insert_before(art.LAB.parent/"Starship-Interior/docs/并行开发.md","## MAIN967 ·",note,identity="## MAIN968 ·")
if __name__=="__main__":
    if sys.argv[1]=="sheets":sheets()
    if sys.argv[1]=="playable":playable()
    if sys.argv[1]=="finish":finish()
