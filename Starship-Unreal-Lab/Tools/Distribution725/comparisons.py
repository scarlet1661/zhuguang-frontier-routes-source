from pathlib import Path
import json, hashlib
from PIL import Image,ImageDraw,ImageFont,ImageChops
here=Path(__file__).resolve().parent
lab=here.parents[1]
out=lab/'Automation/Evidence/Distribution725'
reviewed=out/'84015800ce49'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,data):p.write_text(json.dumps(data,ensure_ascii=False,indent=2),'utf8')
rows=[]
for h in (720,1080):
    for s,title in [('aisle','货舱通道'),('service','维修位')]:
        folder=reviewed/str(h)
        paths=[folder/(s+'-'+v+'.png') for v in ('stock','new')]
        imgs=[Image.open(p).convert('RGB') for p in paths]
        width,height=imgs[0].size
        board=Image.new('RGB',(width,2*(height+42)),(26,32,35))
        d=ImageDraw.Draw(board)
        for i,im in enumerate(imgs):
            top=i*(height+42)
            d.text((14,top+4),title+' · '+('改前' if i==0 else '整柜样件')+f'   {h}p  |  Shipping',font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',22),fill='white')
            board.paste(im,(0,top+42))
        board.save(out/(s+'-'+str(h)+'-pair.png'))
        rows.append(dict(height=h,state=s,before=str(paths[0]),after=str(paths[1]),sha256=[sha(p) for p in paths]))
write(out/'comparisons.json',rows)
family=lab.parent/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1'
pack=family/'candidate-p29-cargo-door-aft-edge'
manifest=pack/'SHA256SUMS.txt'
checked=[]
for line in manifest.read_text('utf-8-sig').splitlines():
    wanted,rel=line.split(maxsplit=1)
    f=pack/rel.lstrip('*')
    assert f.resolve().is_relative_to(pack.resolve()) and sha(f)==wanted,rel
    checked.append(rel)
assert sha(manifest)=='166ba69d1d929416b235ed021a321c9230e841c384df8beaa43fd7928a6ad7f4'
changed={}
for s in ('capture','t1','closed'):
    a,b=[Image.open(pack/'views'/f'C03P29_cpu_{s}_{v}.png').convert('RGB') for v in ('before','after')]
    delta=ImageChops.difference(a,b)
    r,g,b=delta.split()
    changed[s]=sum(ImageChops.lighter(r,ImageChops.lighter(g,b)).histogram()[25:])
assert changed=={'capture':106,'t1':134,'closed':0},changed
write(out/'p29-review.json',dict(package=str(pack),manifest=sha(manifest),payload=len(checked),over24=changed,source='CPU author renders; independently recounted',
 decision='Archive. At normal loading distance a thin edge is visible but the corner closure and hinge assembly cannot be distinguished. No install or rework.'))
