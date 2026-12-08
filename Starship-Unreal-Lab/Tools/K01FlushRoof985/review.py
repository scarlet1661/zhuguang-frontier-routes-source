"""Create a matched roof photographic plate from unaltered Shipping frames."""
from pathlib import Path
import sys
from PIL import Image, ImageDraw, ImageFont

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01FlushRoof985.client import game, out, previous, base
from K01Spine983.review import pair
from Workflow.shared_markdown import insert_before

def main():
    mount=Path(game.read(out/"selected-assets.json")["directory"])
    dst=out/"review"
    row=game.read(out/"model/hatches.json")
    assert game.digest(out/"model"/row["fbx"])==game.read(mount/"recipe.json")["rows"][row["part"]]["sha256"]
    assert game.read(mount/"create.json")==game.read(mount/"reopen.json")
    # The mounted pack carrying the centre spine is the same in both clients.
    rail_layer=game.read(previous.prior.out/"selected-assets.json")["overlay"]+".ucas"
    expected=game.read(base/"mounted/files.json")[rail_layer]
    assert game.read(mount/"mounted/files.json")[rail_layer]==expected
    views={}
    for h in (720,1080):
        dirs=[previous.out/"shipping"/base.name/str(h),out/"shipping"/mount.name/str(h)]
        a,b=[game.read(d/"captures.json") for d in dirs]
        p,q=a["samples"][0],b["samples"][0]
        assert a["clientSha256"]==b["clientSha256"]
        assert all(p[k]==q[k] for k in ("file","camera","rotation","fov","exposure","vpWidth","vpHeight"))
        assert game.digest(dirs[0]/"crew-seed.json")==game.digest(dirs[1]/"crew-seed.json")
        images=[d/"roof-service.png" for d in dirs]
        for src,report in zip(images,(a,b)):
            assert game.digest(src)==report["images"][src.name]
        phase=game.read(dirs[1]/"phase-110.json")
        assert phase["passed"] and phase["actualPackagedClient"] and not phase["personalSaveAccessed"]
        views[h]=dict(camera=q["camera"],rotation=q["rotation"],fov=q["fov"],exposure=q["exposure"],
                      before=a["images"],after=b["images"])
    crop=(432,177,1552,687)
    sheet=Image.new("RGB",(960,936),(26,30,31));draw=ImageDraw.Draw(sheet)
    font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",19)
    for y,im,label in zip((0,468),images,("改前  MAIN984","改后  MAIN985 · 齐平蒙皮盖 A")):
        draw.text((12,y+2),label,font=font,fill=(244,242,232))
        with Image.open(im) as frame:
            sheet.paste(frame.convert("RGB").crop(crop).resize((960,437),Image.Resampling.LANCZOS),(0,y+30))
    sheet.save(dst/"roof-before-after.jpg",quality=95,subsampling=0)
    pair(dst/"grey-pair.jpg",dst/"grey-roof.png",dst/"grey-port.png",
         ["模型灰模 · 机顶斜俯","模型灰模 · 反侧贴近盖面"],width=640)
    launcher=Path(game.read(out/"playable.json")["launcher"])
    assert launcher.is_file()
    game.write(dst/"comparison.json",dict(sources=views,crop=crop,spinePackSha256=expected,
                                         fit=game.read(out/"model/fit.json"),launcher=str(launcher)))
    insert_before(previous.art.LAB.parent/"Starship-Interior/docs/并行开发.md","## MAIN984 ·",
        """## MAIN985 · 红隼机顶 A 版齐平蒙皮盖（隔离）

- 两侧原凸盖、双层盖脚和长压面改为随船壳起伏的嵌板，盖面距周边蒙皮标称 0.05 cm。保留四只沉入拉扣。现装圆喷口的位置与口沿保持原样，局部蒙皮接到口沿。中央三段盖沿用原包。
- 同一普通 Shipping、相同独立档和机顶机位完成 720p / 1080p 前后对照。原图、同框对比和两角度灰模在 Automation/Evidence/K01FlushRoof985；隔离入口见 playable.json。桌面未发布。""",identity="## MAIN985 ·")

if __name__=="__main__":main()
