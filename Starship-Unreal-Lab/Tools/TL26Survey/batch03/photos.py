"""Index the actual original PNGs and make paired, equally scaled review plates."""
from pathlib import Path
from urllib.parse import quote
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scope import ART,OUT,B2,G2,read,write,sha

def glovebox_grey():
    font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",20)
    panels=[("front","窗口与手套口"),("side","侧面折板"),("rear","背部与底脚")]
    sheet=Image.new("RGB",(1476,338),(22,27,31));draw=ImageDraw.Draw(sheet)
    draw.text((10,5),"手套箱 A · 作者 Blender 灰模",font=font,fill="white")
    sums=read(OUT/"package-receipt.json")[G2]["files"]
    for i,(suffix,caption) in enumerate(panels):
        rel="views/B3_05_shell_"+suffix+"_grey_cand.png"
        source=ART/G2/rel
        assert sha(source)==sums[rel]
        with Image.open(source) as im:
            im=im.convert("RGB")
            im.thumbnail((482,267),Image.Resampling.LANCZOS)
            sheet.paste(im,(i*492+(492-im.width)//2,37+(267-im.height)//2))
        draw.text((i*492+12,305),caption,font=font,fill="white")
    (OUT/"review").mkdir(exist_ok=True)
    sheet.save(OUT/"review/glovebox-grey.jpg",quality=94)

def main():
    cameras=read(OUT/"camera-index.json")["views"]
    proofs={}
    for group,source,side in ((B2,"B2","after"),(OUT,"before","before"),(OUT,"after","after")):
        for height in (720,1080):
            folder=group/"shipping"/side/str(height)
            record=read(folder/"capture.json")
            assert record["ordinaryShipping"]
            run=read(folder/"tl26-run.json")
            rows={i["file"]:i for i in run["images"]}
            for fn,im in record["images"].items():
                proofs[source,height,fn]=(folder/fn,im,rows[fn],record["inputs"]["binary"],run["inspectionLightScale"])
    lines=["# 听澜 BATCH-03 普通 Shipping 原图","","每行左右图采用同一眼点、朝向、水平视场和灯光。B2 为改前，B3 为改后。部件展示机位在客户端内仍拍完整装配，窗框爆炸机位显示装配状态。","","| 机位与姿态 | 720p 改前 | 720p 改后 | 1080p 改前 | 1080p 改后 |","|---|---|---|---|---|"]
    entries={}
    for name,cam in cameras.items():
        by_height={}
        links=[]
        for h in (720,1080):
            row={}
            for side in ("before","after"):
                ref=cam[side];tag=ref["source"];fn=ref["file"]
                path,meta,measure,exe,light=proofs[tag,h,fn]
                assert sha(path)==meta["sha256"] and abs(float(light)-.065)<1e-5
                assert np.linalg.norm(np.asarray(measure["measuredEye"])-cam["eye"])<.003
                assert np.linalg.norm(np.asarray(measure["target"])-cam["target"])<.003
                assert abs(measure["hfov"]-cam["horizontalFOV"])<.0003
                row[side]=dict(path=str(path),sha256=meta["sha256"],binary=exe,ordinary=True)
                links.append("[PNG]("+quote(os.path.relpath(path,OUT).replace(os.sep,"/"),safe="/.")+")")
            assert row["before"]["binary"]==row["after"]["binary"]
            by_height[str(h)]=row
        entries[name]=dict(uses=cam["uses"],eye=cam["eye"],target=cam["target"],hfov=cam["horizontalFOV"],images=by_height)
        labels=" / ".join(dict.fromkeys(x["name"] for x in cam["uses"]))
        lines.append("| "+labels+" | "+" | ".join(links)+" |")
    write(OUT/"originals.json",entries)
    (OUT/"原图对照.md").write_text("\n".join(lines)+"\n",encoding="utf8")
    review=OUT/"review";review.mkdir(exist_ok=True)
    font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",22)
    small=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",18)
    selected=[("prep-closed","B2_04_prep_work_mat","准备间工作位","手套箱闭合"),
              ("prep-open","B2_04_prep_work_mat-tray","同一准备间工作位","锁舌收回，门上滑，工作盘抽出"),
              ("archive","B2_06_archive_near_mat","留样架近景","建模姿态"),
              ("archive-open","B3_12_archive_open_mat","留样架","样匣全抽，两根压条翻开"),
              ("cradle","B3_04_prep_cradle_drawn_mat","准备间卧座","托芯抽出"),
              ("service","B2_01_service_reach_mat","探臂检修位","采样头与样筒")]
    for slug,alias,title,subtitle in selected:
        key=next(k for k,v in entries.items() if any(s["name"]==alias for s in v["uses"]))
        imgs=[]
        for side in ("before","after"):
            with Image.open(entries[key]["images"]["1080"][side]["path"]) as src:
                imgs.append(src.convert("RGB").resize((748,421),Image.Resampling.LANCZOS))
        board=Image.new("RGB",(1514,487),(19,24,30));d=ImageDraw.Draw(board)
        d.text((9,5),title+"　"+subtitle,font=font,fill=(238,242,245))
        d.text((9,35),"改前　BATCH-02",font=small,fill=(202,208,213))
        d.text((757,35),"改后　BATCH-03",font=small,fill=(202,208,213))
        for im,x in zip(imgs,(6,760)):board.paste(im,(x,62))
        board.save(review/(slug+".jpg"),quality=94,subsampling=0)
    print("Verified paired originals",len(entries),"at both output sizes",flush=True)

if __name__=="__main__":
    import sys
    if sys.argv[1:]!=["grey"]:main()
    glovebox_grey()
