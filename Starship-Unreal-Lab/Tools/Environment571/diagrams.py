"""Two engineering diagrams from the source pack, not gameplay screenshots."""
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

L=Path(__file__).resolve().parents[2]
E=L/'Automation/Evidence/Environment571'
FONT=Path('C:/Windows/Fonts/msyh.ttc')


def font(n): return ImageFont.truetype(str(FONT),n)
def text(d,xy,s,n=21,c='#d9e4ef'):d.text(xy,s,font=font(n),fill=c)
def canvas(title,subtitle):
    im=Image.new('RGB',(1440,860),'#101921');d=ImageDraw.Draw(im)
    text(d,(44,28),title,32);text(d,(44,82),subtitle,20,'#9cb1c0')
    return im,d


def main():
    pieces=json.loads((E/'existing-scene.json').read_bytes())['pieces']
    im,d=canvas('MAIN571 · 采掘区现状俯视','工程布置图｜按现装包围盒绘制，不是游戏实拍，也不证明网格接触')
    def pos(x,y):return (72+(x+500)*1.05,760-(y+220)*1.05)
    def box(bounds,fill,line):
        lo,hi=bounds;a=pos(lo[0]/100,hi[1]/100);b=pos(hi[0]/100,lo[1]/100)
        d.rectangle([a,b],fill=fill,outline=line,width=2)
    for x in range(-500,501,100):
        a=pos(x,-220);b=pos(x,360);d.line([a,b],fill='#24333e');text(d,(a[0]-15,a[1]+6),str(x),15,'#7d929f')
    for y in range(-200,361,100):
        a=pos(-500,y);b=pos(500,y);d.line([a,b],fill='#24333e');text(d,(25,a[1]-10),str(y),15,'#7d929f')
    for p in pieces:
        name=p['asset'].rsplit('/',1)[-1]
        if 'ApproachBuoy' in name:color,edge='#69b8ba','#81e0de'
        elif 'Rock' in name or 'Boulder' in name:color,edge='#455763','#91a6b0'
        elif 'Deck' in name:color,edge='#6a5f3a','#e6c374'
        else:color,edge='#345558','#64a5ad'
        box(p['boundsUeCm'],color,edge)
    # Original approach protection overlaid as outline only.
    box([[-50000,-4500,-500],[50000,4500,3500]],None,'#eeae58')
    box([[-7000,-6000,-185],[7000,6000,3500]],None,'#f9d492')
    y=pos(0,0)[1];d.line([(1100,y),(670,y)],fill='#edc885',width=4)
    d.polygon([(670,y),(688,y-8),(688,y+8)],fill='#edc885')
    text(d,(830,y-40),'实际进近来自 +X',21,'#edc885')
    old=pos(-260,-26);d.ellipse((old[0]-6,old[1]-6,old[0]+6,old[1]+6),fill='#ef8292')
    text(d,(145,y+48),'旧材质对照机位（−X侧）',20,'#ef8292')
    text(d,(1125,153),'主要范围',23)
    text(d,(1125,205),'灰：原岩体',20,'#a9bdc8')
    text(d,(1125,244),'黄：两块平台',20,'#e6c374')
    text(d,(1125,283),'青：设备 / 航标',20,'#81c8cf')
    text(d,(1125,322),'框：现有保护区',20,'#edc885')
    text(d,(1125,390),'原件位置保持',22)
    text(d,(1125,433),'连接点待逐面测量',18)
    text(d,(1125,474),'横纵轴单位：米',18)
    text(d,(48,820),'只显示近区；50 km进近门在右侧图外。中远景岩群目前尚未制作。',20,'#9cb1c0')
    im.save(E/'existing-layout.png')

    im,d=canvas('MAIN571 · 周边环境的制作顺序','制作范围示意｜先审整体布局，新增岩体位置尚未确定')
    rows=[(160,'近景 · 作业区','设施、平台与母岩的关系','核对真实接点；保留原件和通行范围','#d8b26a'),
          (335,'中景 · 400 m–2 km','疏密不同、尺度有变化的岩群','让进近有参照，保持通向基地的开口','#79b8ae'),
          (510,'远景 · 2–12 km','更远的岩群与真实星系方向','建立纵深；不把远处行星任意放大','#879cc5')]
    for y,title,benefit,note,c in rows:
        d.rounded_rectangle((50,y,1390,y+138),radius=14,fill='#1a2833',outline=c,width=2)
        d.rectangle((50,y+14,58,y+124),fill=c)
        text(d,(85,y+18),title,27,c);text(d,(545,y+20),benefit,26)
        text(d,(545,y+76),note,21,'#a9bdc9')
    text(d,(65,700),'航路保护',25,'#edc885')
    text(d,(260,706),'正 X 方向的真实进近走廊贯穿各层；新增游离岩体须避开，不用无碰撞掩盖冲突。',21)
    text(d,(65,765),'本轮产物',25,'#c5dfec')
    text(d,(260,771),'来源与坐标包、净空约束、Claude布局契约。尚无新场景、实拍或桌面更新。',21)
    im.save(E/'layer-plan.png')
    print('Created two source-based diagrams; no source images or game assets edited.')


if __name__=='__main__':main()
