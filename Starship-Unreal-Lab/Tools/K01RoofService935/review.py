import json,subprocess
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
here=Path(__file__).resolve().parent;out=here.parents[1]/'Automation/Evidence'/here.name
read=lambda p:json.loads(p.read_bytes())
src=Path(read(out/'result.json')['directory']);rev=out/'review';rev.mkdir(exist_ok=True)
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',19)
items=[(20,'01  从舷侧上梯'),(67,'02  向船尾转入踏步'),(84,'03  站稳，看向百叶'),(129,'04  到达拉扣，盖板关闭'),(149,'05  盖板向远侧翻开'),(265,'06  原路下梯')]
im=Image.new('RGB',(1080,3*336),'#172024');d=ImageDraw.Draw(im)
for j,(i,label) in enumerate(items):
 x=(j%2)*540;y=(j//2)*336
 with Image.open(src/f'walk-{i:03}.png') as pic:im.paste(pic.resize((540,304),Image.Resampling.LANCZOS),(x,y+32))
 d.text((x+10,y+3),label,font=font,fill='white')
im.save(rev/'player-route.jpg',quality=95)
grey=Image.new('RGB',(1080,350),'#172024');ink=ImageDraw.Draw(grey)
for j,(key,label) in enumerate([('transfer','梯顶斜视 · 两级过渡踏步、固定站板'),('link','百叶侧斜视 · 开盖后的铰座与连杆')]):
 with Image.open(rev/(key+'.ppm')) as p:grey.paste(p,(540*j,35))
 ink.text((j*540+9,5),label,font=font,fill='white')
grey.save(rev/'grey-views.jpg',quality=95)
movie=rev/'player-route-720p.mp4'
subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-framerate','12','-i',str(src/'walk-%03d.png'),'-frames:v','292','-an','-c:v','libx264','-preset','fast','-crf','17','-pix_fmt','yuv420p','-movflags','+faststart',str(movie)],check=True)
m=read(src/'phase-110.json')['presentationMetrics']['samples'];g=read(out/'clearances.json')
assert m[-1]['returned'] and not g['stationVsLadderContacts']
print('frames',len(m),'min gap',m[-1]['minNozzleClearanceCm'],'max per frame',max(f['strideCm'] for f in m),'return',m[-1]['feet'])
