"""Two evidence figures from accepted native receipts, not gameplay screenshots."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];E=LAB/'Automation/Evidence/Vessel459'
sys.path.insert(0,str(LAB/'Tools'))
from Session370.capture import read,write,sha
from PIL import Image,ImageDraw,ImageFont
run=read(E/'native-current.json');assert run['passed']
n=Path(run['folder']);before=read(n/'before.json');snow=read(n/'snowowl.json');back=read(n/'final.json')
assert read(n/'journey-run.json')['passed'] and read(n/'reopen-run.json')['passed']
O=E/'figures';O.mkdir(exist_ok=True)
def font(size):return ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',size)
def base(title):
    im=Image.new('RGB',(1400,820),'#101c27');d=ImageDraw.Draw(im)
    d.text((45,30),title,font=font(30),fill='#e2edf4')
    d.text((45,85),'MAIN459 · Unreal 无图形运行记录 · CPU 数据图，非游戏实拍',font=font(21),fill='#93b5c7')
    return im,d
im,d=base('换船后，装备、备件和损伤各归其船')
old=snow['economy']['fleet']['ships']['legacy-kestrel-0001']
cards=[('红隼 K-01 · 停在启明港',old['supplies'],old['condition']['ship_drive'],28,'模块货架 Mk.1'),
       ('雪鸮 C-03 · 当前船舶',snow['economy'],snow['ship_drive'],32,'未继承红隼升级')]
for i,(name,supplies,drive,capacity,upgrade) in enumerate(cards):
    x=45+i*675
    d.rounded_rectangle((x,155,x+635,650),radius=15,fill='#1a303d',outline='#466577',width=2)
    d.text((x+25,180),name,font=font(26),fill='#e2edf4')
    rows=[('空舱容量',f'{capacity} U'),('配置',upgrade),('抢修包',f"{supplies['repair_kits']} 件"),
          ('泵芯',f"{supplies['pump_cores']} 件"),('右推进可用度',f"{drive['starboard_drive']['capacity']:.0%}")]
    for j,(label,value) in enumerate(rows):
        y=260+j*69;d.text((x+25,y),label,font=font(22),fill='#a6bfcc');d.text((x+245,y),value,font=font(24),fill='#dfbd7c')
d.text((45,690),f"换船前后余额均为 {before['credits']} CR；原船右推进仍为 67%，不会借换船修好。",font=font(23),fill='#c7dce7')
d.text((45,745),'32 U 为灰模四货位的候选容量。尚未开放实际选船、登船与画面验收。',font=font(21),fill='#91adbf')
im.save(O/'ship-ownership.png')
im,d=base('保存失败可以重试；退出重进后仍是同一艘船')
steps=[('写盘失败','保持红隼',f"{before['credits']} CR · 钱、备件、损伤不变"),
       ('原报价重试','切换雪鸮','成功一次；重复确认不再写入'),
       ('补给后换回','恢复红隼',f"{back['credits']} CR · 原升级与损伤恢复"),
       ('新进程重开','状态完整恢复','随后用雪鸮完成一趟委托，再换回红隼')]
for j,(title,state,note) in enumerate(steps):
    y=160+j*135
    d.rounded_rectangle((45,y,1355,y+110),radius=12,fill='#1a303d',outline='#426071',width=2)
    d.text((70,y+20),title,font=font(24),fill='#d9b577');d.text((330,y+20),state,font=font(24),fill='#79d1d8')
    d.text((330,y+61),note,font=font(21),fill='#c4d8e3')
d.text((45,745),'全部使用独立测试档。旧格式原文件保留；个人存档、正式工程和桌面版未改。',font=font(21),fill='#91adbf')
im.save(O/'save-recovery.png')
write(O/'index.json',[dict(path=str(p),sha256=sha(p),type='CPU diagram from native state receipts, not gameplay') for p in sorted(O.glob('*.png'))])
