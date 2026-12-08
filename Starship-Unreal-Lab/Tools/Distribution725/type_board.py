from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
out=Path(__file__).resolve().parents[2]/'Automation/Evidence/Distribution725/type-study'
board=Image.new('RGB',(1008,442),(29,37,40))
d=ImageDraw.Draw(board)
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',18)
small=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',14)
d.text((14,9),'红隼配电柜 · 同机位字样对照',font=font,fill='white')
d.text((14,41),'上排为维修位左上抽屉，下排为货舱通道的整柜。均按 720p 原画幅裁出。',font=small,fill='#ced5d6')
for i,(k,title) in enumerate([('A','Barlow 半窄体'),('B','Roboto 窄粗体'),('C','Droid 等宽体')]):
    x=10+i*334
    d.text((x,72),k+'   '+title,font=font,fill='#e6c899')
    for view,rect,y in [('service',(266,175,586,319),108),('aisle',(519,253,709,443),252)]:
        im=Image.open(out/(k+'-'+view+'.png')).convert('RGB')
        board.paste(im.crop(rect),(x+(320-(rect[2]-rect[0]))//2,y))
board.save(out/'three-options.png')
