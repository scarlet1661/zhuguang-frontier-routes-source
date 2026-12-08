"""Make original-scale comparisons and a neutral multi-angle sheet from the captured images."""
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

out = Path(__file__).resolve().parents[2]/"Automation/Evidence/K01BeddingStudy/shelf-and-ceiling-a"


def rows(group, name, height):
    sources = json.loads((out/"projection-focus/final"/f"photos-{group}-{height}.json").read_bytes())
    return [Image.open(Path(sources[key]["dir"])/name).convert("RGB") for key in ("before","after")]


def font(size):
    return ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", size)


def plate(name, shots, labels, crop=None, width=None):
    samples = [im.crop(crop) if crop else im for im in shots]
    if width:
        samples = [im.resize((width, round(width*im.height/im.width)), Image.Resampling.LANCZOS) for im in samples]
    gutter, strip = 10, 38
    canvas = Image.new("RGB", (sum(im.width for im in samples)+gutter*(len(samples)-1), strip+max(im.height for im in samples)), "#172027")
    ink, x = ImageDraw.Draw(canvas), 0
    for im, label in zip(samples, labels, strict=True):
        ink.text((x+12, 6), label, fill="#efeeea", font=font(19))
        canvas.paste(im, (x,strip))
        x += im.width+gutter
    canvas.save(out/(name+".png"),optimize=True)


if __name__ == "__main__":
    eye = rows("ceiling","pillow-up.png",720)
    shelf = rows("ceiling","upper-from-aisle.png",720)
    aisle = rows("aisle","aisle.png",720)
    labels = ["改前 · 同机位","改后 · 同机位"]
    plate("pillow-ceiling-pair",eye,labels,crop=(360,45,865,398))
    plate("shelf-terminal-pair",shelf,labels,crop=(385,297,862,545))
    plate("aisle-context-pair",aisle,labels,width=750)
    clay = out/"clay"
    if all((clay/(k+".png")).exists() for k in ("manuals-front","manuals-fore-edge","log-rear-and-optic","shelf-assembly")):
        clay_images = [Image.open(clay/(k+".png")).convert("RGB") for k in ("manuals-front","manuals-fore-edge","log-rear-and-optic")]
        plate("clay-angles",clay_images,["书脊与装订","翻口与页束","日志屏背面与投影镜头"],width=440)
    plate_data = json.loads((out/"projection-focus/plate.json").read_bytes())
    report = {}
    for h in (720,1080):
        before,after = [np.asarray(im,dtype=np.int16) for im in rows("ceiling","pillow-up.png",h)]
        d = np.abs(before-after).max(axis=2)
        s = h/720
        region = d[round(58*s):round(369*s), round(440*s):round(851*s)]
        points = []
        for x,y,_ in plate_data["stars"]:
            cx,cy,r = round(x*s),round(y*s),round(5*s)
            patch = d[cy-r:cy+r+1, cx-r:cx+r+1]
            points.append(int(patch.max()))
        report[str(h)] = dict(regionPixels=region.size,visibleStarsOver8=sum(v>8 for v in points),
                              stars=points,over8=int((region>8).sum()),over24=int((region>24).sum()),
                              sameTo2=round(float((region<=2).mean()),5))
    (out/"visual-review.json").write_text(json.dumps(report,indent=2),encoding="utf8")
    print(report)
