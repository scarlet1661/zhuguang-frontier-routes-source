"""Contact sheets of unaltered Shipping images; section renders are separately labelled."""
from pathlib import Path
import json,math
from PIL import Image,ImageDraw,ImageFont
HERE=Path(__file__).resolve().parent
OUT=HERE.parents[1]/'Automation/Evidence'/HERE.name
OLD=OUT.parent/'K01ForeFootShip899'
DEST=OUT/'review'
def capture(case):
    key=Path(json.loads((case/'selected-assets.json').read_bytes())['directory']).name
    return case/'shipping'/key/'720'
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',23)
def board(name,items,width,ncol=2):
    with Image.open(items[0][0]) as img:h=round(img.height*width/img.width)
    board=Image.new('RGB',(ncol*(width+8)+8,math.ceil(len(items)/ncol)*(h+46)+6),'#171e21')
    draw=ImageDraw.Draw(board)
    for i,(path,caption) in enumerate(items):
        with Image.open(path) as im:
            x=8+(i%ncol)*(width+8);y=5+(i//ncol)*(h+46)
            draw.text((x+3,y+1),caption,font=font,fill='#eeeae3')
            board.paste(im.convert('RGB').resize((width,h),Image.Resampling.LANCZOS),(x,y+36))
    board.save(DEST/name,quality=95)
def main():
    live=capture(OUT);old=capture(OLD)
    before=json.loads((old/'phase-110.json').read_bytes())['presentationMetrics']['samples']
    after=json.loads((live/'phase-110.json').read_bytes())['presentationMetrics']['samples']
    assert all(before[22][k]==after[22][k] for k in ('file','camera','rotation','exposure','fov'))
    board('before-after.jpg',[(old/'belly-up.png','MAIN899 · 收起后脚垫仍在外面'),(live/'belly-up.png','MAIN900 · 同机位，脚垫入舱、外门闭合')],720)
    states=[('aperture-closed','巡航位 · 两扇门贴合船腹'),('aperture-opening','开门中 · 脚架仍在舱内'),
            ('aperture-open','开门到位 · 支柱仍折平'),('aperture-lowered','放架中 · 支柱转出、逐级伸长')]
    board('door-states.jpg',[(live/(f+'.png'),t) for f,t in states],620)
    board('section.jpg',[(DEST/'section-ground.png','几何剖视 · 展开，支柱斜撑到原落脚点'),(DEST/'section-inside.png','收起局部放大 · 下方横板是闭合外门')],610)
    frames=[]
    for i in range(21):
        with Image.open(live/f'side-{i:02d}.png') as im:frames.append(im.convert('RGB').resize((832,468),Image.Resampling.LANCZOS))
    thumb=Image.new('RGB',(416,234*4))
    for j,i in enumerate((0,9,15,20)):thumb.paste(frames[i].resize((416,234)),(0,j*234))
    palette=thumb.quantize(256)
    frames=[f.quantize(palette=palette,dither=Image.Dither.NONE) for f in frames]
    cycle=frames+frames[-2:0:-1]
    cycle[0].save(DEST/'gear-cycle.gif',save_all=True,append_images=cycle[1:],duration=[650]+[72]*19+[850]+[72]*19,loop=0,optimize=False)
if __name__=='__main__':main()

