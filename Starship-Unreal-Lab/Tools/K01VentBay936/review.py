"""Publish selected native frames and a separate cutaway of the hidden keeper."""
from pathlib import Path
import json, sys, math
from PIL import Image,ImageDraw,ImageFont
here=Path(__file__).resolve().parent
out=here.parents[1]/'Automation/Evidence'/here.name
review=out/'review';f=out/'shipping/720'
read=lambda p:json.loads(p.read_bytes())
play=read(out/'playable.json')
frames=read(f/'capture_summary.json')
assert frames['binarySha256']==play['binarySha256'] and frames['bundleManifestSha256']==play['bundleSha256']
assert frames['binarySha256']==read(out/'shipping/1080/capture_summary.json')['binarySha256']
phase=read(f/'phase-110.json');s=phase['presentationMetrics']['samples']
by={int(r['file'][5:8]):r for r in s}
imgs=[];duration=[]
for i,t in zip(sorted(by),sorted(by)[1:]+[176]):
    img=Image.open(f/by[i]['file']).convert('RGB').resize((960,540),Image.Resampling.LANCZOS)
    imgs.append(img)
    duration.append(round((t-i)/12*1250) + (400 if i==137 else 600 if i==149 else 0))
imgs[0].save(review/'player-sequence.webp',save_all=True,append_images=imgs[1:],duration=duration,loop=0,quality=86,method=4)
canv=Image.new('RGB',(1100,390),(45,48,50));draw=ImageDraw.Draw(canv);font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',22)
for j,(name,label) in enumerate([('seated','关盖 · 锁舌扣在横销下方'),('released','提拉扣 · 锁舌退出，盖板才抬起')]):
    canv.paste(Image.open(review/(name+'.png')).convert('RGB'),(j*550,50))
    draw.text((j*550+20,12),label,font=font,fill=(230,230,222))
canv.save(review/'keeper-cutaway.png')
sweep=read(out/'sweep.json');assert len(sweep['samples'])==61
r={'isolatedPlayable':play['launcher'],'binary':play['binarySha256'],'bundle':play['bundleSha256'],'desktopInstalled':False,
   'actualShipping':phase['actualPackagedClient'],'camera':{k:by[137][k] for k in ('camera','feet','rotation','fov','exposure')},
   'halfFrame':137,'openFrame':149,'parkedAgainFrame':169,'coverOpenDegrees':78,
   'gripDegrees':50,'dogTravelCm':sweep['releaseDisplacementCm'],'strokeCm':by[137]['pinToPinCm']-by[149]['pinToPinCm'],
   'bladeDegrees':by[149]['louvreDegrees'],'largestRodPinErrorCm':max(x['rodPinErrorCm'] for x in s),
   'largestRodAxisErrorCm':max(x['rodAxisErrorCm'] for x in s),'sweepSamples':61,'resolutions':['1280x720','1920x1080']}
(review/'result.json').write_text(json.dumps(r,ensure_ascii=False,indent=2),'utf8')
print(json.dumps(r,ensure_ascii=False,indent=2))

