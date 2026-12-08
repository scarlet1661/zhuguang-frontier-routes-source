"""Draw the three glass faces for the docked, ground-power-on lighting sample."""
from pathlib import Path
from math import sin, cos, pi
from PIL import Image, ImageDraw, ImageFont

root = Path(__file__).resolve().parents[2] / "Automation/Evidence/K01HelmClayOptions/flightdeck"
root.mkdir(exist_ok=True)
white, dim, aqua, green, gold = "#d3e2de", "#708e94", "#82dde5", "#8edea4", "#dab279"
small, normal, large = [ImageFont.truetype("C:/Windows/Fonts/consola.ttf", s) for s in (20,27,46)]

def display(kind):
    w,h = (1280,580) if kind=="attitude" else (960,510)
    im=Image.new("RGB",(w,h),"#0a151a")
    d=ImageDraw.Draw(im)
    def line(points,color=dim,width=2): d.line(points,fill=color,width=width)
    def label(x,y,string,color=white,font=small): d.text((x,y),string,fill=color,font=font)
    title={"attitude":"FLIGHT  /  ATTITUDE","systems":"ELECTRICAL  /  GROUND","nav":"NAVIGATION  /  LOCAL"}[kind]
    label(25,13,title,aqua,normal); label(w-164,18,"K-01   GND",green)
    line((24,53,w-24,53));line((24,h-54,w-24,h-54))
    label(25,h-40,"QIMING    |    BERTH  01",dim);label(w-192,h-40,"EXT POWER",green)
    if kind=="attitude":
        cx,cy=w//2,288
        d.rounded_rectangle((367,86,913,478),14,fill="#243b49")
        d.rectangle((367,cy,913,476),fill="#443c30");line((367,cy,913,cy),white,3)
        for i in range(-3,4):
            if not i:continue
            y=cy-i*42
            for s in (-1,1):line((cx+s*18,y,cx+s*(74 if i%2==0 else 44),y),white,3)
            label(cx+87,y-10,str(i*5),white)
        line([(cx-126,cy-1),(cx-32,cy-1),(cx-32,cy+13)],gold,5)
        line([(cx+32,cy+13),(cx+32,cy-1),(cx+126,cy-1)],gold,5)
        d.ellipse((cx-4,cy-4,cx+4,cy+4),outline=gold,width=2)
        for i in range(-5,6):
            a=i*pi/24
            line((cx+196*sin(a),cy-181*cos(a),cx+206*sin(a),cy-191*cos(a)),white,3)
        for x,title,value,unit in [(60,"REL SPEED","000","m/s"),(980,"BERTH DATUM","0.0","m")]:
            label(x,103,title,dim); label(x,163,value,green,large);label(x+118,184,unit,dim)
            for k in range(8):line((x,250+18*k,x+(54 if k%2==0 else 26),250+18*k),dim)
        label(525,486,"HDG    090",aqua,normal)
    elif kind=="systems":
        for i,(s,val,n) in enumerate([("BUS A","28.2 V",.77),("BUS B","28.1 V",.76),("CABIN","101 kPa",.81),("VENT","34 %",.34)]):
            y=100+79*i;label(39,y,s,dim,normal);label(690,y,val,green,normal)
            d.rectangle((247,y+8,624,y+20),fill="#253137")
            d.rectangle((247,y+8,247+int(377*n),y+20),fill="#72978c")
            for k in (1,2,3):line((247+k*94,y+6,247+k*94,y+23),"#0b191e",3)
    else:
        for radius in (65,120,175): d.ellipse((338-radius,253-radius,338+radius,253+radius),outline="#345052",width=2)
        line((105,253,562,253),"#293e40");line((338,76,338,433),"#293e40")
        route=[(208,367),(338,253),(420,220),(481,151)]
        line(route,aqua,3)
        for x,y in route:
            d.ellipse((x-6,y-6,x+6,y+6),fill="#10191c",outline=aqua,width=3)
        label(578,121,"ORIGIN",dim);label(578,153,"QIMING",white,normal)
        label(578,236,"DEST",dim);label(578,268,"SHIJI",white,normal)
        label(578,366,"STANDBY",gold)
    im.save(root/(kind+".png"))

for role in ("attitude","systems","nav"): display(role)
