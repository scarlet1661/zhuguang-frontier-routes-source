"""Review only the new guard-to-hull joint, using the preceding isolated captures."""
import json
from pathlib import Path
import sys
import numpy as np
from PIL import Image
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01NoseReturn978.review import panel,read,full_pair
from Workflow.shared_markdown import insert_before

ev=here.parents[1]/"Automation/Evidence"
out=ev/here.name
old=ev/"K01NoseReturn978"
review=out/"review"
titles=("MAIN978 · 改前","MAIN979 · 船壳接入护板")
part="SM_K01_ForwardShell829"

def main():
    mount=read(out/"selected-assets.json")
    base,sel=map(Path,(mount["base"],mount["directory"]))
    row=read(out/"model/manifest.json")["parts"][part]
    assert read(sel/"recipe.json")["rows"][part]["sha256"]==row["sha256"]
    assert read(sel/"create.json")==read(sel/"reopen.json")
    report={}
    for height in (720,1080):
        dirs=[case/"shipping"/path.name/str(height) for case,path in ((old,base),(out,sel))]
        captures=[read(d/"captures.json") for d in dirs]
        assert captures[0]["clientSha256"]==captures[1]["clientSha256"]
        samples=[next(s for s in r["samples"] if s["file"]=="haven-glass.png") for r in captures]
        for d in dirs:
            p=read(d/"phase-110.json")
            assert p["actualPackagedClient"] and p["passed"] and not any(p[k] for k in ("nativeWindow","osInput","personalSaveAccessed"))
        assert all(samples[0][k]==samples[1][k] for k in ("camera","rotation","fov","exposure","meshParts","vpWidth","vpHeight"))
        pics=[d/"haven-glass.png" for d in dirs]
        with Image.open(pics[0]) as l, Image.open(pics[1]) as r:
            box=tuple(round(i*height/1080) for i in (1360,623,1545,708))
            dif=np.abs(np.array(l.convert("RGB").crop(box),int)-np.array(r.convert("RGB").crop(box),int)).max(2)
        report[height]=int(np.sum(dif>8))
        assert report[height]>100
        if height==1080:
            panel(review/"nose-pair.png",[(label,p,(1280,534,1575,733)) for label,p in zip(titles,pics)],465)
            full_pair(pics,titles=titles,destination=review/"boarding-full.jpg")
    panel(review/"clay-side-pair.png",[(label,d/"review/clay-side.png",(14,27,514,282)) for label,d in zip(titles,(old,out))],450)
    panel(review/"clay-views.jpg",[(label,review/("clay-"+tag+".png"),None) for label,tag in
          (("斜侧","side"),("从船底看","under"),("护板拆视","separate"))],360)
    result=dict(base=base.name,selected=sel.name,section=row["upperTransitions"],changedCropPixelsOver8=report)
    (review/"verification.json").write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf8")
    if "--record" in sys.argv:
        assert Path(read(out/"playable.json")["launcher"]).is_file()
        insert_before(ev.parents[2]/"Starship-Interior/docs/并行开发.md","## MAIN978 ·",
            "## MAIN979 · 红隼机鼻护板与两舷蒙皮顺接（隔离）\n\n"
            "- 上沿与相邻船壳共同成形，米白肩面连续落到石墨护板，共用交界顶点和法线。尾端接防擦梁，前端收至鼻灯。MAIN978 的下折面逐点保留。\n"
            "- 使用 MAIN978 的改前画面，与普通 Shipping 的登船侧 720p/1080p 对照同机位、同曝光。图片、灰模和原帧索引见 Automation/Evidence/K01NoseSkin979/review。",
            identity="## MAIN979 ·")
    print(result)

if __name__=="__main__":
    main()
