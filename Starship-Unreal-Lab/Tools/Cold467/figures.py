"""Two compact evidence illustrations; explicitly not rendered gameplay."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Cold467'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
from PIL import Image,ImageDraw,ImageFont

r=read(E/'native-current.json');assert r['passed']
root=Path(r['folder']);data=read(root/'result.json');assert read(E/'validation.json')['passed']
oldroot=Path(read(L/'Automation/Evidence/Cold466/native-current.json')['folder'])
old=next(x for x in read(oldroot/'comparison.json')['outcomes'] if x['ship']=='C03-current' and x['response']=='none')
out=E/'figures';out.mkdir(exist_ok=True)
def font(n):return ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',n)
def frame(title):
    im=Image.new('RGB',(1240,650),'#14232e');d=ImageDraw.Draw(im)
    d.text((32,24),title,font=font(31),fill='#e7f0f1')
    d.text((32,76),'MAIN467 · 隔离 Unreal 无图形验证 / 数据说明图，非游戏实拍',font=font(21),fill='#a7bec9')
    return im,d
def table(d,head,body,widths):
    xs=[32]
    for width in widths:xs.append(xs[-1]+width)
    for i,row in enumerate([head]+body):
        y=138+i*72;d.rectangle((32,y,1208,y+68),fill='#2c4453' if i==0 else '#1c3543')
        for x,t in zip(xs,row):d.text((x+14,y+21),str(t),font=font(22),fill='#e1eeee' if i==0 else '#bde5dc')
im,d=frame('主冷却出故障后，备用系统接管保冷')
rows=[]
for sec in (90,180):
    a=next(x for x in old['timeline'] if x['seconds']==sec)
    b=next(x for x in data['timeline'] if x['seconds']==sec)
    rows.append([f'故障后 {sec} 秒',f"{a['quality']:.1f}%",f"{b['quality']:.1f}%",f"{b['temperatureC']:.1f} °C"])
table(d,['相同12U冷链货物','现行雪鸮品质','隔离候选品质','候选柜温'],rows,[335,285,285,255])
d.text((32,404),'无需手动抢开保冷；原90秒应急预算没有消耗。',font=font(24),fill='#e4edf0')
d.text((32,455),'主故障仍保留。若货物已经受损，降温不会恢复品质。',font=font(23),fill='#b4d0db')
d.text((32,534),'同条件局部温控实验，不代表完整航次表现；限速与造价尚未确定。',font=font(21),fill='#9db8c7')
im.save(out/'standby-comparison.png')
im,d=frame('备用保冷没有绕过原有的维修与存档流程')
table(d,['操作','备件与余额','冷却状态'],[
    ['换泵保存失败','钱、泵芯、磁盘均不变','备用冷却继续运行'],
    ['退出重进后重试','装入1枚自有泵芯，不再扣钱','主故障仍待复测'],
    ['复测完成并重进',f"余额 {data['creditsAfterPumpPurchase']} CR 保持",'主冷却恢复至4°C'],
], [340,490,345])
d.text((32,470),'HUD 已取消不存在的升温倒计时，真正超温时仍会报警。',font=font(23),fill='#d9e8ed')
d.text((32,525),'本轮仅隔离代码通过。正式工程、桌面、作者冻结包保持原样。',font=font(22),fill='#a9c3ce')
im.save(out/'repair-and-reload.png')
write(out/'index.json',[dict(path=str(p),sha256=sha(p),kind='CPU native-data illustration; not gameplay',source=str(root/'result.json'),sourceSHA256=sha(root/'result.json'),baseline=str(oldroot/'comparison.json'),baselineSHA256=sha(oldroot/'comparison.json')) for p in sorted(out.glob('*.png'))])
print('Two MAIN467 evidence illustrations created.')
