"""Summarise the packaged controller's sweep against independently measured display geometry."""
from PIL import Image, ImageDraw, ImageFont
from notch669 import game, out

root=out/'manual-clearance'
s=game.read(root/'shipping/720/phase-108.json')
receipt=game.read(root/'shipping/720/status.json')
m=s['presentationMetrics']
assert receipt['passed'] and s['passed'] and m['restored']
old=game.read(root/'mesh-sweep.json')['firstContactAlongCentrePathM']
cases={r['id']:r for r in m['cases']}
assert set(cases)==set(old['old'])
# The decision about physical reachability must use the flight predicate and the
# named hit component. A different obstruction would need to be reported separately.
decision={}
for key,r in cases.items():
    if r['firstHitIsC00'] and not r['clear'] and r['clearWithoutC00']:
        decision[key]='blocked by retained C00'
    elif not r['hit'] and r['clear'] and r['clearWithoutC00']:
        decision[key]='clear'
    else:
        decision[key]='needs attribution'
paths=game.read(root/'paths.json')
folder=out/'terminal/shipping/720'
pic=folder/'approach-far.png'
assert game.digest(pic)==game.read(folder/'originals.json')[pic.name]
game.write(root/'review.json',dict(decision=decision,cookedSweep=m['cases'],geometricSweepM=old,
    halfExtentsCm=game.read(root/'mesh-sweep.json')['hullHalfCm'],hullMinCm=m['hullMin'],hullMaxCm=m['hullMax'],
    binarySha256=receipt['sourceSHA'],scope='Instrumented Shipping world with MAIN669 cook; actual SurfaceClearance in a borrowed site context. No pilot flight.'))

sheet=Image.new('RGB',(820,288),'#1c2228')
draw=ImageDraw.Draw(sheet)
font=lambda size:ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',size)
draw.text((12,8),'C00 航路测量  |  红隼整船包络',font=font(20),fill='white')
origin=(359,0)
patch=Image.open(pic).convert('RGB').crop((359,0,497,110)).resize((276,220),Image.Resampling.NEAREST)
sheet.paste(patch,(12,44))
x,y=paths['pixel720']
colors=['#6ee8d5','#efb478']
for i,(name,label) in enumerate([('throughSky','缺口'),('adjacentRim','旁侧实岩')]):
    cx=12+(x-origin[0])*2+1; cy=44+(y+12*i)*2+1
    color=colors[i]
    draw.line((cx+3,cy,cx+22,cy),fill=color,width=1)
    draw.text((cx+24,cy-10),label,font=font(14),fill=color)
    row=55+94*i
    draw.text((304,row),label,font=font(18),fill=color)
    hit=cases[name]
    report={'blocked by retained C00':f"原查询面在 {hit['travelM']:.2f} m 处拦截",'clear':'全程通过','needs attribution':'另有命中，需要定位'}[decision[name]]
    geometry=old['visible'][name]
    visual='整船可通过' if geometry is None else f"整船在 {geometry:.2f} m 处碰到岩面"
    draw.text((304,row+27),'运行时查询  '+report,font=font(16),fill='white')
    draw.text((304,row+52),'候选显示面  '+visual,font=font(16),fill='white')
draw.text((12,265),'左图为 720p 游戏实拍的 2 倍局部。两条测线均长 1,000 m，距离从各自起点量起。',font=font(14),fill='#bdc7cf')
sheet.save(root/'contact-comparison.png')
print(decision)
