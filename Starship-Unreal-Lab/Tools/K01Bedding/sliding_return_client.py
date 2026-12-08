"""Mount the two revised meshes over E and reuse its Shipping observer and original cameras."""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from sliding_observe import NAMES, OUT as BASE, SEED, exterior, game
from sliding_stage import stage_meshes, combined_bundle
from sliding_plates import plate

OUT=BASE.with_name("sliding-e-return")


def photograph(height):
    before=game.read(BASE/"shipping"/str(height)/"captures.json")
    binary_info=game.read(BASE/"observer/build.json")
    binary=BASE/"observer"/binary_info["binary"]
    assert game.digest(binary)==before["clientSha256"]==binary_info["sha256"]
    sections={p:a["triangles"] for p,a in game.read(OUT/"geometry.json")["assets"].items()}
    assert set(sections)=={"part_00149","part_01299"}
    def verify(metrics):
        assert metrics["normalEntry"] and metrics["normalSessionUnchanged"]
        assert [r["file"] for r in metrics["samples"]]==NAMES
        for ref,row in zip(before["samples"],metrics["samples"],strict=True):
            assert row["parts"]=={**ref["parts"],**sections}
            assert all(row[k]==ref[k] for k in ("file","cameraLocal","rotation","fov","leftCm","rightCm"))
    folder=OUT/"shipping"/str(height)
    if not (folder/"captures.json").is_file():
        exterior.observe_stop_request()
        game.guard.idle(game.host)
        game.capture("Distribution725",binary=binary,folder=folder,bundle_dir=OUT/"review-bundle",height=height,
                     seed=SEED,base_version=755,fixed_step=True,expected_images=NAMES,distribution_check=verify)
    receipt=game.read(folder/"captures.json")
    verify(game.read(folder/"phase-110.json")["presentationMetrics"])
    guard=game.read(folder/"client-safety.json")
    assert guard["exitCode"]==guard["windows"]==guard["endpoints"]==0
    assert receipt["clientSha256"]==before["clientSha256"] and all(game.digest(folder/n)==receipt["images"][n] for n in NAMES)
    return receipt


def handle_crop(shot,slide,radius):
    eye=np.array([249.,-16.,119.])
    look=np.array([228.,-178.,38.])-eye
    look/=np.linalg.norm(look)
    right=np.cross([0.,0.,1.],look)
    right/=np.linalg.norm(right)
    up=np.cross(look,right)
    rel=np.array([323.63+slide,-186.45,34.75])-eye
    w,h=shot.size
    f=w/(2*np.tan(np.deg2rad(76)/2))
    x=round(w/2+f*np.dot(rel,right)/np.dot(rel,look))
    y=round(h/2-f*np.dot(rel,up)/np.dot(rel,look))
    box=(x-radius[0],y-radius[1],x+radius[0],y+radius[1])
    assert box[0]>=0 and box[1]>=0 and box[2]<=w and box[3]<=h
    return shot.crop(box),box


def review():
    dest=OUT/"review";dest.mkdir(exist_ok=True)
    frames=OUT/"shipping/1080"
    plate([(BASE/"shipping/1080/right-open.png","E 版 · 右门全开"),(frames/"right-open.png","加回拉扣手 · 右门全开")],
          dest/"right-open.jpg",800,450)
    plate([(frames/"closed.png","关门 · 指扣在右门外沿"),(frames/"right-open.png","打开 · 回拉指扣仍露在开口边")],
          dest/"closed-open.jpg",800,450)
    font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",19)
    crops=Image.new("RGB",(3*316,212+43),(26,31,34))
    draw=ImageDraw.Draw(crops)
    crop_boxes=[]
    for i,(folder,n,dx,title) in enumerate(((BASE/"shipping/1080","right-open.png",-98,"改前 · 右门全开"),
                                              (frames,"right-open.png",-98,"改后 · 右门全开"),
                                              (frames,"closed.png",0,"改后 · 关门"))):
        with Image.open(folder/n) as im:
            im,box=handle_crop(im.convert("RGB"),dx,(158,106))
            crops.paste(im,(i*316,0))
        draw.text((i*316+10,221),title,font=font,fill="#f2f3ee")
        crop_boxes.append(dict(file=str(folder/n),sourceBox=box))
    crops.save(dest/"return-detail.png")
    plate([(OUT/"clay"/(n+".png"),lab) for n,lab in (("closed-edge","关闭 · 右外沿"),
                ("overlap","全开 · 与前扇错层"),("isolated-cup","单看右扇 · 指扣内壁"))],dest/"clay.jpg",500,265)
    data=game.read(OUT/"geometry.json")
    game.write(OUT/"sample-receipt.json",dict(isolated=True,desktopInstalled=False,returnPull=data["returnPull"],
               sweep=data["sweep"],actuals={str(h):game.digest(OUT/"shipping"/str(h)/"captures.json") for h in (720,1080)},
               originalDetailCrops=crop_boxes,drive="E observer animates both leaves and their hardware; no inventory binding"))


if __name__=="__main__":
    if sys.argv[1]=="stage":
        stage_meshes(OUT,"K01BunkEReturnCook","zzzzzzzzzzzzzzzzzzzzK01BunkReturn_781_P")
        combined_bundle(OUT,BASE)
    elif sys.argv[1]=="review":
        review()
    else:
        photograph(int(sys.argv[1]))
