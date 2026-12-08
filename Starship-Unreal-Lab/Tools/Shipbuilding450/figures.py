"""Two evidence diagrams, not game screenshots or a proposed player UI."""
import sys
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];E=LAB/'Automation/Evidence/Shipbuilding450'
sys.path.insert(0,str(LAB/'Tools'))
from Session370.capture import read,write,sha
run=read(E/'native-current.json');assert run['passed'];folder=Path(run['folder'])
OUT=E/'figures';OUT.mkdir(exist_ok=True)
def font(n):return ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',n)
def base(title):
 im=Image.new('RGB',(1440,800),'#101d26');d=ImageDraw.Draw(im)
 d.text((48,28),title,font=font(33),fill='#f0f6f3')
 d.text((48,85),'MAIN450 · 原生测试数据图；非游戏实拍，建造参数尚未定价',font=font(21),fill='#a8bbc9')
 return im,d
im,d=base('分批备料，让现有货船承担新船的建造供应')
batches=read(folder/'batches.json')['steps']
for j,r in enumerate(batches):
 x=48+j*455
 d.rounded_rectangle((x,160,x+420,337),12,fill='#263f4b',outline='#77b8bb',width=2)
 d.text((x+22,182),f"第 {j+1} 批交件  {r['units']} U",font=font(27),fill='#eff3eb')
 d.text((x+22,234),f"船厂累计  {r['totalSupplied']} / 40 U",font=font(29),fill='#c3e7cf')
 d.text((x+22,292),f"材料成本  {r['materialCost']} CR",font=font(20),fill='#b5c9d5')
voyages=read(folder/'voyages.json')['arrivals']
d.text((48,385),'开工后按实际异港到站推进；在港等待、暂停、读档不加速。',font=font(25),fill='#e0e8e5')
names={'relay':'远望站','haven':'启明港','meadow':'麦穗站'}
for j,r in enumerate(voyages):
 x=48+j*340;d.rounded_rectangle((x,451,x+314,588),10,fill='#1c4c4c')
 d.text((x+18,468),names[r['port']],font=font(27),fill='#ecf5e9')
 d.text((x+18,522),f"剩余 {r['remaining']} 段航程",font=font(24),fill='#a6daca')
d.text((48,636),'完工领取：登记一艘停放在启明港的雪鸮；原红隼仍为当前船。',font=font(25),fill='#e0e8e5')
d.text((48,685),'实体装配、登船、装卸与换船尚未完成，因此本轮不更新桌面。',font=font(22),fill='#b5c9d5')
d.text((48,754),'证据：batches.json / voyages.json / owned.json',font=font(17),fill='#7f98a5')
im.save(OUT/'construction-flow.png')
im,d=base('成本随材料与飞船转移，保存失败不扣钱货')
a=read(folder/'accounting.json')
stages=[('首批入库','deposited'),('材料凑齐','supplied'),('建造完工','ready'),('领船后','owned')]
for j,(label,key) in enumerate(stages):
 x=48+j*340;r=a[key]
 d.rounded_rectangle((x,166,x+314,440),12,fill='#263f4b',outline='#77b8bb',width=2)
 d.text((x+18,184),label,font=font(27),fill='#eff3eb')
 for k,(caption,value) in enumerate([('余额',r['credits']),('船厂成本',r['shipbuildingCost']),('新船成本',r['ownedShipCost'])]):
  d.text((x+18,242+k*58),caption,font=font(19),fill='#b5c9d5')
  d.text((x+130,238+k*58),f"{int(value):,} CR",font=font(24),fill='#c3e7cf')
d.text((48,494),'开工前可分批取回材料，连同其分摊成本回到货舱。',font=font(26),fill='#e0e8e5')
d.text((48,551),'交件、取回、开工与领船拒写：原状态保留，重试只提交一次。',font=font(25),fill='#e0e8e5')
d.text((48,608),'领船不再收费，也不把建造投入计作售货利润。',font=font(25),fill='#e0e8e5')
d.text((48,673),'跨进程重进保留唯一船只归属；旧船装备与船员不会复制。',font=font(22),fill='#b5c9d5')
d.text((48,754),'证据：accounting.json / journey.json / reopen.json',font=font(17),fill='#7f98a5')
im.save(OUT/'construction-costs.png')
write(E/'figures.json',dict(type='CPU native data diagrams, not game screenshots',images=[dict(path=str(p),sha256=sha(p)) for p in sorted(OUT.glob('*.png'))]))
print(OUT)
