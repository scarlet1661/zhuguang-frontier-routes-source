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
if sys.argv[2:]==['torsion55']:
    tag='drape55b' if z.endswith('55B') else 'drape55'
    a,ka,ea,_=take(tag,z[:-3])
    b,kb,eb,_=take(tag,z)
    trial=read(root/z/'trial55.json')
    assert ka==kb and ea==eb==trial['exe']
    rows=[]
    for prefix,title,region,box in [
        ('aisle','过道站姿',(80,80,1840,1080),(207,61,505,399)),
        ('hem','帘脚近景',(395,459,1451,1059),(67,103,621,396))]:
        key=max((k for k in trial['pixels'] if k.startswith(prefix)),key=trial['pixels'].get)
        tick=int(key[-3:])
        rows.append(([(a/(key+'.png'),'改前 · 隔离客户端实拍'),(b/(key+'.png'),'改后 · 同机位实拍')],
                     region,box,f'{title}，同一段航速与转向输入，第 {tick/60:.2f} 秒。看束带下方及两侧布边。'))
    sheet(rows,'curtain55.jpg')
    raise SystemExit
if sys.argv[2:]==['under54']:
    trial=read(root/z/'trial54.json')
    frames={}
    for tag in ('chair50','probe54'):
        a,ka,ea,_=take(tag,z[:-3])
        b,kb,eb,_=take(tag,z)
        assert ka==kb and ea==eb==trial['client']
        for view,*_ in ka:
            frames[view]=[(a/(view+'.png'),'改前 · 隔离客户端实拍'),(b/(view+'.png'),'改后 · 同机位实拍')]
    sheet([(frames[k],(80,80,1840,1080),mark,label) for k,mark,label in [
        ('approach',(225,129,462,399),'从通道走近。椅垫和餐桌位置不动，改动集中在椅面下方。'),
        ('aisle',(145,178,469,399),'从过道看两根落地支腿、脚踏横杆和下端接头。'),
        ('inner',(138,4,361,145),'低机位看向桌底。连杆末端由吊耳承托，保留旁边的柜体。')]],'under54.jpg')
    raise SystemExit
if sys.argv[2:]==['rail53']:
    a,ka,ea,_=take('rail53',z[:-3])
    b,kb,eb,_=take('rail53',z)
    assert ka==kb and ea==eb==read(root/z/'rail-trial1053.json')['exe']
    sheet([([(a/(n+'.png'),'改前 · 隔离客户端实拍'),(b/(n+'.png'),'改后 · 同机位实拍')],region,box,desc)
           for n,region,box,desc in [
           ('rail',(80,40,1840,1040),(205,23,489,204),'从厨房通道看挂杆，原来的直线变成几处宽窄不同的轻微隆起。'),
           ('bar',(80,40,1840,1040),(58,119,627,259),'左端随布边略微卷起，右端压回杆面。下方的竖褶延伸到了折弯处。'),
           ('edge',(60,64,1644,964),(89,8,546,182),'沿杆斜看，包边和布身共用同一条折线，原来均匀的圆弧有了松紧变化。')]],'rail53.jpg')
    p=root/('sway53-M02R2-'+z[:-3]+'-C02')/'haven/1080'
    shots=read(root/z[:-3]/'sway53-edges.json')['edgesAndSixHighlights']
    assert len(shots)==121 and shots[0]==shots[-1]
    sheet([([(p/f'pleats-{n:03d}.png',label) for n,label in pair],(80,40,1840,1040),(207,217,486,397),desc)
           for pair,desc in [
           ([(0,'隔离客户端实拍 · 静止'),(38,'加速中 · 0.63 秒')],'同一帘脚机位，使用模拟航速与转向输入。束带以下向左摆开。'),
           ([(132,'减速 · 2.20 秒'),(240,'回稳 · 4.00 秒')],'减速后向另一侧摆，随后回到初始位置。静帧只能看位置，运动请看视频。')]],'sway53.jpg')
    raise SystemExit
if sys.argv[2:]==['sit51b']:
    p,_,exe,_=take('sit51b',z)
    assert read(root/z/'seat-trial1051.json')['exe']==exe
    old=p.parents[2]/p.parents[1].name.replace('sit51b-','sit51-')/'haven/1080'
    full=(80,40,1840,1040)
    sheet([
      ([(p/'side-001.png','隔离客户端实拍 · 空椅'),(p/'side-096.png','同机位 · 坐稳')],full,(101,120,610,269),'垫面随落座压低 2.54 厘米，前缘滚边仍托在椅框上。诊断镜头不显示人体。'),
      ([(p/'seam-096.png','隔离客户端实拍 · 受压'),(p/'seam-220.png','同机位 · 离座后回弹')],full,(130,75,571,233),'起身后先恢复行走，坐垫继续回弹，最后切回原来的静态网格。'),
      ([(old/'guest-096.png','落座视野 · 原朝向'),(p/'guest-096.png','同一眼点 · 调整朝向后')],full,(424,145,701,328),'按交互键落座后，视线稍转向右，碗、杯和平板同时入画。这里用合成输入验证玩家视角。')],'sit51b.jpg')
    raise SystemExit
if sys.argv[2:]==['reading52']:
    a,ka,ea,_=take('reading52',z[:-3])
    b,kb,eb,_=take('reading52',z)
    assert ka==kb and ea==eb==read(root/z/'reading-trial1052.json')['exe']
    sheet([([(a/(n+'.png'),'隔离客户端实拍 · 原书架'),(b/(n+'.png'),'同机位 · 手册与挡书卡')],(80,40,1840,1040),box,desc)
           for n,box,desc in [
           ('shelf-player',(268,109,481,281),'通道站姿看卧铺。四册手册缩窄，固定杆保留，两只挡书卡夹住书排。'),
           ('aisle-standing',(76,19,590,370),'从上方看，四册书的高度和厚度错开，第三册露出夹页。书脊还偏素。'),
           ('back',(209,100,510,335),'从另一侧检查书架和小设备的净空。手册目前为静态，尚不能抽取。')]],'reading52.jpg')
    raise SystemExit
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

