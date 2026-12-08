"""Compose two boards from the same pixels in the MAIN943/944 boarding captures."""
from pathlib import Path
import json
import numpy as np
from PIL import Image, ImageDraw, ImageFont

lab = Path(__file__).resolve().parents[2]
evidence = lab/"Automation/Evidence"
out = evidence/"K01HullSkin944"
review = out/"review"
review.mkdir(exist_ok=True,parents=True)
photos = []
samples = []
for directory in (evidence/"K01HullSkin943",out):
    selection = json.loads((directory/"selected-assets.json").read_bytes())
    folder = directory/"shipping"/Path(selection["directory"]).name/"1080"
    record = json.loads((folder/"captures.json").read_bytes())
    samples.append(next(s for s in record["samples"] if s["file"]=="haven-glass.png"))
    photos.append(Image.open(folder/"haven-glass.png").convert("RGB"))
assert all(s["vpWidth"]==1920 and s["vpHeight"]==1080 for s in samples)
for k in ("camera","rotation","fov","exposure"):
    assert samples[0][k]==samples[1][k],k
for part,old in samples[0]["meshParts"].items():
    current = samples[1]["meshParts"][part]
    mats = old["materials"].copy()
    if part in {"part_02478","part_02479"}:
        mi = "MI_"+part+"_Seam"
        mats["K01_SageFrame"] = "/Game/K01HullSkin941/"+mi+"."+mi
    assert current==dict(old,materials=mats),part
font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",20)
for name,region,scale in (("boarding-whole",(347,347,1603,792),1),
                          ("boarding-seam",(435,478,834,624),2)):
    width = (region[2]-region[0])*scale
    height = (region[3]-region[1])*scale
    board = Image.new("RGB",(width,(height+36)*2),(24,30,31))
    draw = ImageDraw.Draw(board)
    for i,(photo,version) in enumerate(zip(photos,("改前 · MAIN943","改后 · MAIN944"))):
        y = i*(height+36)
        draw.text((10,y+4),version,font=font,fill="white")
        crop = photo.crop(region)
        if scale!=1:
            crop = crop.resize((width,height),Image.Resampling.NEAREST)
        board.paste(crop,(0,y+36))
    board.save(review/(name+".png"))

# Check the painted stroke across the physically separate cowl and shoulder in
# the unscaled 1080p image. The stock photo has the same camera and no stamp.
stock_folder = evidence/"K01HullSkin941/shipping-current/before/1080"
stock_shot = next(s for s in json.loads((stock_folder/"captures.json").read_bytes())["samples"]
                  if s["file"]=="haven-glass.png")
assert all(stock_shot[k]==samples[1][k] for k in ("camera","rotation","exposure","fov"))
stock = np.asarray(Image.open(stock_folder/"haven-glass.png").convert("L"),int)
after = np.asarray(photos[1].convert("L"),int)
xs = np.arange(506,680)
ys = np.rint(504.5 + (xs-505)*.045).astype(int)
darkening = np.stack([(stock-after)[ys+dy,xs] for dy in range(-2,3)]).max(axis=0)
gap = np.abs(stock[502:515,696:721]-after[502:515,696:721])
metrics = dict(columns=len(xs),columnsWithStroke=int((darkening>=8).sum()),
               weakestColumn=int(darkening.min()),betweenPanelsMedian=float(np.median(gap)))
(review/"continuity.json").write_text(json.dumps(metrics,indent=2))
print(metrics)
