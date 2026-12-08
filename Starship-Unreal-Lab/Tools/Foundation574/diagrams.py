"""Lightweight engineering sketches, explicitly not game captures or final geometry."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

L=Path(__file__).resolve().parents[2]
E=L/'Automation/Evidence/Foundation574'
FONT=Path('C:/Windows/Fonts/msyh.ttc')
assert FONT.is_file()
def f(n):return ImageFont.truetype(str(FONT),n)
BG='#101c26'; INK='#eef3ed'; MUTED='#9aaebb'; ROCK='#66766f'; EDGE='#adbbb1'; PAD='#c9a66d'; CLEAR='#44c3cf'

def sheet(title,subtitle):
    im=Image.new('RGB',(1400,900),BG);d=ImageDraw.Draw(im)
    d.text((46,28),title,font=f(32),fill=INK)
    d.text((46,78),subtitle,font=f(19),fill=MUTED)
    d.text((46,856),'MAIN574 · 布局示意，非游戏实拍；母岩轮廓为提案，原有平台和保护区尺寸取自工程。',font=f(18),fill=MUTED)
    return im,d

def section():
    im,d=sheet('改造方向：让基地落在母岩上','剖面关系（沿 Y 轴看）｜主改体量与连接，不靠添加碎石或细梁掩盖悬浮')
    def p(y,z):return (int(500+y*1.8),int(340-z*1.8))
    poly=[(-225,-120),(-208,-65),(-180,-20),(-150,-5),(-139,-4.25),(-60,-4.25),(-47,-5.5),
          (47,-5.5),(60,-4.25),(139,-4.25),(155,25),(178,70),(210,82),(248,48),(290,40),(315,-22),
          (300,-94),(248,-181),(170,-232),(90,-250),(5,-226),(-65,-242),(-145,-209),(-205,-168)]
    d.polygon([p(*v) for v in poly],fill=ROCK);d.line([p(*v) for v in poly+[poly[0]]],fill=EDGE,width=3)
    for vertices in [[(-208,-65),(-128,-95),(-60,-132),(18,-142)],[(315,-22),(241,-61),(176,-116),(90,-146)],
                     [(170,-232),(157,-186),(90,-146),(17,-142),(-65,-242)],[(178,70),(191,18),(150,-18),(112,-78)]]:
        d.line([p(*v) for v in vertices],fill='#445a52',width=4)
    a,b=p(-45,35),p(45,-5);d.rectangle((*a,*b),outline=CLEAR,width=2)
    # Current south/north decks and the separately spawned central pad.
    for ya,yb,z in [(-139,-60,-2.05),(60,139,-2.05),(-60,60,-1.65)]:
        d.line([p(ya,z),p(yb,z)],fill=PAD,width=6)
    for y in [-55,55]: d.line([p(y,-2.15),p(y,-5.5)],fill=PAD,width=5)
    # Silhouette-only installed equipment: schematic, not measured mesh.
    for y,w,h in [(-105,25,30),(75,15,30),(115,20,28)]:
        a,b=p(y-w/2,h),p(y+w/2,-2.05);d.rectangle((*a,*b),outline=PAD,width=3)
    d.text((68,146),'南侧储运台',font=f(23),fill=PAD);d.line([(187,180),p(-110,31)],fill=PAD,width=2)
    d.text((401,132),'中央泊位保留',font=f(23),fill=PAD);d.line([(483,170),p(0,1)],fill=PAD,width=2)
    d.text((698,145),'北侧采掘与装载',font=f(23),fill=PAD);d.line([(761,180),p(108,30)],fill=PAD,width=2)
    d.text((399,235),'飞行净空',font=f(19),fill=CLEAR)
    d.text((320,522),'有厚度的连续母岩',font=f(30),fill=INK)
    d.text((320,570),'切削台地 + 可见落点 + 不规则岩壳',font=f(22),fill=INK)
    d.text((1080,280),'保留',font=f(23),fill=PAD)
    for i,t in enumerate(['泊位高度','装卸位置','进近航路','设备用途']):d.text((1080,325+36*i),t,font=f(20),fill=INK)
    d.text((1080,510),'本轮新增',font=f(23),fill=EDGE)
    for i,t in enumerate(['完整母岩','人工切面','必要短基座']):d.text((1080,555+36*i),t,font=f(20),fill=INK)
    im.save(E/'foundation-section.png')

def plan():
    im,d=sheet('先固定功能，再塑造母岩','俯视关系｜实际从 +X 侧进近；母岩主体在航路下方，设备与可行走面保持')
    def p(x,y):return (int(660+x*1.05),int(510-y*1.05))
    poly=[(-298,25),(-280,-100),(-195,-202),(-70,-218),(90,-195),(215,-165),(288,-70),(300,45),
          (258,175),(175,294),(40,325),(-105,299),(-225,234),(-284,120)]
    d.polygon([p(*v) for v in poly],fill=ROCK);d.line([p(*v) for v in poly+[poly[0]]],fill=EDGE,width=3)
    def box(bounds,col,width=3):
        x0,y0,x1,y1=bounds;d.rectangle((*p(x0,y1),*p(x1,y0)),outline=col,width=width)
    box((-500,-45,500,45),CLEAR,2)
    box((-70,-60,70,60),PAD,4)
    box((-137,-139,115,-60),PAD)
    box((-102,60,139,139),PAD)
    # Existing parent outcrop bounds, not author-proposed new masses.
    box((-109,141,126,286),'#82988b',2)
    d.text((535,220),'现有采掘岩面 / 露头',font=f(21),fill=INK)
    d.text((563,366),'北侧作业台',font=f(19),fill=INK)
    d.text((602,494),'泊位',font=f(21),fill=PAD)
    d.text((547,602),'南侧储运台',font=f(19),fill=INK)
    d.line([p(495,0),p(315,0)],fill=CLEAR,width=6)
    x,y=p(315,0);d.polygon([(x,y),(x+20,y-11),(x+20,y+11)],fill=CLEAR)
    d.text((1010,427),'真实进近侧 +X',font=f(21),fill=CLEAR)
    d.text((72,180),'底下由一块母岩承接',font=f(24),fill=INK)
    d.text((72,223),'不是在平台旁再摆几块石头',font=f(18),fill=MUTED)
    d.line([(303,257),p(-225,180)],fill=EDGE,width=2)
    d.text((1020,653),'蓝框：原进近保护区',font=f(19),fill=CLEAR)
    d.text((1020,690),'金框：保留的功能面',font=f(19),fill=PAD)
    d.text((1020,727),'灰绿：母岩提案轮廓',font=f(19),fill=EDGE)
    im.save(E/'foundation-plan.png')

if __name__=='__main__':
    section();plan();print('2 design sketches written; no renders or gameplay changes.')
