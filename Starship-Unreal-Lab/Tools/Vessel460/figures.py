"""Native-triangle visibility and instrument data figures; not GPU captures."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Vessel460'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
from PIL import Image,ImageDraw,ImageFont
C=read(E/'native-current.json');assert C['passed'];R=read(Path(C['folder'])/'native.json')
O=E/'figures';O.mkdir(exist_ok=True)
def font(s):return ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',s)
def base(title,h):
    im=Image.new('RGB',(1560,h),'#10212a');d=ImageDraw.Draw(im)
    d.text((35,23),title,font=font(31),fill='#e2eef2')
    d.text((35,76),'MAIN460 · Unreal 原生网格／数据的 CPU 说明图，非游戏实拍',font=font(23),fill='#a0b8c5')
    return im,d
im,d=base('风挡实体开口：玻璃前的蒙皮已移除',1120)
for i,row in enumerate(R['rays'][:2]):
    y=135+i*470;d.text((35,y),f"朝向 {row['headYaw']:g}° · {row['meetingGlass']} 条视线碰到玻璃",font=font(23),fill='#d7e4eb')
    for j in range(2):
        pixels=[('#45bdb9' if v==1 and j else '#bc6865') if v else '#1d3544' for v in row['mask']]
        small=Image.new('RGB',(row['width'],row['height']));small.putdata([tuple(bytes.fromhex(c[1:])) for c in pixels])
        small=small.resize((720,405),Image.Resampling.NEAREST);im.paste(small,(35+j*770,y+45))
        d.text((50+j*770,y+55),'开口前：0% 通透' if j==0 else f"开口后：{row['clearFraction']:.1%} 通透",font=font(23),fill='#ffffff')
d.text((35,1080),'青色：通透玻璃区域；红色：玻璃前仍有结构。三块仪表及窗框遮挡按原样保留。',font=font(22),fill='#a0b8c5')
im.save(O/'windshield-native-rays.png')
im,d=base('原有三块仪表，接到雪鸮的驾驶台',900)
for i,m in enumerate(R['mounts']):
    x=35+i*505
    d.rounded_rectangle((x,145,x+475,630),radius=14,fill='#1a3542',outline='#4a687a',width=2)
    title={'instrument0':'主飞行与导航','instrument1':'船舶状态','instrument2':'货运'}[m['key']]
    d.text((x+20,170),title,font=font(28),fill='#dce9ee')
    d.text((x+20,220),m['key'],font=font(21),fill='#99b5c4')
    d.text((x+20,275),'位置 / cm',font=font(21),fill='#99b5c4')
    d.text((x+20,317),' / '.join(f'{v:g}' for v in m['position']),font=font(23),fill='#d9bd82')
    d.text((x+20,370),f"转头 {m['headYaw']:g}° 可见完整屏面",font=font(22),fill='#dde8ee')
    d.text((x+20,425),'1024 × 512 · 70 × 35 cm',font=font(23),fill='#dde8ee')
    if i==2:
        for k in range(4):
            bx=x+20+k*110;d.rectangle((bx,495,bx+98,575),outline='#73c1bf',width=2);d.text((bx+16,520),'8 U',font=font(23),fill='#ddedf2')
    else:d.text((x+20,510),'沿用现有 Slate 布局',font=font(24),fill='#73c1bf')
d.text((35,680),'原生数据验证：目的地刷新、10 Hz 航速、暂停／保存失败、装卸／等待归位。',font=font(25),fill='#d8e9f0')
d.text((35,735),'货运屏与清单均为四个真实货位；红隼仍保留原来的五格和升级条件。',font=font(24),fill='#b4ccd8')
d.text((35,820),'尚待完整客户端验收：字体、主屏下沿余量、玻璃与开口边缘的光照。',font=font(23),fill='#d9bd82')
im.save(O/'c03-instruments.png')
write(O/'index.json',[dict(path=str(p),sha256=sha(p),type='CPU evidence diagram, not gameplay screenshot') for p in sorted(O.glob('*.png'))])
