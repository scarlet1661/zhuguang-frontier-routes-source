"""Compare illumination at identical poses and export the chosen four-view cycle."""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from capture import OUT, FRONT, BAY, angles, game
from K01ForeFootViews906.review import LABELS, render_views

FONT='C:/Windows/Fonts/msyh.ttc'


def sample(folder):
    return Path(game.read(folder/'result.json')['directory'])


def sheet(path,entries,columns,width,font_size):
    height=width*9//16
    header=font_size+15
    rows=(len(entries)+columns-1)//columns
    sheet=Image.new('RGB',(columns*(width+4),rows*(height+header+4)),'#182024')
    draw=ImageDraw.Draw(sheet)
    font=ImageFont.truetype(FONT,font_size)
    for j,(label,src) in enumerate(entries):
        x=(j%columns)*(width+4)
        y=(j//columns)*(height+header+4)
        draw.text((x+6,y+1),label,font=font,fill='#efefeb')
        with Image.open(src) as image:
            sheet.paste(image.convert('RGB').resize((width,height),Image.Resampling.LANCZOS),(x,y+header))
    path.parent.mkdir(parents=True,exist_ok=True)
    sheet.save(path,quality=94,subsampling=0)


def calibration():
    old=sample(angles.OUT)
    new=sample(OUT/'calibration')
    entries=[]
    for level in (-1,0,1,2,3):
        tag='原侧光' if level<0 else f'{FRONT[level]} / {BAY[level]} cd'
        for name,frame,pose in [('front',0,'正前 · 落地'),('under',0,'仰视 · 落地'),('under',25,'仰视 · 半收'),('under',39,'仰视 · 入舱'),('under',50,'仰视 · 关门')]:
            src=old/f'{name}-{frame:03}.png' if level<0 else new/f'{name}-{level}-{frame:03}.png'
            entries.append((pose+'　'+tag,src))
    sheet(OUT/'calibration/levels.jpg',entries,5,280,15)


def motion(front,bay):
    new=sample(OUT/f'motion-f{front}-b{bay}')
    old=sample(angles.OUT)
    dest=OUT/'review'
    entries=[]
    for view,frame,label in [('front',0,'正前方 · 落地'),('under',0,'舱口仰视 · 主梁上端'),('under',43,'舱口仰视 · 腹门合拢')]:
        for name,folder in [('原侧光',old),('三灯',new)]:
            entries.append((name+'　'+label,folder/f'{view}-{frame:03}.png'))
    sheet(dest/'before-after.jpg',entries,2,640,22)
    render_views({name:new for name in LABELS},dest,set(LABELS))
    game.write(dest/'selection.json',dict(originalCd=22,frontCd=FRONT[front],bayCd=BAY[bay],directory=str(new)))

if __name__=='__main__':
    if sys.argv[1]=='calibrate':
        calibration()
    else:
        motion(int(sys.argv[1]),int(sys.argv[2]))
