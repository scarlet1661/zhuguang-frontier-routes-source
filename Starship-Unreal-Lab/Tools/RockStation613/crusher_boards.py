"""Create full-size paired diagrams from the CPU study and the original game frames."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ev=Path(__file__).resolve().parents[2]/'Automation/Evidence'
out=ev/'Crusher631'
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',19)
for key,title in [('approach-near','734 米进港'),('berth-wide','泊位')]:
    photo=Image.open(ev/'Mouth624/terminal/shipping/720'/f'{key}.png').convert('RGBA')
    result=Image.new('RGB',(1280,1516),'#172229')
    pen=ImageDraw.Draw(result)
    with np.load(out/(key+'.npz')) as store:
        for i,layer in enumerate(store['layers']):
            view=Image.alpha_composite(photo,Image.fromarray(layer))
            result.paste(view,(0,38+i*758))
            label=['现装直仓身','方案：仓底收成斜面，落到原基座'][i]
            pen.text((15,5+i*758),title+'  /  '+label+'     ·     同机位实拍底图，设备为 CPU 单灰示意',font=font,fill='white')
    result.save(out/(key+'-pair.jpg'),quality=94,subsampling=0)
