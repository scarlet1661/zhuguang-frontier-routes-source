"""Match the source camera and measure the steepest bit of the photographed join."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image
from client import game,art,base,out,prior
from K01Rail970 import review as compare
from K01Rail972.review import detail_sheet,split_contours
from Workflow.shared_markdown import insert_before

sel=Path(game.read(out/"selected-assets.json")["directory"])
old=prior.out/"shipping"/base.name
new=out/"shipping"/sel.name
dst=out/"review"
dst.mkdir(exist_ok=True)

def edge_heights(grey):
    # Locate the cream-to-dark transition at interpolated luma 75 in the
    # original subregion, using identical sampling on the two Shipping frames.
    result=[]
    for x in range(320,411):
        strip=grey[420:474,x].astype(float)
        j=np.flatnonzero(strip<75.)[0]
        assert j>0
        result.append(420+j-1+(strip[j-1]-75.)/(strip[j-1]-strip[j]))
    return np.array(result)

def verify():
    compare.pair_and_check(out=out,old=old,new=new,base=base,sel=sel,dst=dst,
                           labels=("改前 · MAIN972","改后 · MAIN973"))
    photos=[]
    for folder in (old,new):
        with Image.open(folder/"1080/prime.png") as im:
            photos.append(im.convert("RGB"))
    greys=[np.asarray(im.convert("L")) for im in photos]
    paths=[edge_heights(g) for g in greys]
    rises=[float(np.max(y[:-12]-y[12:])) for y in paths]
    upper=[(g[371:410,260:461:10]<80).sum(0) for g in greys]
    result=dict(maxRiseOver12PxBefore=rises[0],maxRiseOver12PxAfter=rises[1],
                upperWidthMaxDelta=int(np.max(abs(upper[0]-upper[1]))),
                doubleEdgeBefore=split_contours(greys[0]),doubleEdgeAfter=split_contours(greys[1]))
    print(result)
    assert rises[1]<2.5 and rises[1]<.55*rises[0] and not result["doubleEdgeAfter"],result
    assert min(upper[1])>=2 and result["upperWidthMaxDelta"]<=2,result
    game.write(dst/"screen-check.json",result)
    detail_sheet(photos,dst)

if __name__=="__main__":
    if sys.argv[-1]=="playable":
        compare.playable(out=out,sel=sel,previous_out=prior.out,prefix="K01-Rail973-")
    elif sys.argv[-1]=="record":
        metrics=game.read(dst/"screen-check.json")
        assert game.read(out/"playable.json")["installedOnDesktop"] is False
        note=f"""## MAIN973 · 红隼防擦梁底边缓坡（隔离）

- 基于 MAIN972，让米白漆面下沿与深色翻边沿同一段 38.5 cm 曲线渐收，平接门侧壳底。只修 part_02488 下缘，肩框及上缝沿用。
- 隔离 Shipping 两档原船腹机位复拍。1080p 接头区域横向每 12 像素的最大抬升由 {metrics['maxRiseOver12PxBefore']:.1f} 降至 {metrics['maxRiseOver12PxAfter']:.1f} 像素；无双重明暗边。前后实拍与多视角灰模见 Automation/Evidence/K01Rail973/review，隔离入口见同级 playable.json。"""
        insert_before(art.LAB.parent/"Starship-Interior/docs/并行开发.md","## MAIN972 ·",note,identity="## MAIN973 ·")
    else:
        verify()

