"""Check the original belly view and measure the visible dark strip at the tip."""
import sys
import numpy as np
from PIL import Image
from client import game,art,base,out,prior
from pathlib import Path
from K01Rail970 import review as comparison
from Workflow.shared_markdown import insert_before

sel=Path(game.read(out/"selected-assets.json")["directory"])
old=prior.out/"shipping"/base.name
new=out/"shipping"/sel.name
dst=out/"review"
dst.mkdir(exist_ok=True)

def check():
    comparison.pair_and_check(out=out,old=old,new=new,base=base,sel=sel,dst=dst,
                              labels=("改前 · MAIN970","改后 · MAIN971"))
    rays=game.read(out/"underlip-rays.json")
    x0,y0,x1,y1=rays["screenRect"]
    counts=[]
    seam_rows=[]
    seam_widths=[]
    for path in (old,new):
        with Image.open(path/"1080/prime.png") as image:
            grey=np.asarray(image.convert("L"))
        counts.append(int((grey[y0:y1,x0:x1]<80).sum()))
        # Fixed columns across the upper seam in the two original frames.
        stripes=grey[371:410,260:461:10]
        seam_rows.append(stripes.argmin(0)+371)
        seam_widths.append((stripes<80).sum(0))
    result=dict(lowerRect=rays["screenRect"],lumaBelow=80,lowerBefore=counts[0],lowerAfter=counts[1],
                upperSeamColumns=len(seam_rows[0]),upperMaxShiftPx=int(abs(seam_rows[1]-seam_rows[0]).max()),
                upperMaxWidthDeltaPx=int(abs(seam_widths[1]-seam_widths[0]).max()))
    assert rays["afterDarkReturnHits"]==0
    assert counts[1]<counts[0]*.3 and result["upperMaxShiftPx"]<=1 and min(seam_widths[1])>=2,result
    game.write(dst/"edge-check.json",result)
    print(result)

if __name__=="__main__":
    if sys.argv[-1]=="playable":
        comparison.playable(out=out,sel=sel,previous_out=prior.out,prefix="K01-Rail971-")
    elif sys.argv[-1]=="record":
        assert (dst/"edge-check.json").is_file() and (out/"playable.json").is_file()
        note="""## MAIN971 · 红隼防擦梁下沿贴壳（隔离）

- 在 MAIN970 上单换 part_02488。下沿朝门柱渐收，藏入侧壳；上沿与原肩框保留。原船腹机位 1080p 梁头小范围的深色回边几何射线命中从 344 降到 0，肩框与梁体无穿插。
- 隔离 Shipping 完成 720p、1080p 同姿态同曝光对照。前后实拍、多视角灰模、下沿与上缝的像素复核见 Automation/Evidence/K01Rail971/review，独立启动入口见同级 playable.json。"""
        insert_before(art.LAB.parent/"Starship-Interior/docs/并行开发.md","## MAIN970 ·",note,identity="## MAIN971 ·")
    else:
        check()

