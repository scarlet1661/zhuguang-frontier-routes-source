"""Print the replaceable K-01 local port card on one sheet at actual A5 size."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

dest=Path(__file__).resolve().parents[2]/"Automation/Evidence/K01HelmClayOptions/full-cabin"
im=Image.new("RGB",(700,996),"#d7d2bb")
d=ImageDraw.Draw(im)
def font(px):return ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",px)
d.rectangle((0,0,700,140),fill="#283e42")
d.text((42,26),"启明港　离港检查",font=font(49),fill="#eee9d6")
d.text((45,98),"K-01     /     PORT OPERATIONS",font=font(20),fill="#b6c7b8")
d.text((44,171),"驾驶员检查卡",font=font(34),fill="#303c39")
for i,(zh,en) in enumerate([("舱门闭锁","HATCH"),("确认货锁","CARGO"),("脱开岸电","POWER"),
                              ("确认泊位放行","BERTH"),("检查航向","ROUTE")],1):
    y=244+116*(i-1)
    d.line((45,y-15,655,y-15),fill="#87897b",width=2)
    d.text((47,y+5),f"0{i}",font=font(32),fill="#566962")
    d.text((128,y),zh,font=font(34),fill="#2d3634")
    d.text((129,y+50),en,font=font(17),fill="#54655c")
    d.rectangle((606,y+15,630,y+39),outline="#4a5a50",width=2)
d.line((45,845,655,845),fill="#87897b",width=2)
d.text((48,887),"启明港务   ·   地勤联络",font=font(24),fill="#44534b")
dest.mkdir(exist_ok=True);im.save(dest/"port-card.png")
