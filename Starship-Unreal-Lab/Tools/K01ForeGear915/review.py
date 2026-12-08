"""Present the actual 720p capture at runtime speed and a slower inspection loop."""
import json
from pathlib import Path
import subprocess
import shutil
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1]/'Automation/Evidence'/HERE.name
source = Path(json.loads((OUT/'result.json').read_bytes())['directory'])
review = OUT/'review'
review.mkdir(exist_ok=True)
frames = [source/f'cycle-{i:03d}.png' for i in range(101)]
assert all(p.is_file() for p in frames)
movie = review/'foregear-cycle-720.mp4'
# Advance() moves Landing by 0.7 per second; 50 samples span each traversal.
# The only editorial holds are at fully grounded and fully stowed.
ffmpeg = shutil.which('ffmpeg')
args = [ffmpeg,'-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-r','35','-i','pipe:0',
        '-an','-c:v','libx264','-preset','fast','-crf','17','-pix_fmt','yuv420p','-movflags','+faststart',str(movie)]
small = []
durations = []
with subprocess.Popen(args,stdin=subprocess.PIPE) as proc:
    for i,p in enumerate(frames):
        with Image.open(p) as im:
            im = im.convert('RGB')
            assert im.size == (1280,720)
            raw = im.tobytes()
            repeat = {0:16,50:24,100:24}.get(i,1)
            for _ in range(repeat):
                proc.stdin.write(raw)
            if i%2==0:
                small.append(im.resize((800,450),Image.Resampling.LANCZOS))
                durations.append({0:650,50:1000,100:650}.get(i,110))
    proc.stdin.close()
    assert proc.wait()==0
# Use one palette for the entire loop to prevent changing ramp/skin tones.
samples = Image.new('RGB',(200,113*len(small)))
for i,im in enumerate(small):
    samples.paste(im.resize((200,113)),(0,113*i))
palette = samples.quantize(colors=256,method=Image.Quantize.MEDIANCUT)
loop = [im.quantize(palette=palette,dither=Image.Dither.FLOYDSTEINBERG) for im in small]
loop[0].save(review/'foregear-cycle.gif',save_all=True,append_images=loop[1:],duration=durations,loop=0,optimize=False,disposal=1)
font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',21)
sheet = Image.new('RGB',(1280,804),(23,30,34))
draw=ImageDraw.Draw(sheet)
for n,(i,label) in enumerate([(0,'脚掌着地'),(15,'中置支架收拢'),(31,'脚掌已收入，舱门尚开'),(50,'双扇舱门闭合')]):
    x,y=(n%2)*640,(n//2)*402
    with Image.open(frames[i]) as im:
        sheet.paste(im.resize((640,360),Image.Resampling.LANCZOS),(x,y))
    draw.text((x+14,y+365),label,font=font,fill='#e8ebe8')
sheet.save(review/'foregear-positions.jpg',quality=92,subsampling=0)
print(movie)
