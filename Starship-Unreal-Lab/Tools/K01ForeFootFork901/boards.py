from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
here=Path(__file__).resolve()
p=here.parents[2]/'Automation/Evidence'/here.parent.name/'review'
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',24)
def compare(name,rows):
    w=720; h=405; board=Image.new('RGB', (w*2+18,458), '#182023')
    draw=ImageDraw.Draw(board)
    for i,(source,label) in enumerate(rows):
        x=6+i*(w+6)
        with Image.open(p/(source+'.png')) as img:board.paste(img.resize((w,h),Image.Resampling.LANCZOS),(x,46))
        draw.text((x+6,5),label,font=font,fill='#efece6')
    board.save(p/(name+'.jpg'),quality=94,subsampling=0)
compare('deployed-comparison',[('side-old','MAIN900   双套筒'),('side-new','MAIN901   宽臂内折')])
compare('closed-comparison',[('stowed','从舱顶剖开看收纳'),('closed','同一收起姿态，从船腹外看')])
