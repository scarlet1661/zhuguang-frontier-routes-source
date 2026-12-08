"""Compare signed original screenshots. All crops come directly from the Shipping frames."""
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from trial import BASE, OUT, game

REV=OUT/"review"
ANGLES={
    "front":dict(title="船首斜看", face=[(738,344),(788,328),(790,392),(740,411)],
                 control=[(808,321),(851,307),(853,368),(811,385)], crop=(713,302,869,430)),
    "rear":dict(title="船尾回看", face=[(512,333),(556,348),(554,409),(511,392)],
                control=[(575,355),(628,372),(624,437),(572,414)], crop=(491,312,645,451))}


def scaled(coords,f):
    return tuple(round(t*f) for t in coords)


def font(size):
    return ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",size)


def path_for(base,angle,height):
    p=base/str(height)/"door"
    fname=angle+"-after.png"
    receipt=game.read(p/"captures.json")
    assert receipt["images"][fname]==game.digest(p/fname)
    return p/fname,receipt


def read_image(p):
    with Image.open(p) as src:return src.convert("RGB")


def polygon_delta(a,b,points,scale):
    mask=Image.new("1",a.size)
    ImageDraw.Draw(mask).polygon([scaled(pt,scale) for pt in points],fill=1)
    select=np.asarray(mask,dtype=bool)
    u=np.asarray(a,dtype=np.int16)[select]
    v=np.asarray(b,dtype=np.int16)[select]
    d=np.abs(u-v)
    return dict(pixels=len(d),meanAbsRGB=round(float(d.mean()),3),
                above5=int(np.count_nonzero(d.max(1)>5)),
                meanColour=([round(float(k),2) for k in u.mean(0)],[round(float(k),2) for k in v.mean(0)]))


def write_board(angle,spec):
    img=Image.new("RGB",(1432,816),"#171c22")
    draw=ImageDraw.Draw(img)
    draw.text((23,12),"雪鸮前货门  /  "+spec["title"],font=font(28),fill="#f2f3f4")
    draw.text((23,58),"现装 · MAIN748",font=font(20),fill="#cdd4dc")
    draw.text((729,58),"图像生成漆面 · 隔离实拍",font=font(20),fill="#e6c195")
    stats={}
    for height in (720,1080):
        a,r=path_for(BASE/"shipping/final",angle,height)
        b,s=path_for(OUT/"shipping/after",angle,height)
        assert all(r[k]==s[k] for k in ("clientSHA256","seedSHA256","cameras"))
        assert r["ordinaryClient"] and s["ordinaryClient"] and s["testOnlyContent"]
        assert s["loadedContentFiles"]==game.read(OUT/"bundle/files.json")
        old,new=read_image(a),read_image(b)
        assert old.size==new.size==(height*16//9,height)
        stats[str(height)]=dict(before=str(a),after=str(b),beforeSHA256=game.digest(a),afterSHA256=game.digest(b),
               face=polygon_delta(old,new,spec["face"],height/720),
               aftControl=polygon_delta(old,new,spec["control"],height/720))
        for side,pic in enumerate([old,new]):
            x=23+706*side
            if height==720:
                img.paste(pic.resize((680,383),Image.Resampling.LANCZOS),(x,92))
            else:
                box=scaled(spec["crop"],1.5)
                roi=pic.crop(box)
                factor=min(665/roi.width,268/roi.height)
                fit=(round(roi.width*factor),round(roi.height*factor))
                img.paste(roi.resize(fit,Image.Resampling.NEAREST),(x+(680-fit[0])//2,530+(268-fit[1])//2))
    draw.text((23,486),"1080p 原帧局部  ·  左边是前门，右边是原漆后门",font=font(19),fill="#d3dbe2")
    img.save(REV/(angle+"-shipping.png"))
    return stats


def write_edge_detail():
    # MAIN748 front observer, horizontal FOV 64. Project the two lower seats and
    # the folded lip from the door's outward triangles into the recorded 1080p frame.
    seats=[(1129.7,609.9),(1173.2,592.9)]
    lip=(1168.4,584.2)
    box=(1094,482,1203,625)
    mag=3
    board=Image.new("RGB",(1000,595),"#171c22")
    pen=ImageDraw.Draw(board)
    pen.text((23,12),"前货门下沿  /  1080p 实拍原帧局部",font=font(27),fill="#f2f3f4")
    for x,label,folder in ((62,"MAIN748 原漆","before"),(548,"前货门试漆","after")):
        filename,_=path_for(OUT/("shipping/"+folder),"front",1080)
        crop=read_image(filename).crop(box)
        board.paste(crop.resize((crop.width*mag,crop.height*mag),Image.Resampling.NEAREST),(x,90))
        pen.text((x,54),label,font=font(21),fill="#d9dfe4")
    def display(p):return (round(548+(p[0]-box[0])*mag),round(90+(p[1]-box[1])*mag))
    amber="#ffce80"
    for seat in seats:
        sx,sy=display(seat)
        pen.line([(sx,sy+8),(sx,532)],fill=amber,width=2)
    a,_=display(seats[0])
    b,_=display(seats[1])
    pen.line([(a,532),(b,532)],fill=amber,width=2)
    pen.text(((a+b)//2,539),"两处推定的闭合接触区",font=font(17),anchor="mt",fill=amber)
    sx,sy=display(lip)
    pen.line([(sx+8,sy-3),(858,sy-32),(881,sy-32)],fill=amber,width=2)
    pen.text((887,sy-44),"下折边",font=font(17),fill=amber)
    board.save(REV/"lower-edge-shipping.png")


def main():
    REV.mkdir(parents=True,exist_ok=True)
    values={a:write_board(a,s) for a,s in ANGLES.items()}
    assert all(d["face"]["meanAbsRGB"]>d["aftControl"]["meanAbsRGB"]+.35 for v in values.values() for d in v.values()),values
    write_edge_detail()
    game.write(REV/"comparison.json",values)
    print(json.dumps({v:{h:[r["face"]["meanAbsRGB"],r["aftControl"]["meanAbsRGB"]] for h,r in rows.items()} for v,rows in values.items()}))


if __name__=="__main__":main()
