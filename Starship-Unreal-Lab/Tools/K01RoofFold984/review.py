"""Review the paired folds on untouched Shipping pixels at both resolutions."""
from pathlib import Path
import sys
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from K01RoofFold984.client import game,prior,base,out
from K01Spine983.review import pair
from Workflow.shared_markdown import insert_before

dest=Path(game.read(out/"selected-assets.json")["directory"])
review=out/"review"
review.mkdir(exist_ok=True)
def mask(side,height):
    # Project the common outer boundary; statistics exclude handles, the rail and the skyline.
    pitch,yaw=np.radians([-25.217077,-43.208224])
    forward=np.array([np.cos(pitch)*np.cos(yaw),np.cos(pitch)*np.sin(yaw),np.sin(pitch)])
    right=np.array([-np.sin(yaw),np.cos(yaw),0.]);up=np.cross(forward,right)
    w=height*16//9; focal=w/2/np.tan(np.radians(47/2))
    poly=[]
    for x,y,angle in ((442,210,0),(276,210,90),(276,186,180),(442,186,270)):
        for theta in np.radians(np.linspace(angle,angle+90,8)):
            xx=x+18*np.cos(theta);yy=y+18*np.sin(theta)
            z=344.8-.163*(yy-230)-.013*(xx-196)-13.8*(side<0)
            ray=np.array([xx,yy*side,z])-[-946,1151,1001]
            poly.append((w/2+focal*(ray@right)/(ray@forward),height/2-focal*(ray@up)/(ray@forward)))
    img=Image.new("L",(w,height))
    ImageDraw.Draw(img).polygon(poly,fill=255)
    return np.asarray(img)>0

def main():
    result={}
    for height in (720,1080):
        before=prior.out/"shipping"/base.name/str(height);after=out/"shipping"/dest.name/str(height)
        files=[p/"roof-service.png" for p in (before,after)]
        reports=[game.read(p/"captures.json") for p in (before,after)]
        assert reports[0]["clientSha256"]==reports[1]["clientSha256"]
        frames=[r["samples"][0] for r in reports]
        for k in ("file","camera","rotation","fov","exposure","vpWidth","vpHeight"):
            assert frames[0][k]==frames[1][k],k
        for r,file in zip(reports,files):
            assert r["images"]["roof-service.png"]==game.digest(file)
        luma=[np.asarray(Image.open(p).convert("L"),dtype=float) for p in files]
        result[height]={}
        for side in (-1,1):
            valid=mask(side,height)
            result[height][str(side)]=[round(float(np.percentile(y[valid],95)-np.percentile(y[valid],5)),1) for y in luma]
        if height==1080:
            pair(review/"roof-compare.jpg",*files,["MAIN983  改前 · 机顶","MAIN984  改后 · 同机位同曝光"],(460,240,1480,633),900)
            pair(review/"far-compare.jpg",*files,["远侧白盖 · 改前","远侧白盖 · 改后"],(687,260,999,373),555)
    pair(review/"grey-pair.jpg",review/"grey-oblique.png",review/"grey-detail.png",["隔离灰模 · 两盖和纵轨","隔离灰模 · 反向斜视"],width=620)
    game.write(review/"check.json",dict(luminanceRangeP95MinusP05=result,roofViewsMatch=True,
        unchangedRail=game.read(base/"recipe.json")["rows"]["batch_013_part_02507"]["sha256"]))
    assert Path(game.read(out/"playable.json")["launcher"]).is_file()
    insert_before(prior.art.LAB.parent/"Starship-Interior/docs/并行开发.md","## MAIN983 ·",
        """## MAIN984 · 红隼机顶两侧米白盖板折边（隔离）

- 沿用 MAIN983 三段线槽盖和原有拉手。只改两侧压面内缘，折边横向展开至 14.55 cm，深 8.18 cm。开口平面投影维持 202 × 60 cm。两盖各取 841 个点复核到下方船壳的竖向余量，最小值为远侧 7.72 cm、近侧 21.52 cm。
- 普通 Shipping 复用 MAIN983 同机位、同曝光的机顶原片，补拍 MAIN984 的 720p 与 1080p。实拍对照、远侧局部与分离灰模见 Automation/Evidence/K01RoofFold984/review，隔离启动入口见同级 playable.json。""",
        identity="## MAIN984 ·")
    return result
if __name__=="__main__":print(main())
