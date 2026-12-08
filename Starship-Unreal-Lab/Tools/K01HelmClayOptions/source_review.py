"""Build the image comparisons and the frame-by-frame record for the reference study."""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

root=Path(__file__).resolve().parents[2]/"Automation/Evidence/K01HelmClayOptions"
src=root/"halcyon-source"
out=root/(("capture-deck-e2" if "--capture" in sys.argv else "source-deck-e2")+("-r2" if "--round-controls" in sys.argv else ""))
font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",25)
bg=(25,30,32)
def board(rows, path):
    width=max(im.width for _,im in rows)
    result=Image.new("RGB",(width,sum(im.height+45 for _,im in rows)),bg)
    draw=ImageDraw.Draw(result)
    y=0
    for title,im in rows:
        draw.text((13,y+5),title,font=font,fill=(236,238,235))
        result.paste(im,(0,y+45))
        y+=45+im.height
    result.save(out/path,quality=94,subsampling=0)

original=Image.open(root/"imagegen/HALCYON-VII-cockpit-reference-crop.png").convert("RGB")
render=Image.open(out/"reference-lens.png").convert("RGB")
xy=np.array(json.loads((out/"reference-framing.json").read_bytes()))
cx,cy=xy.mean(0)
factor=272/(np.ptp(xy[:,0]))
crop=(cx-600/factor,cy-151/factor,cx+600/factor,cy+(272-151)/factor)
assert 0<=crop[0]<crop[2]<=render.width and 0<=crop[1]<crop[3]<=render.height
new=render.resize(original.size,Image.Resampling.LANCZOS,box=crop)
board([("HALCYON VII　作者仓库游戏截图",original),
       ("红隼　E2 熄屏模型 / 按主屏宽度对齐",new)],"reference-and-fit.jpg")
if "--capture" in sys.argv:
    frozen=Image.open(src/"original-from-published-eye.png").convert("RGB")
    points=np.array(json.loads((src/"original-camera.json").read_bytes())["xy"])
    ox,oy=points.mean(0)
    sc=272/np.ptp(points[:,0])
    bounds=(ox-600/sc,oy-151/sc,ox+600/sc,oy+121/sc)
    assert 0<=bounds[0]<bounds[2]<=frozen.width and 0<=bounds[1]<bounds[3]<=frozen.height
    frozen=frozen.resize(original.size,Image.Resampling.LANCZOS,box=bounds)
    board([("HALCYON VII　作者游戏截图",original),
           ("同次提交的原模型　作者眼点 / 熄屏",frozen),
           ("红隼　驾驶台适配 / E2 大屏",new)],"archive-and-k01.jpg")

def compact(path):
    return Image.open(path).convert("RGB").resize((880,495),Image.Resampling.LANCZOS)
pan=Image.new("RGB",(1772,540),bg)
draw=ImageDraw.Draw(pan)
for x,title,path in [(0,"上一版 E2 代码模型",root/"e2-code/rear.png"),
                      (892,"本版 E2 / 原椅后机位",out/"rear.png")]:
    draw.text((x+12,6),title,font=font,fill=(239,239,235))
    pan.paste(compact(path),(x,45))
pan.save(out/"rear-before-after.jpg",quality=95,subsampling=0)
if "--capture" in sys.argv:
    standard=root.parent/"K01PilotSeatStudy/open-frame-b2/shipping/after/1080/pilot-eye.png"
    for x,title,path in [(0,"红隼现状　原驾驶座实拍",standard),
                         (892,"同一眼点与视角　E2 熄屏模型",out/"pilot.png")]:
        draw.rectangle((x,0,x+880,44),fill=bg)
        draw.text((x+12,6),title,font=font,fill=(239,239,235))
        pan.paste(compact(path),(x,45))
    pan.save(out/"pilot-before-after.jpg",quality=95,subsampling=0)

framefile=src/"repo-cockpit-clip.mp4"
timestamps=json.loads(subprocess.check_output([
    "ffprobe","-v","error","-select_streams","v:0","-show_frames","-show_entries",
    "frame=best_effort_timestamp_time,width,height","-of","json",str(framefile)]))["frames"]
raw=subprocess.check_output(["ffmpeg","-v","error","-i",str(framefile),"-map","0:v:0",
                             "-fps_mode","passthrough","-pix_fmt","rgb24","-f","rawvideo","pipe:1"])
w,h=timestamps[0]["width"],timestamps[0]["height"]
frames=np.frombuffer(raw,np.uint8).reshape((-1,h,w,3))
assert len(frames)==len(timestamps)
descriptions=[]
for idx,(im,ts) in enumerate(zip(frames,timestamps)):
    previous=frames[max(idx-1,0)]
    delta=np.abs(im.astype(np.int16)-previous)
    descriptions.append({"frame":idx+1,"ptsSeconds":float(ts["best_effort_timestamp_time"]),
                         "meanCodeChange":round(float(delta.mean()),3),
                         "lowerHalfMeanCodeChange":round(float(delta[h//2:].mean()),3)})
stock=np.asarray(Image.open(root/"stock-foreground.png").getchannel("A"))>127
candidate=np.asarray(Image.open(out/"native-mask.png").getchannel("A"))>127
limit=np.minimum(np.where(stock.any(0),stock.argmax(0),stock.shape[0]),574)
lost=candidate & (np.arange(stock.shape[0])[:,None]<limit)
audit={"sourceMovie":"test-results/ssr-gi/after/cockpit/clip.mp4","size":[w,h],
       "decodedFrames":len(descriptions),"frames":descriptions,
       "observed":"All 24 show a forward seated view. No cut to the backs or sides of the panels.",
       "pilotApertureExtraPixels":int(lost.sum()),"imageSize":[1440,810],
       "registration":{"widthPx":272,"targetCrop":list(crop)}}
if "--capture" in sys.argv:
    audit.update(referenceImage="test-results/ship-exterior-facets/raw/08-cockpit-fpv.png",
                 referenceCommit="fc049633b00e5e95c8bdb8e6646a80817f08a23b",
                 referenceGlassCm=[78,32],candidateGlassCm=[118,53.6],
                 originalVideo={"id":"BV1i5CPzhEet","fullVideoFramesDecoded":0,
                                "reason":"The public Bilibili request returned HTTP 412."},
                 reviewType="Offline Blender geometry; stock pilot screenshot is from Shipping.",
                 originalEyeGameM=[0,2.54,-7.42],
                 kestrelEyeCm=[725,0,187],kestrelHorizontalFov=76)
(out/"frame-and-aperture-review.json").write_text(json.dumps(audit,indent=2))
print(len(descriptions),"frames;",audit["pilotApertureExtraPixels"],"aperture pixels")
