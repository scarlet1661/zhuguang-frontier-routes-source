"""Deliver the same verified Shipping frames at mechanism speed and slower for inspection."""
import json
import subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parents[2]/'Automation/Evidence/K01ForeFootCycle905'


def encode_cycle(source,prefix,video):
    # 50 intervals at 35 fps preserve the game's 0.7/s landing travel.
    cmd=['ffmpeg','-hide_banner','-loglevel','error','-y','-f','image2pipe','-framerate','35',
         '-c:v','png','-i','-','-an','-c:v','libx264','-crf','17','-pix_fmt','yuv420p',
         '-movflags','+faststart',str(video)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as encoder:
        for i in range(101):
            frame=(source/f'{prefix}-{i:03}.png').read_bytes()
            repeats=35 if i==50 else 25 if i in (0,100) else 1
            for _ in range(repeats):
                encoder.stdin.write(frame)
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError('Video encoding failed')

def main():
    source=Path(json.loads((OUT/'result.json').read_bytes())['directory'])
    review=OUT/'review'
    review.mkdir(exist_ok=True)
    encode_cycle(source,'cycle',review/'belly-cycle-720.mp4')
    small=[]
    for i in range(101):
        with Image.open(source/f'cycle-{i:03}.png') as im:
            small.append(im.convert('RGB').resize((768,432),Image.Resampling.LANCZOS))
    palette_sheet=Image.new('RGB',(768,432*5))
    for row,i in enumerate((0,20,39,45,50)):
        palette_sheet.paste(small[i],(0,row*432))
    palette=palette_sheet.quantize(colors=256)
    thumb=[im.quantize(palette=palette,dither=Image.Dither.NONE) for im in small]
    times=[60]*101
    times[0]=times[-1]=700
    times[50]=1000
    thumb[0].save(review/'belly-cycle-slow.gif',save_all=True,append_images=thumb[1:],
                  loop=0,duration=times,disposal=1,optimize=False)
    tile=(560,315)
    board=Image.new('RGB',(tile[0]*2+18,(tile[1]+39)*2+6),'#182024')
    pen=ImageDraw.Draw(board)
    font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',20)
    for j,(i,caption) in enumerate(((0,'落地'),(25,'主梁与脚掌向内收'),(39,'架体就位，腹门仍张开'),(50,'两扇腹门合拢'))):
        x=6+(tile[0]+6)*(j%2)
        y=4+(tile[1]+39)*(j//2)
        pen.text((x,y),caption,font=font,fill='#efefeb')
        board.paste(small[i].resize(tile,Image.Resampling.LANCZOS),(x,y+31))
    board.save(review/'belly-sequence.jpg',quality=94,subsampling=0)

if __name__=='__main__':
    main()
