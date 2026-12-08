"""Give the two door details time to read in the unaltered Shipping frames."""
import json
import shutil
import subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

out = Path(__file__).resolve().parents[2]/'Automation/Evidence/K01DoorBeads917'
review = out/'review'
review.mkdir(exist_ok=True)
def capture(case):
    return Path(json.loads((out.parent/case/'result-1080.json').read_bytes())['directory'])

new = capture('K01DoorBeads917')
before = capture('K01BellyDoors916')
font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',19)
def sheet(tiles, filename):
    w,h=tiles[0][1].size
    page=Image.new('RGB',((w+8)*len(tiles)-8,h+40),(24,29,31))
    draw=ImageDraw.Draw(page)
    for i,(label,tile) in enumerate(tiles):
        x=(w+8)*i
        draw.text((x+8,4),label,font=font,fill='#eeeae3')
        page.paste(tile,(x,40))
    page.save(review/filename,quality=95,subsampling=0)

def detail(folder,frame):
    with Image.open(folder/f'cycle-{frame:03}.png') as im:
        return im.convert('RGB').crop((950,349,1475,690))
sheet([('改前 · 三块压痕',detail(before,36)),('改后 · 两道浅压筋',detail(new,36))],
      'door-inner-pair.jpg')

movie=review/'doors-cycle-1080.mp4'
args=[shutil.which('ffmpeg'),'-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24',
      '-s','1920x1080','-r','35','-i','pipe:0','-an','-c:v','libx264','-preset','fast','-crf','16',
      '-pix_fmt','yuv420p','-movflags','+faststart',str(movie)]
holds={0:18,36:58,39:70,50:58,100:22}
with subprocess.Popen(args,stdin=subprocess.PIPE) as proc:
    for i in range(101):
        with Image.open(new/f'cycle-{i:03}.png') as frame:
            buf=frame.convert('RGB').tobytes()
        for _ in range(holds.get(i,1)):
            proc.stdin.write(buf)
    proc.stdin.close()
    if proc.wait():
        raise RuntimeError('Could not encode door motion')
count = 101+sum(x-1 for x in holds.values())
meta=subprocess.check_output([shutil.which('ffprobe'),'-v','error','-select_streams','v:0',
                              '-show_entries','stream=nb_frames','-of','csv=p=0',str(movie)])
assert int(meta)==count
