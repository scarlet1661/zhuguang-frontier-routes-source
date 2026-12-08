"""Assemble the grey turntable and optional registered B hatch design previews."""
from pathlib import Path
import json
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

LAB=Path(__file__).resolve().parents[2]
EVIDENCE=LAB/"Automation/Evidence"
OUT=EVIDENCE/"K01ShoulderD2"
font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",22)


def board(name,pictures,labels,max_width=940):
    first=pictures[0]
    w=min(first.width,max_width)
    h=round(w/first.width*first.height)
    image=Image.new("RGB",((w+4)*len(labels)-4,h+42),(32,38,40))
    draw=ImageDraw.Draw(image)
    for k,(label,tile) in enumerate(zip(labels,pictures,strict=True)):
        image.paste(tile.resize((w,h),Image.Resampling.LANCZOS),(k*(w+4),42))
        draw.text((k*(w+4)+10,5),label,font=font,fill=(238,237,228))
    image.save(OUT/name,quality=96,subsampling=0)


if __name__=="__main__":
    if sys.argv[1:2] == ["--clay-dir"]:
        OUT = Path(sys.argv[2]).resolve()
    elif len(sys.argv)>1:
        after=Path(sys.argv[1]).resolve()
        for camera,info in json.loads((EVIDENCE/"K01ShoulderTailOptions/camera/camera-info.json").read_bytes()).items():
            before=Path(info["file"])
            pictures=[Image.open(p).convert("RGB").crop(info["crop"]) for p in [before,after/before.name]]
            approved=Image.open(EVIDENCE/f"K01ShoulderTailOptions/camera/{camera}.png").convert("RGB")
            src,candidate,hatch=(np.asarray(im,dtype=np.int16) for im in [*pictures,approved])
            with np.load(EVIDENCE/f"K01ShoulderTailOptions/camera/{camera}-fields.npz") as f:
                mask=np.isin(f["owner"],[2487,2488]) & np.any(hatch!=src,axis=-1)
            merged=candidate.copy()
            merged[mask]=np.clip(candidate[mask]+hatch[mask]-src[mask],0,255)
            Image.fromarray(merged.astype("uint8")).save(OUT/(camera+"-with-B-design.png"))
        run=after.parents[1]
        selection={"candidate":"D2","geometry":"Tools/K01ShoulderD2/geometry/r2",
                   "textures":"Tools/K01ShoulderD2/textures","shipping":str(run.relative_to(EVIDENCE))+"/review.json",
                   "shownInShipping":["part_02478","part_02479"],
                   "B_hatch":"Prior fitted B geometry shown only in *-with-B-design.png composites.",
                   "desktopInstalled":False}
        (OUT/"selection.json").write_text(json.dumps(selection,indent=2),encoding="utf-8")
    board("grey-multiview.jpg",[Image.open(OUT/(name+".png")) for name in ["clay-together","clay-alone","clay-face"]],
          ["装配 · 肩尾斜视","同机位 · 单独护角和衬圈","单独护角 · 尾面"],620)
