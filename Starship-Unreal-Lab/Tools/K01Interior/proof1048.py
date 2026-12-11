"""Contact sheets derived solely from matching isolated-client cameras, no exposure edits."""
from accept1038 import root,read,take
from PIL import Image,ImageFont,ImageDraw
import sys
z=sys.argv[1]
out=root/'review/H25-H26'
out.mkdir(parents=True,exist_ok=True)
white='#f5f7f4'
amber='#ffc668'
def font(sz):return ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',sz)
def sheet(panels,name):
    page=Image.new('RGB',(1460,72+len(panels)*500),'#121b20')
    draw=ImageDraw.Draw(page)
    for i,(cards,region,box,label) in enumerate(panels):
        for j,(p,tag) in enumerate(cards):
            x=16+720*j
            y=61+500*i
            draw.text((x,y-45),tag,font=font(24),fill=white)
            photo=Image.open(p).convert('RGB').crop(region)
            assert photo.width*400==photo.height*704
            page.paste(photo.resize((704,400),Image.Resampling.LANCZOS),(x,y))
            a,b,c,d=box
            draw.rectangle((x+a,y+b,x+c,y+d),outline=amber,width=2)
        draw.text((16,y+411),label,font=font(21),fill=white)
    page.crop((0,0,1460,len(panels)*500+23)).save(out/name,quality=95,subsampling=0)
old,cam1,*_=take('folds47',z.split('48B')[0])
new,cam2,*_=take('folds47',z)
assert cam1==cam2
def pair(k):return [(old/(k+'.png'),'改前   /   隔离客户端实拍'),(new/(k+'.png'),'改后   /   隔离客户端实拍')]
sheet([(pair('rail'),(80,80,1840,1080),(222,103,484,390),'挂杆位置不变。两层布顺着挂点收褶，越往下越松，织带随布面转折。'),
       (pair('towel-hem'),(80,40,1840,1040),(105,92,590,355),'下摆两端错开，卷边和深色织带沿用同一道起伏。')],'towel48.jpg')
p,keys,exe,f=take('fabric48full',z)
def moment(t,label):return (p/f'whole-{t:03d}.png',label+'   /   隔离客户端实拍')
sheet([([moment(0,'静止'),moment(44,'加速')],(400,480,1456,1080),(172,80,465,391),'束带以上固定，下摆随加速往船尾偏。机位固定，用速度与航向采样驱动。'),
       ([moment(128,'制动'),moment(420,'回稳')],(400,480,1456,1080),(172,80,465,391),'制动时反向摆动，随后逐渐停稳。帘脚与床品的间隙另用模型检查。')],'motion48.jpg')

