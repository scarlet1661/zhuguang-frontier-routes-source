"""Publish the before/after and multi-angle sheets from the installed revision."""
from pathlib import Path
import hashlib
import json
import os
import sys
from PIL import Image,ImageDraw,ImageFont

LAB=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(LAB/'Tools'))
from Workflow.shared_markdown import insert_before

OUT=LAB/'Automation/Evidence/LockerDrawer744'
N=OUT/'normal'
VIEWS=OUT/'review'
VIEWS.mkdir(exist_ok=True)

def read(p): return json.loads(p.read_bytes())
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def link(doc,p,label): return f'[{label}](<{os.path.relpath(p,doc.parent).replace(os.sep,"/")}>)'

def pair(panels,dest):
    font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',23)
    with Image.open(panels[0][1]) as im: w,h=im.size
    plate=Image.new('RGB',(2*w,h+54),(27,31,34))
    draw=ImageDraw.Draw(plate)
    for i,(label,src) in enumerate(panels):
        with Image.open(src) as im:
            assert im.size==(w,h)
            plate.paste(im.convert('RGB'),(i*w,54))
        draw.text((i*w+18,10),label,font=font,fill=(236,238,237))
    plate.save(dest)

installed=read(OUT/'desktop-installation.json')
assert installed['version']==744 and read(N/'acceptance-verified.json')['passed']
old=OUT.parent/'LockerShelf743/shipping/before/720'
now=N/'shipping/720'
before,after=read(old/'captures.json'),read(now/'captures.json')
assert before['samples'][0]['cameraLocal']==after['samples'][0]['cameraLocal']
assert before['samples'][0]['targetLocal']==after['samples'][0]['targetLocal']
assert digest(old/'rack-stock.png')==before['images']['rack-stock.png']
assert digest(now/'locker-closed.png')==after['images']['locker-closed.png']
pair([('MAIN742　原备件托座',old/'rack-stock.png'),('MAIN744　抽屉收回，泵芯在位',now/'locker-closed.png')],
     VIEWS/'same-view-before-after-720.png')
pair([('前侧斜视　抽屉已拉开',OUT/'grey/01-open-front.png'),('后侧斜视　固定接液盘与后壁出口',OUT/'grey/02-open-rear.png')],
     VIEWS/'drawer-grey-two-views.png')
title='## MAIN744 · 红隼 C-02 一体接液盘抽屉已更新桌面'
body='打开红隼中舱备件柜，屏面和 C-02 托座向通道滑出 26.5 cm，中轨移动半程，柜内接液盘与后排液接头固定。合上终端界面可以低头查看，离开柜前后抽屉收回。720p、1080p 普通客户端各用独立档验证了开柜、领芯和收回，每趟领件流水一笔。故障应急照明下右侧托座较暗。桌面快捷方式已指向 MAIN744，沿用原存档入口，保留 MAIN742 程序回退。'
marker='## MAIN743 · 红隼中舱备件柜 B 版嵌入式领件台（隔离）'
for doc in (LAB/'Docs/ArtRequests.md',LAB.parent/'Starship-Interior/docs/并行开发.md'):
    links=' · '.join(link(doc,path,label) for path,label in [
        (VIEWS/'same-view-before-after-720.png','旧版与新版同机位'),
        (N/'shipping/1080/locker-open-stock.png','拉出实拍'),
        (N/'shipping/1080/locker-open-issued.png','领件后实拍'),
        (VIEWS/'drawer-grey-two-views.png','双视角灰模'),
        (OUT/'desktop-installation.json','桌面回执')])
    insert_before(doc,marker,title+'\n\n'+body+'\n\n'+links,identity=title)
