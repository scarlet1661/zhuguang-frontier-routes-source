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
if z.endswith('48B3R50A'):
    a,ka,ea,_=take('chair50',z[:-3])
    b,kb,eb,_=take('chair50',z)
    assert ea==eb and ka==kb and read(root/z/'inspection1050.json')['exe']==ea
    def chair(view):
        return [(a/(view+'.png'),'改前   /   隔离客户端实拍'),(b/(view+'.png'),'改后   /   隔离客户端实拍')]
    sheet([(chair('approach'),(80,80,1840,1080),(217,163,465,350),'从通道看。保留椅面高度、餐桌和餐具，重做坐垫与下方支承。'),
           (chair('binding'),(80,80,1840,1080),(74,169,652,390),'近看前缘。浅色包边贴着坐垫转角走，原来伸到座盘外的两截已经收回。'),
           (chair('eye'),(80,0,1840,1000),(250,64,444,195),'座盘下方。杆端的销轴收进两片耳座中，盘底留出弧形转动空间。')],'chair50.jpg')
    raise SystemExit
if '48B3' in z:
    previous=z.split('48B3')[0]+'48B2'
    def match(tag,k):
        a,ka,*_=take(tag,previous)
        b,kb,*_=take(tag,z)
        assert ka==kb
        return [(a/(k+'.png'),'改前   /   隔离客户端实拍'),(b/(k+'.png'),'改后   /   隔离客户端实拍')]
    sheet([(match('folds47','rail'),(80,80,1840,1080),(220,54,495,390),'原挂杆和挂点不动，褶从杆下开始，由窄到宽。'),
           (match('folds47','bar'),(260,380,1492,1080),(85,98,645,390),'侧看挂杆下的两层布。实测挂杆和内层之间仍留约 0.21 毫米。'),
           (match('folds47','towel-hem'),(80,40,1840,1040),(85,75,607,358),'前后两面重新分配垂下的布长。下摆的深色织带跟随布面，保留卷边厚度。')],'towel49.jpg')
    sheet([(match('fabric48full','hem-012'),(408,480,1464,1080),(125,77,568,392),'加速初段。褶峰和褶谷的响应时间不同，左侧是上一版，右侧是这次实拍。'),
           (match('fabric48full','hem-152'),(408,480,1464,1080),(48,65,580,395),'制动后回摆。同一组合成航速与航向，镜头、曝光、输入和采样时间保持一致。')],'motion49.jpg')
    sys.exit()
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

