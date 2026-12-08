"""Build the player's photographic comparisons from the same ordinary-client cameras."""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from review import CAMERAS, OUT, game

PARTS = {
    "radiator": ("A  红隼 · 舰尾散热器", "五片散热鳍与底槽", (385, 298, 530, 363)),
    "shoulder": ("B  红隼 · 右舷检修盖", "黑色检修盖、黄色收边与肩壳", (321, 331, 510, 421)),
    "door": ("C  雪鸮 · 左舷前货门", "前货门冲压面与下沿折边", (706, 293, 814, 442)),
}


def scaled(box, scale):
    return tuple(round(n * scale) for n in box)


def photo(group, height, part, name):
    folder = OUT / "shipping" / group / str(height) / part
    path = folder / name
    capture = game.read(folder / "captures.json")
    assert capture["images"][name] == game.digest(path)
    with Image.open(path) as src:
        frame = src.convert("RGB")
    assert frame.size == (height * 16 // 9, height)
    return frame, path, capture


def font(size):
    return ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", size)


def make_board(part, title, label, box):
    canvas = Image.new("RGB", (1192, 682), "#161b21")
    pen = ImageDraw.Draw(canvas)
    pen.text((20, 9), title, font=font(29), fill="#f2f3f3")
    pen.text((20, 56), "改前   MAIN747", font=font(18), fill="#c9d0d7")
    pen.text((608, 56), "改后   MAIN748", font=font(18), fill="#e4be7a")
    name = CAMERAS[part][2][0] + ".png"
    stats = {}
    for h in (720, 1080):
        old, oldpath, a = photo("before", h, part, name)
        new, newpath, b = photo("final", h, part, name)
        for k in ("seedSHA256", "clientSHA256", "cameras"):
            assert a[k] == b[k]
        assert b["loadedContentFiles"] == game.read(OUT/"face-fit/bundle/files.json")
        diff = np.abs(np.asarray(old, dtype=np.int16) - np.asarray(new, dtype=np.int16)).max(axis=2)
        roi = scaled(box, h/720)
        x0, y0, x1, y1 = roi
        stats[str(h)] = {"before":str(oldpath), "after":str(newpath),
                         "beforeSHA256":game.digest(oldpath), "afterSHA256":game.digest(newpath),
                         "roi":roi, "changedOver8":int((diff[y0:y1,x0:x1] > 8).sum())}
        assert stats[str(h)]["changedOver8"] > 0, (part, h)
        for x, frame in [(20,old),(608,new)]:
            if h == 720:
                canvas.paste(frame.resize((564,317), Image.Resampling.LANCZOS), (x,86))
                rx,ry,sx,sy = scaled(box,564/1280)
                pen.rectangle((x+rx-2,86+ry-2,x+sx+2,86+sy+2),outline="#e4be7a",width=1)
            else:
                # Use identical, uniform magnification within each pair.
                crop = frame.crop(roi)
                factor = min(564/crop.width,219/crop.height)
                size = (round(crop.width*factor),round(crop.height*factor))
                canvas.paste(crop.resize(size, Image.Resampling.NEAREST),
                             (x+(564-size[0])//2,447+(219-size[1])//2))
    pen.text((20, 411), "1080p 同一区域  /  " + label, font=font(18), fill="#d7dde2")
    path = OUT/"review"/(part+"-shipping.png")
    canvas.save(path)
    return stats


if __name__ == "__main__":
    (OUT/"review").mkdir(exist_ok=True)
    results = {part:make_board(part,*data) for part,data in PARTS.items()}
    for h in (720, 1080):
        stimulus = "rear-after.png"
        before, _, a = photo("before",h,"door",stimulus)
        after, _, b = photo("final",h,"door",stimulus)
        assert a["cameras"] == b["cameras"] and a["seedSHA256"] == b["seedSHA256"]
    game.write(OUT/"review"/"shipping-comparison.json",results)
