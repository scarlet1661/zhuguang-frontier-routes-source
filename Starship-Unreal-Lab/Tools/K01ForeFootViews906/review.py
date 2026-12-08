"""Synchronize four independently photographed views using the original cycle indices."""
import io
import json
import subprocess
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01ForeFootCycle905 import review as previous

OUT=previous.OUT.parent/HERE.name
LABELS={'cycle':'斜前方 · 船腹全景','front':'正前方 · 脚掌与双门',
        'under':'舱口下方 · 收纳与合门','rear':'侧后方 · 主梁与后撑'}


def render_views(directories,dest,encode_names):
    dest.mkdir(exist_ok=True,parents=True)
    font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',23)
    template=Image.new('RGB',(1280,792),'#182024')
    draw=ImageDraw.Draw(template)
    for j,(name,label) in enumerate(LABELS.items()):
        if name in encode_names:
            previous.encode_cycle(directories[name],name,dest/f'{name}-720.mp4')
        draw.text((12+640*(j%2),2+396*(j//2)),label,font=font,fill='#eeeae4')

    motion=[]
    video=dest/'four-angles.mp4'
    cmd=['ffmpeg','-hide_banner','-loglevel','error','-y','-f','image2pipe','-framerate','35',
         '-c:v','mjpeg','-i','-','-an','-c:v','libx264','-crf','17','-pix_fmt','yuv420p',
         '-movflags','+faststart',str(video)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as encoder:
        for i in range(101):
            board=template.copy()
            for j,name in enumerate(LABELS):
                folder=directories[name]
                with Image.open(folder/f'{name}-{i:03}.png') as frame:
                    view=frame.convert('RGB').resize((640,360),Image.Resampling.LANCZOS)
                board.paste(view,(640*(j%2),36+396*(j//2)))
            encoded=io.BytesIO()
            board.save(encoded,format='JPEG',quality=95,subsampling=0)
            if i in (0,25,45,50):
                (dest/f'four-{i:03}.jpg').write_bytes(encoded.getvalue())
            repeats=35 if i==50 else 25 if i in (0,100) else 1
            for _ in range(repeats):
                encoder.stdin.write(encoded.getvalue())
            if i%2==0:
                motion.append(board.resize((896,554),Image.Resampling.LANCZOS))
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError('Four-view encode failed')
    atlas=Image.new('RGB',(896,554*5))
    for j,k in enumerate((0,8,15,22,25)):
        atlas.paste(motion[k],(0,554*j))
    palette=atlas.quantize(256)
    gif=[im.quantize(palette=palette,dither=Image.Dither.NONE) for im in motion]
    durations=[110]*len(gif)
    durations[0]=durations[-1]=700
    durations[25]=1000
    gif[0].save(dest/'four-angles-slow.gif',save_all=True,append_images=gif[1:],
                duration=durations,loop=0,disposal=1,optimize=False)

if __name__=='__main__':
    new=Path(json.loads((OUT/'result.json').read_bytes())['directory'])
    original=Path(json.loads((previous.OUT/'result.json').read_bytes())['directory'])
    render_views({name: original if name=='cycle' else new for name in LABELS},OUT/'review',{'front','under','rear'})
