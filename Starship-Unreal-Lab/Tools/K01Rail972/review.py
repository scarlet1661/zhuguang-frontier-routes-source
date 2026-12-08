"""Review the full shoulder crop and the exact triangular notch in the user view."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from K01Rail972.client import game,art,base,out,prior
from K01Rail970 import review as compare
from Workflow.shared_markdown import insert_before

sel=Path(game.read(out/"selected-assets.json")["directory"])
old=prior.out/"shipping"/base.name
new=out/"shipping"/sel.name
dst=out/"review"
dst.mkdir(exist_ok=True)

def split_contours(image):
    # A pointed slot appears as a dark interruption followed by a second
    # strip of light paint before the main dark belly. Test neighboring
    # columns as well, so a shifted notch does not count as a correction.
    duplicate=[]
    for x in range(246,415):
        values=image[418:485,x]
        dark=(values[:-1]<68)&(values[1:]<68)
        bright=(values[:-1]>104)&(values[1:]>104)
        idx=np.flatnonzero(dark)
        if len(idx) and bright[idx[0]+2:idx[-1]].any():
            duplicate.append(x)
    return duplicate

def verify():
    compare.pair_and_check(out=out,old=old,new=new,base=base,sel=sel,dst=dst,
                           labels=("改前 · MAIN971","改后 · MAIN972"))
    photos=[]
    for folder in (old,new):
        with Image.open(folder/"1080/prime.png") as image:
            photos.append(image.convert("RGB"))
    greys=[np.asarray(image.convert("L")) for image in photos]
    lower=[split_contours(image) for image in greys]
    stripes=[i[371:410,260:461:10] for i in greys]
    widths=[(s<80).sum(0) for s in stripes]
    upper=int(abs(widths[0]-widths[1]).max())
    rays=game.read(out/"contour.json")
    assert len(rays["before"]) and not rays["after"]
    result=dict(doubleEdgeBefore=lower[0],doubleEdgeAfter=lower[1],upperMaxWidthDeltaPx=upper)
    print("double contour columns / upper seam:", len(lower[0]),len(lower[1]),upper)
    game.write(dst/"screen-check.json",result)
    detail_sheet(photos,dst)
    assert len(lower[1])<max(2,len(lower[0])*.15) and upper<=2 and min(widths[1])>=2,result

def detail_sheet(photos,dst):
    with Image.open(dst/"rail-before-after.png") as pair:
        board=Image.new("RGB",(pair.width,pair.height+203),(25,30,31))
        board.paste(pair,(0,0))
        top=pair.height
    font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",18)
    draw=ImageDraw.Draw(board)
    for i,photo in enumerate(photos):
        x=619*i
        draw.text((x+10,top+4),"下沿接头 · 同一位置放大",font=font,fill=(217,222,224))
        crop=photo.crop((238,404,515,479)).resize((607,164),Image.Resampling.LANCZOS)
        board.paste(crop,(x,top+35))
    board.save(dst/"joint-comparison.png")

if __name__=="__main__":
    if sys.argv[-1]=="playable":
        compare.playable(out=out,sel=sel,previous_out=prior.out,prefix="K01-Rail972-")
    elif sys.argv[-1]=="record":
        assert (out/"playable.json").is_file()
        evidence=game.read(dst/"screen-check.json")
        note=f"""## MAIN972 · 红隼防擦梁与米白侧壳底边过渡（隔离）

- 复用 MAIN971。将防擦梁漆面下缘沿侧壳底边放顺，使梁底的翻边在两根轮廓线交会之前逐渐转入壳内，保留上缝及靠门梁头。改动仅在 part_02488 局部。
- 普通 Shipping 已完成原船腹机位的 720p、1080p 对照，复用 MAIN971 改前。1080p 双重明暗边界从 {len(evidence['doubleEdgeBefore'])} 列降为 {len(evidence['doubleEdgeAfter'])} 列。前后局部原大、同倍率放大与多视角灰模见 Automation/Evidence/K01Rail972/review，独立启动入口见同级 playable.json。"""
        insert_before(art.LAB.parent/"Starship-Interior/docs/并行开发.md","## MAIN971 ·",note,identity="## MAIN972 ·")
    else:
        verify()

