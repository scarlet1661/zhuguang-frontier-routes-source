"""Register the two actual clients' captures and package the verified isolated branch."""
from pathlib import Path
import sys,shutil
from PIL import Image,ImageDraw,ImageFont
from client import art,game,out,base,previous
from K01Belly966 import review as movie
from Workflow.shared_markdown import insert_before

sel=Path(game.read(out/"selected-assets.json")["directory"])
root=out/"shipping"/sel.name
old=previous.out/"shipping"/base.name
dest=out/"review"
font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",21)

def compare():
    for mode in ("close","open","detail"):
        a,b=[game.read(v/mode/"capture_summary.json") for v in (old,root)]
        for k in ("localEye","localAim","fov","seedSha256","binarySha256"):
            assert a[k]==b[k],(mode,k)
        assert b["mountFilesSha256"]==game.digest(sel/"mounted/files.json")
        assert len(a["samples"])==len(b["samples"])
        for s,t in zip(a["samples"],b["samples"]):
            for k in ("file","extension","rotation","camera","exposure"):
                assert s[k]==t[k],(mode,k)
    movie.m=sel;movie.root=root;movie.old=old/"close";movie.dest=dest
    movie.video()
    box=(190,200,510,376)
    sheet=Image.new("RGB",(960,608),(24,30,32));labels=ImageDraw.Draw(sheet)
    for y,(idx,state) in enumerate([(90,"盖板敞开"),(102,"半开停帧")]):
        for x,(stage,title) in enumerate(((old,"改前 MAIN966"),(root,"改后 MAIN967"))):
            at=(480*x,304*y)
            labels.text((at[0]+8,at[1]+4),title+"  ·  "+state,font=font,fill="white")
            shot=movie.photo(stage/"close"/f"tick-{idx:03}.png")
            sheet.paste(shot.crop(box).resize((480,264),Image.Resampling.LANCZOS),(at[0],at[1]+38))
    sheet.save(dest/"joint-comparison.jpg",quality=96)
    grey=Image.new("RGB",(1000,359),(24,30,32));labels=ImageDraw.Draw(grey)
    for n,(fn,title) in enumerate((("saddle-a","朝船肩看安装端"),("saddle-b","从另一侧看托座回边"))):
        grey.paste(movie.photo(dest/(fn+".png")).resize((500,321),Image.Resampling.LANCZOS),(n*500,0))
        labels.text((n*500+8,326),title,font=font,fill="white")
    grey.save(dest/"grey-pair.jpg",quality=94)

def playable():
    assert (dest/"cover-cycle.mp4").stat().st_size>10000
    obs=previous.obs; baseline=previous.baseline
    b=game.read(obs/"build.json")
    art.prepare_playable(obs/b["binary"],output=out,build_name="K01-Belly967-"+sel.name,
                         release_manifest=art.NORMAL/"static.json",overlay=sel/"mounted",
                         shipping_symbols=baseline.prev.prior.old.host.prior.mast.previous.prior.views.old.previous.symbols)
    info=game.read(out/"playable.json");launcher=Path(info["workingDirectory"])/"逐光.exe"
    if not launcher.is_file():shutil.copy2(game.read(previous.out/"playable.json")["launcher"],launcher)
    game.write(out/"playable.json",dict(info,launcher=str(launcher),installedOnDesktop=False))
    note="""## MAIN967 · 红隼腹盖左端固定压座（隔离）

- 定位至 part_00719。改为固定在动力肩内侧的短托座，去掉开盖时悬空的斜条；沿用 MAIN966 双扇、折边、压筋与机构。托座安装端嵌入肩壳 0.45 cm，全行程沿铰轴方向与活动件至少隔开约 0.55 cm。
- 普通 Shipping 船腹原机位复验开合、半开和关妥。对照与录像在 Automation/Evidence/K01Belly967/review，隔离启动入口见同级 playable.json。"""
    insert_before(art.LAB.parent/"Starship-Interior/docs/并行开发.md","## MAIN966 ·",note,identity="## MAIN967 ·")

if __name__=="__main__":
    if sys.argv[1]=="review":compare()
    elif sys.argv[1]=="playable":playable()
