from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
here=Path(__file__).resolve()
p=here.parents[2]/'Automation/Evidence'/here.parent.name/'review'
imgs=[]
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',19)
for i in list(range(1,82,4))+list(range(77,1,-4)):
    back=len(imgs)>=21
    with Image.open(p/'motion-frames'/f'{i:02d}.png') as img:
        board=Image.new('RGB',(img.width,img.height+37),'#182023');board.paste(img,(0,37))
    title=('收架 · 两膝内折' if i>=19 else '收架 · 关闭腹门') if back else ('舱门关闭' if i==1 else '放架 · 双门打开' if i<19 else '落地' if i==81 else '放架 · 双臂展开')
    ImageDraw.Draw(board).text((10,3),'MAIN901   灰模剖视    /    '+title,fill='#eeeeea',font=font)
    imgs.append(board)
duration=[850]+[100]*19+[850]+[100]*19
imgs[0].save(p/'fold-cycle.gif',save_all=True,append_images=imgs[1:],duration=duration,loop=0,disposal=2)
with Image.open(p/'fold-cycle.gif') as playback:assert playback.n_frames==40
