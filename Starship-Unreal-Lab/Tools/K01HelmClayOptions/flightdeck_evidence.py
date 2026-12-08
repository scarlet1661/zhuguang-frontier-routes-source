"""Same-camera comparison sheets from full, uncropped Cycles images."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

base=Path(__file__).resolve().parents[2]/"Automation/Evidence/K01HelmClayOptions"
old=base/"flightdeck-r2"
new=base/"flightdeck-reviewed"
font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",24)

def compare(filename,first,second):
    w,h=992,558
    canvas=Image.new("RGB",(w*2+6,h+47),(22,29,33))
    draw=ImageDraw.Draw(canvas)
    for i,(path,caption) in enumerate((first,second)):
        with Image.open(path) as im:
            assert im.size==(1920,1080),path
            canvas.paste(im.convert("RGB").resize((w,h),Image.Resampling.LANCZOS),(i*(w+6),47))
        draw.text((16+i*(w+6),6),caption,font=font,fill=(230,235,230))
    canvas.save(new/filename,quality=95,subsampling=0)

compare("whole-comparison.jpg",(old/"before-whole.png","椅后 · 原驾驶台 · 熄屏"),
        (new/"whole-off.png","同机位 · 新驾驶台 · 熄屏"))
compare("eye-comparison.jpg",(old/"before-eye.png","驾驶座平视 · 原驾驶台 · 熄屏"),
        (new/"pilot-off.png","同机位 · 新驾驶台 · 熄屏"))
compare("hands.jpg",(new/"port-work.png","左手位 · 推力、供电与托腕"),
        (new/"starboard-work.png","右手位 · 导航、选择器与键盘"))
