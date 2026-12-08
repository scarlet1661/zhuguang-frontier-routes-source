"""Compact tables from native measurements, explicitly not game screenshots."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Cold466'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
from PIL import Image,ImageDraw,ImageFont

def main():
    receipt=read(E/'native-current.json');assert receipt['passed']
    report=Path(receipt['folder'])/'comparison.json';data=read(report);assert data['passed']
    rows={(r['ship'],r['response']):r for r in data['outcomes']}
    out=E/'figures';out.mkdir(exist_ok=True)
    def font(n):return ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',n)
    def base(title):
        im=Image.new('RGB',(1240,680),'#11232d');d=ImageDraw.Draw(im)
        d.text((36,22),title,font=font(31),fill='#e2edf2')
        d.text((36,74),'MAIN466 · Unreal 无图形实验数据，非游戏实拍',font=font(22),fill='#9bbac8')
        return im,d
    def table(d,head,body,widths):
        xs=[36]
        for w in widths:xs.append(xs[-1]+w)
        for row,values in enumerate([head]+body):
            y=143+row*72
            d.rectangle((36,y,1204,y+68),fill='#24404c' if row==0 else '#19333f')
            for x,text in zip(xs,values):d.text((x+14,y+20),str(text),font=font(22),fill='#e1edf2' if row==0 else '#bce1dc')
    im,d=base('现行雪鸮的冷链保障还没有超出红隼')
    body=[]
    for id,name in [('C03-current','雪鸮 · 当前'),('K01-current','红隼 · 原配置'),('K01-cold-max','红隼 · 满隔热冷链')]:
        r=rows[id,'none'];at90=next(p for p in r['timeline'] if p['seconds']==90)
        body.append([name,f"{r['capacityU']} U",f"{r['firstQualityLossSeconds']:.1f} 秒",f"{at90['quality']:.1f}%",f"{at90['bill']['net']} CR"])
    table(d,['配置','货舱','开始货损','90秒品质','90秒报价净收'],body,[330,160,220,210,230])
    d.text((36,486),'相同12U冷藏委托、4°C起温、泵故障；这里均未操作保冷或维修。',font=font(22),fill='#d4e3e9')
    d.text((36,532),'结算按现装合同公式预估，不是已到账收入，也不代表平均航次收益。',font=font(21),fill='#9bbac8')
    im.save(out/'current-cold-role.png')
    im,d=base('应急保冷已存在：自动开启本身不足以成为新船优势')
    body=[]
    for mode,label in [('none','不处理'),('backup_now','立即保冷'),('backup_after30','30秒后保冷')]:
        r=rows['C03-current',mode];a=next(p for p in r['timeline'] if p['seconds']==90);b=r['timeline'][-1]
        body.append([label,f"{a['quality']:.1f}%",f"{a['bill']['net']} CR",f"{b['quality']:.1f}%",f"{b['bill']['net']} CR"])
    table(d,['雪鸮应对','90秒品质','90秒报价净收','180秒品质','180秒报价净收'],body,[300,185,250,185,240])
    d.text((36,486),'原红隼使用相同操作，冷链结果与现行雪鸮一致。',font=font(23),fill='#d4e3e9')
    d.text((36,532),'下一步应验证双机冷却的持续保障与代价；本轮没有修改玩法。',font=font(22),fill='#9bbac8')
    im.save(out/'backup-comparison.png')
    write(out/'index.json',[dict(path=str(p),sha256=sha(p),kind='native-data CPU table, not gameplay',source=str(report),sourceSHA256=sha(report)) for p in sorted(out.glob('*.png'))])

if __name__=='__main__':main()
