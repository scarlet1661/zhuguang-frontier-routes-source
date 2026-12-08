"""Pair only matching production-rendered frames and record the native door travel."""
from pathlib import Path
import sys
from PIL import Image, ImageDraw, ImageFont
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from client import out,ev,game,base,movie

sel=Path(game.read(out/"selected-assets.json")["directory"])
review=out/"review"
review.mkdir(exist_ok=True)
font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",20)

def sheet(filename, rows, tile_width):
    tiles=[]
    for row in rows:
        line=[]
        for path,box,title in row:
            with Image.open(path) as im:
                pic=im.convert("RGB")
                if box:
                    pic=pic.crop(box)
                pic=pic.resize((tile_width,int(pic.height*tile_width/pic.width)),Image.Resampling.LANCZOS)
            line.append((pic,title))
        tiles.append(line)
    heights=[max(p.height for p,_ in row)+40 for row in tiles]
    canvas=Image.new("RGB",(max(len(row) for row in tiles)*(tile_width+8)-8,sum(heights)),(24,29,31))
    draw=ImageDraw.Draw(canvas)
    top=0
    for row,h in zip(tiles,heights):
        for col,(pic,title) in enumerate(row):
            left=col*(tile_width+8)
            draw.text((left+7,top+2),title,font=font,fill="white")
            canvas.paste(pic,(left,top+35))
        top+=h
    canvas.save(review/filename)

def verify():
    assert game.read(sel/"create.json")==game.read(sel/"reopen.json")
    expected=game.read(sel/"recipe.json")["rows"]
    assert len(expected)==6
    measurements=[]
    for size in (720,1080):
        for view in (("belly","entry","overview") if size==720 else ("belly","entry")):
            folders=[ev/"K01Rail973/shipping"/base.name/str(size) if view=="belly"
                     else out/"shipping"/base.name/view/str(size),out/"shipping"/sel.name/view/str(size)]
            reports=[game.read(d/"capture_summary.json") for d in folders]
            for k in ("binarySha256","seedSha256","localEye","localAim","fov","height"):
                assert reports[0][k]==reports[1][k],k
            for report,asset in zip(reports,(base,sel)):
                assert report["mountFilesSha256"]==game.digest(asset/"mounted/files.json")
            for file in (["prime.png"] if view=="belly" else ["leaf-closed.png","leaf-opening.png"]):
                frames=[next(s for s in r["samples"] if s["file"]==file) for r in reports]
                for k in ("camera","rotation","fov","exposure"):
                    assert frames[0][k]==frames[1][k],k
                assert abs(frames[0]["extension"]-frames[1]["extension"])<.005
                a,b=[np.array(Image.open(d/file).convert("RGB"),dtype=int) for d in folders]
                pix=int(np.sum(np.max(abs(a-b),axis=2)>12))
                assert pix>500
                info=dict(view=view,file=file,height=size,changedPixelsOver12=pix)
                if view!="belly":
                    gaps=[]
                    for i,d in enumerate(folders):
                        phase=game.read(d/"phase-110.json")
                        assert phase["passed"] and phase["actualPackagedClient"] and not phase["personalSaveAccessed"]
                        metrics=next(m for m in phase["presentationMetrics"]["checks382"] if m.get("frame")==file)
                        gaps.append(metrics["clearGapCm"])
                        if i:
                            for n,r in expected.items():
                                active=metrics["doorParts"][r["sourcePart"]]
                                assert active["asset"].split(".")[0]==r["asset"] and active["triangles"]==r["triangles"]
                    assert abs(gaps[0]-gaps[1])<.01
                    info["doorGapCmBeforeAfter"]=gaps
                measurements.append(info)
    game.write(review/"verification.json",dict(nativeAssets=len(expected),frames=measurements))
    old=ev/"K01Rail973/shipping"/base.name/"1080"/"prime.png"
    new=out/"shipping"/sel.name/"belly/1080/prime.png"
    crop=(637,86,1370,410)
    sheet("belly-comparison.png",[[(old,crop,"改前 · MAIN973　船腹原机位"),(new,crop,"A · MAIN974　同机位")]],650)
    old=out/"shipping"/base.name/"entry/1080"
    new=out/"shipping"/sel.name/"entry/1080"
    sheet("door-comparison.jpg",[
        [(old/file,None,"改前 · "+name),(new/file,None,"A · "+name)]
        for file,name in (("leaf-closed.png","关门"),("leaf-opening.png","初开 9.0 cm"))],640)
    old=out/"shipping"/base.name/"overview/720"
    new=out/"shipping"/sel.name/"overview/720"
    sheet("entry-comparison.png",[
        [(old/file,(355,36,922,676),"MAIN973 · "+name),(new/file,(355,36,922,676),"A · "+name)]
        for file,name in (("leaf-closed.png","关门"),("leaf-opening.png","初开 9.0 cm"))],448)
    sheet("clay.jpg",[[(review/(file+".png"),None,label) for file,label in
                       (("clay-closed","闭合 · 正面"),("clay-opening","初开 · 斜侧"),("clay-return","门心底端 · 仰视"))]],399)

if __name__=="__main__":
    if sys.argv[-1]=="playable":
        from K01Rail970.review import playable
        playable(out=out,sel=sel,previous_out=ev/"K01Rail973",prefix="K01-DoorLeaf974-")
    elif sys.argv[-1]=="record":
        from Workflow.shared_markdown import insert_before
        result=game.read(review/"verification.json")
        assert game.read(out/"playable.json")["installedOnDesktop"] is False
        insert_before(movie.art.LAB.parent/"Starship-Interior/docs/并行开发.md","## MAIN973 ·",
          """## MAIN974 · 红隼登船压力门 A 对称折板（隔离）

- 在 MAIN973 挂载上替换两扇活动门的六件外蒙皮、底缘与密封件。原门体、识别条、接触体和开门控制沿用。
- 船腹原机位复用 MAIN973 改前；登梯侧同曝光对照关门和初开，两档 Shipping 核对两扇门本体之间实际净距 0 / 9.025 cm，同姿态核对基线。原帧、对照、灰模与验证数值见 Automation/Evidence/K01DoorLeaf974/review 和 shipping。""",
          identity="## MAIN974 ·")
    else:
        verify()
