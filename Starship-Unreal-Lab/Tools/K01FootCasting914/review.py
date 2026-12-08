"""Pair untouched grey renders from the same camera at the same scale."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont

dest=Path(__file__).resolve().parents[2]/'Automation/Evidence/K01FootCasting914/review'
prior=dest.parent.parent/'K01Stance913/review'
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',24)
for prefix,before,after in [('foot',dest/'foot-before.png',dest/'foot-after.png'),
                            ('rear',prior/'after-rear.png',dest/'rear-after.png')]:
    width=680
    photos=[Image.open(p).convert('RGB') for p in (before,after)]
    assert photos[0].size==photos[1].size
    height=round(width*photos[0].height/photos[0].width)
    board=Image.new('RGB',(width*2+12,height+54),(30,36,39))
    draw=ImageDraw.Draw(board)
    for i,(im,caption) in enumerate(zip(photos,['MAIN913 · 原脚掌','MAIN914 · 梯形铸造底座'])):
        x=i*(width+12)
        draw.text((x+14,10),caption,font=font,fill='#edece6')
        board.paste(im.resize((width,height),Image.Resampling.LANCZOS),(x,54))
    board.save(dest/(prefix+'-pair.jpg'),quality=92,subsampling=0)
