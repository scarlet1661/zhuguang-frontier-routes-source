"""Compare the unchanged boarding-camera baseline and the selected isolated build."""
from pathlib import Path
import hashlib
import json
import sys

from PIL import Image
import numpy as np

tools=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(tools))
from K01NoseSkid976.review import panel
from Workflow.shared_markdown import insert_before

ev=tools.parent/"Automation/Evidence"
out=ev/"K01ShoulderPump981"
review=out/"review"
read=lambda p:json.loads(p.read_bytes())
dest=Path(read(out/"selected-assets.json")["directory"])
before=ev/"K01NoseSkin979/shipping/c6428be1676e"
after=out/"shipping"/dest.name
which="haven-glass.png"
fit=read(out/"model/fit.json")
mesh=read(out/"model/manifest.json")["parts"]["part_02488"]
assert read(dest/"create.json")==read(dest/"reopen.json")
assert sum(read(dest/"reopen.json")["part_02488"]["sections"].values())==mesh["triangles"]
pics=()
sizes={}
for height in (1080,720):
    a,b=(p/str(height) for p in (before,after))
    reports=[read(s/"captures.json") for s in (a,b)]
    rows=[next(s for s in r["samples"] if s["file"]==which) for r in reports]
    assert reports[0]["clientSha256"]==reports[1]["clientSha256"]
    assert all(rows[0][k]==rows[1][k] for k in ("camera","rotation","fov","exposure","vpWidth","vpHeight"))
    event=read(b/"phase-110.json")
    assert event["passed"] and event["actualPackagedClient"]
    assert not any(event[k] for k in ("personalSaveAccessed","osInput","nativeWindow"))
    parts=rows[1]["meshParts"]
    assert parts["part_02488"]["triangles"]==mesh["triangles"] and parts["part_02488"]["collision"]==0
    assert parts["forward"]["triangles"]==85089
    frames=[s/which for s in (a,b)]
    assert all(hashlib.sha256(p.read_bytes()).hexdigest()==r["images"][which] for p,r in zip(frames,reports))
    box=tuple(round(x*height/1080) for x in (481,560,552,607))
    crops=[np.asarray(Image.open(p).convert("RGB").crop(box),int) for p in frames]
    change=np.abs(crops[0]-crops[1]).max(2)
    sizes[str(height)]={"pumpChangedPixelsOver16":int((change>16).sum()),"pumpROI":box}
    assert sizes[str(height)]["pumpChangedPixelsOver16"]>70
    if height==1080:
        pics=frames
labels=["改前 · MAIN979 实拍","B 横装筒泵 · MAIN981 实拍"]
for name,box,width in [("boarding-full.jpg",None,760),("pump-pair.jpg",(454,488,711,619),511)]:
    panel(review/name,[(label,path,box) for label,path in zip(labels,pics)],width)
panel(review/"grey-views.jpg",[(label,review/("grey-"+tag+".png"),None) for tag,label in [
    ("mounted","随船装配 · 正面"),("inlet","斜侧 · 管颈与两道脚座"),("back","拆视 · 背部回管与底脚")]],370)
game=read(out/"playable.json")
assert Path(game["launcher"]).is_file() and dest.name in game["workingDirectory"] and not game["installedOnDesktop"]
(review/"verification.json").write_text(json.dumps(dict(nativeTriangles=mesh["triangles"],fit=fit,images=sizes,
    before=str(pics[0]),after=str(pics[1]),launcher=game["launcher"],installedOnDesktop=False),indent=2),encoding="utf8")
insert_before(tools.parent.parent/"Starship-Interior/docs/并行开发.md","## MAIN980 ·",
    "## MAIN981 · 红隼登船侧横装筒泵 B（隔离）\n\n"
    "沿 MAIN980 隔离挂载替换登船侧 part_02488，弯管接横装筒身，两道抱箍各有内外脚座，回管接入舱后壁。保留其它 37,093 个肩舱三角。导入重开一致；登船侧 720p 与 1080p 普通 Shipping 复用 MAIN979 同机位改前，MAIN980 扶手仍在。原片、局部对照、三向灰模和复核见 Automation/Evidence/K01ShoulderPump981/review，隔离入口见同级 playable.json。",
    identity="## MAIN981 ·")
print(sizes,game["launcher"])
