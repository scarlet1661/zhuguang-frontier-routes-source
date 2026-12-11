"""Pair ungraded whole-cabin player captures with the H18K baseline."""
import json
import sys
from PIL import Image, ImageDraw, ImageFont
from accept1038 import base,root,take

def sheet(zone,tag='tour20D61'):
    old,keys,exe,_=take('tour20D61',base)
    new,keys_new,exe_new,_=take(tag,zone)
    assert keys==keys_new and exe==exe_new and len(keys)==18
    panels=[
        ('from-hold',(181,164,1786,910),'货舱门口望向驾驶舱，两侧家具、甲板和顶棚处在同一个光照环境里。'),
        ('galley',(365,217,1440,1024),'从通道看厨房，比较灯下的台面、柜门与水槽边缘。'),
        ('pillow',(280,420,1680,1050),'床头站姿，比较被褥的厚度、褶皱和靠墙接触处。'),
        ('dining',(115,584,1408,1040),'从餐桌旁看杯碗、餐食和桌边的承托。')]
    page=Image.new('RGB',(1312,1688),'#172128')
    draw=ImageDraw.Draw(page)
    font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',21)
    for i,(k,roi,desc) in enumerate(panels):
        y=8+i*420
        for j,(folder,title) in enumerate(((old,'H18K · 改前'),(new,'当前隔离版 · 同机位'))):
            x=8+j*654
            draw.text((x,y),title,font=font,fill='white')
            with Image.open(folder/(k+'.png')) as im:
                frame=im.convert('RGB').resize((640,360),Image.Resampling.LANCZOS)
            ImageDraw.Draw(frame).rectangle(tuple(v/3 for v in roi),outline='#c9aa65',width=2)
            page.paste(frame,(x,y+28))
        draw.text((8,y+391),desc,font=font,fill='white')
    suffix='e' if tag=='tour20D61e' else ''
    page.save(root/'review/H19-H22'/('whole61'+suffix+'.jpg'),quality=94,subsampling=0)
    (root/zone/('tour61'+suffix+'.json')).write_text(json.dumps(dict(baseline=base,zone=zone,exe=exe,matched=len(keys),views=[k[0] for k in keys]),indent=1),encoding='utf8')

if __name__=='__main__':
    sheet(*sys.argv[1:])
