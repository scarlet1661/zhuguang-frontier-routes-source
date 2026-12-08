"""Photograph only the corrected head-end deck over the existing R1 bedding overlay."""
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFont

LAB = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(LAB/"Tools"))
from GalleySinkA.client import combined_bundle, game, stage_meshes
from K01Bedding.client import photograph

BASE = LAB/"Automation/Evidence/K01BeddingStudy/turned-back-b"
R1 = BASE/"mattress-and-deck-r1"
OUT = BASE/"level-head-r2"


def photograph_head():
    geo = game.read(OUT/"geometry.json")
    assert game.digest(OUT/"K01-Bunk-Level-Head-R2.blend") == geo["blendSha256"]
    stage_meshes(OUT, "K01BunkLevelHeadR2Cook", "zzzzzzzzzzzzzzzK01BunkLevelHeadR2_775_P")
    assert game.read(OUT/"native-reopen.json") == game.read(OUT/"native-import.json")
    packet = combined_bundle(OUT, R1)
    original = R1/"shipping/1080"
    after = OUT/"shipping/1080"
    before = game.read(original/"captures.json")
    observer = BASE/"player-views/observer"
    binary = observer/game.read(observer/"build.json")["binary"]
    result = photograph(binary, after, packet, 1080, before)
    photos = {}
    crops = {"aisle-toward-bunk.png":(408,655,773,915),
             "blanket-fold.png":(140,645,605,950)}
    for old, new in zip(before["samples"], result["samples"]):
        assert old == new, new["file"]
        name = new["file"]
        assert before["images"][name] == game.digest(original/name)
        with Image.open(original/name) as a, Image.open(after/name) as b:
            delta = ImageChops.difference(a.convert("RGB").crop(crops[name]),
                                          b.convert("RGB").crop(crops[name])).convert("L")
            changed = sum(delta.histogram()[7:])
            assert changed>0, ("deck change missing in photo", name)
        photos[name] = dict(before=str((original/name).relative_to(LAB)),beforeSha256=before["images"][name],
                            after=str((after/name).relative_to(LAB)),afterSha256=result["images"][name],
                            roi=crops[name],roiChangedOver6=changed,camera=new["cameraLocal"],rotation=new["rotation"],fov=new["fov"])
    smaller = OUT/"shipping/720"
    review720 = photograph(binary, smaller, packet, 720, result)
    assert review720["samples"] == result["samples"]
    for name in review720["images"]:
        with Image.open(smaller/name) as frame:
            assert frame.size == (1280,720)
    game.write(OUT/"photo-review.json",dict(testOnly=True,desktopInstalled=False,clientSha256=result["clientSha256"],
               assets=list(geo["assets"]),photos=photos,images720=review720["images"]))
    print("Head rim Shipping", {k:v["roiChangedOver6"] for k,v in photos.items()},flush=True)


def plate(name, rows, size):
    font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 21)
    w,h = size
    sheet = Image.new("RGB",(w*len(rows),h+40),(26,31,33))
    draw = ImageDraw.Draw(sheet)
    for col,(path,title,box) in enumerate(rows):
        with Image.open(path) as im:
            pic=im.convert("RGB")
            if box is not None:
                pic=pic.crop(box)
            sheet.paste(pic.resize((w,h),Image.Resampling.LANCZOS),(col*w,0))
        draw.text((col*w+12,h+5),title,font=font,fill="white")
    sheet.save(OUT/name,optimize=True)


def plates():
    game.read(OUT/"photo-review.json")
    pairs=[(R1/"shipping/1080","修正前"),(OUT/"shipping/1080","修正后")]
    for target,frame,box,size in (
            ("aisle-pair.png","aisle-toward-bunk.png",None,(864,486)),
            ("pillow-end-pair.png","aisle-toward-bunk.png",(406,635,812,917),(609,423)),
            ("bedside-pair.png","blanket-fold.png",(134,595,704,960),(570,365))):
        plate(target,[(p/frame,s,box) for p,s in pairs],size)
    clay=OUT/"clay"
    plate("deck-clay.png",[(clay/"assembled.png","灰模 · 整铺",None),
                          (clay/"under-mattress.png","灰模 · 移开床垫",None),
                          (clay/"tray-head-oblique.png","灰模 · 床头折边",None)],(600,347))


if __name__=="__main__":
    if sys.argv[1:]==["plates"]:
        plates()
    else:
        photograph_head()
