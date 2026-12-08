"""Present the untouched native frames and a separately labelled anatomy view."""
import json,sys
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
HERE=Path(__file__).resolve().parent;OUT=HERE.parents[1]/'Automation/Evidence'/HERE.name
REV=OUT/'review'
def capture(root):
    bundle=Path(json.loads((root/'selected-assets.json').read_bytes())['directory']).name
    return root/'shipping'/bundle/'720'
old=capture(OUT.parent/'K01ForeFootBox902');live=capture(OUT)
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',22)
def board(name,items,w=720):
    h=round(w*9/16)
    b=Image.new('RGB',(2*w+18,(h+45)*((len(items)+1)//2)+6),'#192023');draw=ImageDraw.Draw(b)
    for i,(p,label) in enumerate(items):
        x=6+(i%2)*(w+6);y=4+(i//2)*(h+45)
        with Image.open(p) as im:b.paste(im.convert('RGB').resize((w,h),Image.Resampling.LANCZOS),(x,y+35))
        draw.text((x+4,y),label,font=font,fill='#eeede9')
    b.save(REV/name,quality=95,subsampling=0)
assert (live/'captures.json').is_file()
board('shipping-side.jpg',[(old/'side-00.png','MAIN902 · 原箱梁 / 实机'),(live/'side-00.png','MAIN903 · 下放轴座与叉臂 / 同机位实机')])
board('clay-side.jpg',[(OUT.parent/'K01ForeFootBox902/review/side.png','MAIN902 · 原箱梁 / 灰模'),(REV/'side.png','MAIN903 · 下放轴座与叉臂 / 同机位灰模')])
board('inside-out.jpg',[(REV/'stowed.png','收起 · 从舱顶剖开看 / 灰模'),(live/'aperture-closed.png','收起 · 从船腹看关门 / 实机')])
board('two-views.jpg',[(REV/'mechanism.png','正侧 · 主轴、后撑与脚座 / 灰模'),(REV/'back.png','背斜 · 箱梁截面与销座 / 灰模')])
reference=Path.home()/'.codex/generated_images/01a147cd-16e2-7792-aa7f-c2d6f0243b2b/exec-4f009982-0515-474c-8918-809c6ebdb697.png'
sheet=Image.new('RGB',(1460,866),'#192023')
draw=ImageDraw.Draw(sheet)
draw.text((12,5),'选定 A · 示意图的主梁、减震杆与后撑',font=font,fill='#eeede9')
with Image.open(reference) as im:
    crop=im.crop((135,45,1525,467))
    crop.thumbnail((1436,368),Image.Resampling.LANCZOS)
    sheet.paste(crop,((1460-crop.width)//2,40))
for x,n,label in [(8,'concept-angle-before.png','MAIN902 · 原灰模'),(736,'concept-angle.png','MAIN903 · 同机位新灰模')]:
    draw.text((x+4,421),label,font=font,fill='#eeede9')
    with Image.open(REV/n) as im:sheet.paste(im.convert('RGB').resize((716,403),Image.Resampling.LANCZOS),(x,456))
sheet.save(REV/'reference-and-yoke.jpg',quality=95,subsampling=0)
frames=[]
for i in range(21):
    with Image.open(live/f'side-{i:02}.png') as im:frames.append(im.convert('RGB').resize((800,450),Image.Resampling.LANCZOS))
key=Image.new('RGB',(400,3*225))
for n,index in enumerate((0,12,20)):key.paste(frames[index].resize((400,225)),(0,225*n))
palette=key.quantize(256);frames=[x.quantize(palette=palette,dither=Image.Dither.NONE) for x in frames]
cycle=frames+frames[-2:0:-1]
cycle[0].save(REV/'shipping-cycle.gif',save_all=True,append_images=cycle[1:],loop=0,duration=[750]+[76]*19+[750]+[76]*19,optimize=False)
