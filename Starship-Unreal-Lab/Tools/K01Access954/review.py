"""Check the actual Shipping pairs, then lay out equal native-pixel crops for the player."""
from pathlib import Path
import json
from PIL import Image, ImageDraw, ImageFont

lab=Path(__file__).resolve().parents[2]
ev=lab/"Automation/Evidence"
out=ev/"K01Access954"; review=out/"review"; prior=ev/"K01Access953"
def read(p):return json.loads(p.read_bytes())
mount=Path(read(out/"selected-assets.json")["directory"])
base=Path(read(prior/"selected-assets.json")["directory"])
native=read(mount/"reopen.json")
rows=read(out/"model/manifest.json")["parts"]
assert native==read(mount/"create.json") and native.keys()==rows.keys()
assert all(n["sections"]==rows[k]["sectionTriangles"] for k,n in native.items())
close=[prior/"detail/after"/base.name,out/"detail"/mount.name/"1080"]
full=[out/"rail-and-feet"/k for k in ("before","after")]
field=("camera","rotation","fov","vpWidth","vpHeight","exposure","extension","file")
seen=[]
for dirs in (full,close):
    records=[read(path/"phase-110.json") for path in dirs]
    for r in records:assert r["passed"] and r["actualPackagedClient"] and not r["personalSaveAccessed"]
    a,b=[r["presentationMetrics"]["samples"] for r in records]
    for s,t in zip(a,b,strict=True):
        assert all(s[k]==t[k] for k in field)
        for n,p in s["parts"].items():
            assert all(p[k]==t["parts"][n][k] for k in ("location","rotation","scale","collision"))
    seen.append([s["extension"] for s in b])
hashes=[read(p/"capture_summary.json") for p in full]
assert hashes[0]["binarySha256"]==hashes[1]["binarySha256"]
assert [Path(r["mountDir"]).resolve() for r in hashes]==[(p/"mounted").resolve() for p in (base,mount)]
assert all(r["ubtCalls"]==0 for r in hashes)
wide=[ev/c/"shipping"/h/"1080" for c,h in [(prior.name,base.name),(out.name,mount.name)]]
labels=["MAIN953 · 改前","MAIN954 · 改后"]
def board(name,paths,titles,rect=None,width=650):
    tiles=[]
    for p in paths:
        with Image.open(p) as source:
            image=source.convert("RGB")
            if rect:image=image.crop(rect)
            tiles.append(image.resize((width,round(width*image.height/image.width)),Image.Resampling.LANCZOS))
    font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",22)
    frame=Image.new("RGB",((width+8)*len(tiles)+8,51+tiles[0].height),(26,31,33))
    draw=ImageDraw.Draw(frame)
    for i,(tile,label) in enumerate(zip(tiles,titles,strict=True)):
        x=8+i*(width+8)
        draw.text((x+3,7),label,font=font,fill=(241,242,236))
        frame.paste(tile,(x,44))
    frame.save(review/(name+".jpg"),quality=95,subsampling=0)

board("full-pair",[p/"stair.png" for p in full],labels,(440,100,1530,927),680)
board("close-pair",[p/"boarding-joint.png" for p in close],labels,(965,250,1910,934),610)
board("gate-pair",[p/"boarding-joint.png" for p in close],labels,(35,100,831,753),515)
board("boarding-pair",[p/"haven-glass.png" for p in wide],labels,(330,335,1620,815),680)
board("grey",[review/"grey-stair.png",review/"grey-flight.png"],["灰模 · 整梯与交接栏门","灰模 · 两段梯梁与踏步前缘"],width=600)
board("sequence",[close[1]/f for f in ("boarding-joint.png","turning.png","stowed.png")],
      ["展开","收回途中","完全收回"],(25,125,1885,903),430)
playable=read(out/"playable.json")
assert Path(playable["launcher"]).is_file() and mount.name in playable["workingDirectory"] and not playable["installedOnDesktop"]
report={"baseline":base.name,"selection":mount.name,"nativeParts":len(native),"sourceTriangles":sum(r["triangles"] for r in rows.values()),
        "actualPoses":seen,"comparedAt":field, "closeHeights":[1080,720],"launcher":playable["launcher"]}
(out/"review.json").write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf-8")
