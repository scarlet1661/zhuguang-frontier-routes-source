from pathlib import Path
from PIL import Image,ImageFont,ImageDraw
out=Path(__file__).resolve().parents[2]/'Automation/Evidence/CabinetType726'
old=out.parent/'Distribution725'
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',19)
for h in (720,1080):
    board=Image.new('RGB',(1100,498),(30,35,38))
    draw=ImageDraw.Draw(board)
    for col,(folder,caption) in enumerate([(old/'normal-r2/shipping','MAIN725 原字牌'),(out/'shipping','A · Barlow 调整版')]):
        x=col*550
        draw.text((x+16,8),caption,font=font,fill='white')
        for state,rect,y,sz in [('service',(263,172,595,321),46,(510,229)),('aisle',(511,249,715,444),282,(212,202))]:
            im=Image.open(folder/str(h)/(state+'.png'))
            box=tuple(round(v*h/720) for v in rect)
            view=im.crop(box).resize(sz,Image.Resampling.LANCZOS)
            board.paste(view,(x+(550-sz[0])//2,y))
    board.save(out/f'lettering-pair-{h}.png')
# First A composition and adjusted A, same background/rendering and observer.
board=Image.new('RGB',(830,421),(29,35,38))
d=ImageDraw.Draw(board)
for col,(folder,stem,cap) in enumerate([(old/'type-study','A','A 初稿'),(out,'adjusted-A','A 调整版')]):
    x=col*415
    d.text((x+15,7),cap,font=font,fill='white')
    for state,rect,y in [('service',(265,173,590,319),50),('aisle',(519,253,709,443),208)]:
        im=Image.open(folder/(stem+'-'+state+'.png')).crop(rect)
        board.paste(im,(x+(415-im.width)//2,y))
board.save(out/'A-proportion-comparison.png')
