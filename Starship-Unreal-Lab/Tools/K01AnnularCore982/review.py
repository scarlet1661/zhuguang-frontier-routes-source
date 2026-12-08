"""Compare the two observed berth resolutions and collect actual departure evidence."""
from pathlib import Path
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01AnnularCore982.client import out,base,reference,game,ev
from Workflow.shared_markdown import insert_before

dest=Path(game.read(out/"selected-assets.json")["directory"])
stage=out/"shipping"/dest.name
review=out/"review"
font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",21)
def sheet(path,items,width):
    crops=[]
    for source,box,title in items:
        with Image.open(source) as original:
            image=original.convert("RGB")
        if box:
            image=image.crop(box)
        size=(width,round(image.height*width/image.width))
        crops.append((image.resize(size,Image.Resampling.LANCZOS),title))
    result=Image.new("RGB",(len(items)*(width+6)-6,crops[0][0].height+37),(23,29,32))
    draw=ImageDraw.Draw(result)
    for i,(image,title) in enumerate(crops):
        result.paste(image,(i*(width+6),37))
        draw.text((i*(width+6)+9,2),title,font=font,fill="#f0eee7")
    result.save(path,quality=95)

def main():
    review.mkdir(exist_ok=True)
    receipt={"mount":str(dest),"berth":{}}
    for height in (720,1080):
        old,new=[root/str(height) for root in (reference,stage)]
        reports=[game.read(d/"captures.json") for d in (old,new)]
        samples=[next(x for x in r["samples"] if x["file"]=="stern-whole.png") for r in reports]
        assert reports[0]["clientSha256"]==reports[1]["clientSha256"]
        for k in ("camera","fov","rotation","exposure","vpWidth","vpHeight"):
            assert samples[0][k]==samples[1][k],k
        phase=game.read(new/"phase-110.json")
        assert phase["passed"] and phase["actualPackagedClient"] and not phase["personalSaveAccessed"]
        paths=[d/"stern-whole.png" for d in (old,new)]
        images=[np.asarray(Image.open(p).convert("RGB")) for p in paths]
        counts=[]
        for b in [(397,588,464,684),(733,675,827,794)]:
            x,y,u,v=(round(n*height/1080) for n in b)
            crops=[im[y:v,x:u] for im in images]
            counts.append(dict(nearWhite=[int((im.min(axis=2)>225).sum()) for im in crops],
                               changed=int((np.abs(crops[0].astype(int)-crops[1]).max(axis=2)>15).sum())))
        receipt["berth"][height]={"images":[str(p) for p in paths],"camera":samples[1]["camera"],"cores":counts}
        if height==1080:
            for name,box,w in (("stern-comparison.jpg",None,800),("core-comparison.jpg",(317,486,975,865),615)):
                sheet(review/name,[(p,box,t) for p,t in zip(paths,("MAIN981 · 停泊","MAIN982 · A 内收环口"))],w)
    sheet(review/"grey-views.jpg",[(review/("grey-"+key+".png"),None,title) for key,title in
        (("axial","正后 · 内收环口"),("oblique","尾斜 · 完整喷口"),("section","纵向半剖 · 环后凹腔"))],370)
    game.write(review/"verification.json",receipt)
    if "power" in sys.argv:
        folder=out/"powered"/dest.name/"1080"
        report=game.read(folder/"phase-110.json")
        assert report["actualPackagedClient"] and report["passed"] and not report["personalSaveAccessed"]
        receipt["departure"]=report["presentationMetrics"]["samples"][0]
        game.write(review/"verification.json",receipt)
        assert (out/"playable.json").exists()
        insert_before(ev.parents[2]/"Starship-Interior/docs/并行开发.md","## MAIN981 ·",
            "## MAIN982 · 红隼双主喷口 A 内收环口（隔离）\n\n"
            "两只发光内芯沿原插座保留点火定位，原中央锥和辐条改为盲孔短喉与环口压边，壳体端面为凹腔让位。"
            "沿用 MAIN981 的隔离整船。原尾斜机位停泊 720p／1080p、独立档起飞点火 1080p，"
            "整船、局部、剖切灰模与点火记录见 Automation/Evidence/K01AnnularCore982/review，独立运行入口见同级 playable.json。",
            identity="## MAIN982 ·")
if __name__=="__main__":
    main()
