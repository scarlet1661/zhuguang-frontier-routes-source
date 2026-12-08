"""Two observations from the completed native voyage, not gameplay screenshots."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Cold468'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
from PIL import Image,ImageDraw,ImageFont
r=read(E/'native-current.json');root=Path(r['folder']);data=read(root/'journey.json')
assert r['passed'] and data['passed']
out=E/'figures';out.mkdir(exist_ok=True)
def font(n):return ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',n)
def frame(title):
    im=Image.new('RGB',(1240,650),'#14232e');d=ImageDraw.Draw(im)
    d.text((32,24),title,font=font(31),fill='#e7f0f1')
    d.text((32,76),'MAIN468 · Unreal 无图形完整航次 / CPU数据说明，非游戏实拍',font=font(21),fill='#a7bec9')
    return im,d
def table(d,head,body,widths):
    xs=[32]
    for w in widths:xs.append(xs[-1]+w)
    for i,row in enumerate([head]+body):
        y=138+i*72;d.rectangle((32,y,1208,y+68),fill='#2c4453' if i==0 else '#1c3543')
        for x,t in zip(xs,row):d.text((x+14,y+21),str(t),font=font(22),fill='#e1eeee' if i==0 else '#bde5dc')
a,b=data['outcomes']
im,d=frame('同一趟12U冷链运输：短途收入没有拉开差距')
table(d,['船型','最高柜温','交付品质','实收'],[
    ['雪鸮 · 隔离备用冷却',f"{a['peakTemperatureC']:.1f} °C",f"{a['arrivalQuality']}%",f"{a['settledNet']:,} CR"],
    ['红隼 · 满隔热冷链',f"{b['peakTemperatureC']:.1f} °C",f"{b['arrivalQuality']}%",f"{b['settledNet']:,} CR"],
],[430,240,220,270])
d.text((32,405),f"启明港 → 远望站：{a['navigationSeconds']:.2f}秒，其中量子巡航{a['quantumSeconds']:.2f}秒。",font=font(24),fill='#e4edf0')
d.text((32,454),'两船均自然到港、结算一次、卸货并退出重进；没有玩家维修。',font=font(23),fill='#bdd6df')
d.text((32,530),'这条短途不能证明雪鸮更赚钱；不据此冻结造价或限速数值。',font=font(22),fill='#eac48b')
im.save(out/'voyage-settlement.png')
im,d=frame('发现现有缺口：未修冷却故障会被下一单清除')
assert a['repairAtArrival'] and a['faultStillPresent'] and not a['postSettlementRepairAvailable'] and a['nextOrdersOpened'] and not a['faultAfterNextOrders']
table(d,['实际操作','当前程序表现'],[
    ['到港、尚未交付','故障仍在，可以维修'],
    ['交付、卸货、退出重进','故障仍在，但维修入口关闭'],
    ['查看新订单','航次重置，未修故障被清除'],
],[430,745])
d.text((32,470),'备用保冷只应保住货，不应等于自动修好设备。',font=font(24),fill='#eac48b')
d.text((32,530),'缺口已记录；本轮未改正式玩法、存档格式或桌面版本。',font=font(22),fill='#a9c3ce')
im.save(out/'fault-lifecycle.png')
write(out/'index.json',[dict(path=str(p),sha256=sha(p),kind='CPU native-data illustration; not gameplay',source=str(root/'journey.json'),sourceSHA256=sha(root/'journey.json')) for p in sorted(out.glob('*.png'))])
print('Two MAIN468 native-data illustrations generated.')
