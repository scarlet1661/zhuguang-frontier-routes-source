"""Assemble the unchanged-camera renders and measure the original windshield opening."""
from pathlib import Path
import json
import numpy as np
from PIL import Image, ImageDraw, ImageFont

base=Path(__file__).resolve().parents[2]/"Automation/Evidence/K01HelmClayOptions"
old=base/"detail-machined"
new=base/"detail-wing-stations"
font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",26)


def pair(filename, first, second):
    width,height=1104,621
    image=Image.new("RGB",(width*2,height+50),(24,29,31))
    labels=ImageDraw.Draw(image)
    for i,(file,heading) in enumerate((first,second)):
        with Image.open(file) as source:
            assert source.size==(1920,1080),file
            photo=source.convert("RGB").resize((width,height),Image.Resampling.LANCZOS)
        image.paste(photo,(i*width,50))
        labels.text((i*width+16,7),heading,fill=(238,238,231),font=font)
    image.save(new/filename,quality=96,subsampling=0)


for pic,title in (("quadrant","左手 · 推力与供电"),("starboard","右手 · 导航与起落架"),
                  ("whole","椅后总览")):
    pair(pic+"-pair.jpg",(old/(pic+".png"),title+"　改前"),(new/(pic+".png"),title+"　改后"))
pair("unpainted.jpg",(new/"left-clay.png","左台 · 单灰"),(new/"right-clay.png","右台 · 单灰"))
pair("both-stations.jpg",(new/"port-workstation.png","左台 · 从托腕到侧屏"),
     (new/"starboard-workstation.png","右台 · 从托腕到侧屏"))

stock=np.asarray(Image.open(base/"stock-foreground.png").getchannel("A"))>127
after=np.asarray(Image.open(new/"aperture.png").getchannel("A"))>127
assert stock.shape==after.shape==(810,1440)
edge=np.minimum(np.where(stock.any(0),stock.argmax(0),stock.shape[0]),574)
added=int(np.count_nonzero(after & (np.arange(stock.shape[0])[:,None]<edge)))
dest=new/"inspection.json"
result=json.loads(dest.read_text(encoding="utf-8"))
result.update(windshieldExtraPixels=added,maskResolution=[1440,810],installed=False,
              preview="Blender Cycles",baseline="detail-machined/K01-E2-machined.blend",
              additionalFit="fit.json",
              reviewRevisions={"ZG-ART-HELM-WINGS-01":"review-01","ZG-ART-HELM-WINGS-02":"review-02"},
              sourceRevision="https://github.com/Eray114514/Deep-Space/tree/fc049633b00e5e95c8bdb8e6646a80817f08a23b")
dest.write_text(json.dumps(result,indent=2),encoding="utf-8")
print(json.dumps(result,ensure_ascii=False))
assert added==0
