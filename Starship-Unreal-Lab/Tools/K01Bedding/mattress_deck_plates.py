"""Lay out photograph pairs and neutral model views; individual source frames stay available."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont

LAB=Path(__file__).resolve().parents[2]
BASE=LAB/"Automation/Evidence/K01BeddingStudy/turned-back-b"
OUT=BASE/"mattress-and-deck-r1"
font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",23)


def plate(name, pictures, size):
    w,h=size
    sheet=Image.new("RGB",(w*len(pictures),h+42),(29,33,34))
    pen=ImageDraw.Draw(sheet)
    for i,(path,label,crop) in enumerate(pictures):
        with Image.open(path) as im:
            frame=im.convert("RGB")
            if crop:
                frame=frame.crop(crop)
            sheet.paste(frame.resize((w,h),Image.Resampling.LANCZOS),(i*w,0))
        pen.text((i*w+14,h+6),label,font=font,fill="white")
    sheet.save(OUT/name,optimize=True)


def main():
    old=BASE/"player-views/shipping/1080"
    new=OUT/"shipping/1080"
    crop=(137,550,727,950)
    for name,src,rect,size in (("review-aisle.png","aisle-toward-bunk.png",None,(960,540)),
                               ("review-pillow.png","blanket-fold.png",None,(960,540)),
                               ("review-head-corner.png","blanket-fold.png",crop,(590,400))):
        plate(name,[(old/src,"之前 · B 版翻角铺",rect),(new/src,"本版 · 床垫和床板",rect)],size)
    plate("review-clay.png",[(OUT/"clay"/f,"灰模 · "+label,None) for f,label in
          (("assembled.png","卧铺装配"),("upholstered-corner.png","移开床品看床垫转角"),
           ("under-mattress.png","移开床垫看托槽"))],(600,347))


if __name__=="__main__":
    main()
