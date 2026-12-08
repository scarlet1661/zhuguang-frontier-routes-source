"""Registered viewport comparison, native-size detail strips and a film made only from client frames."""
from pathlib import Path
import json,subprocess
from PIL import Image,ImageFont,ImageDraw
here=Path(__file__).resolve().parent
root=here.parents[1]/'Automation/Evidence';out=root/here.name;prior=root/'K01VentBead939';dest=out/'review'
dest.mkdir(exist_ok=True)
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',20)
def read(p):return json.loads(p.read_bytes())
def frame(owner,h,t):return Image.open(owner/'shipping'/str(h)/f'walk-{t:03}.png').convert('RGB')
def grid(rows,name):
    w,h=rows[0][0][1].size
    img=Image.new('RGB',((w+4)*len(rows[0])-4,(h+40)*len(rows)),(26,33,35))
    d=ImageDraw.Draw(img)
    for i,row in enumerate(rows):
        for j,(label,p) in enumerate(row):
            assert p.size==(w,h)
            x=(w+4)*j;y=(h+40)*i
            d.text((x+11,y+5),label,font=font,fill='#eeeae2');img.paste(p,(x,y+40))
    img.save(dest/name)
def pairbox(p):
    return p.crop((350,180,1510,1052)).resize((720,541),Image.Resampling.LANCZOS)
grid([[('MAIN939 · 改前',pairbox(frame(prior,1080,149))),('MAIN940 · 改后',pairbox(frame(out,1080,149)))]],'open-pair.jpg')
grid([[(text,frame(out,1080,t).crop((642,606,922,956))) for text,t in [('提手在座',149),('旧件上提',177),('固定插座露出',192),('新件锁回',244)]]],'cartridge.png')
grid([[(text,Image.open(dest/('grey-'+n+'.png')).convert('RGB')) for n,text in row] for row in [
    [('lid','盖内 · 回折边与横向锁杆'),('rest','侧视 · 叉头抱住摇臂'),('grip','模块 · 提手下的指位')],
    [('cam','斜下 · 转臂销与长孔'),('turned','同侧视 · 百叶转过 14.5°'),('socket','斜面 · 提起后露出插座')]
]],'grey-sheet.jpg')
phase=read(out/'shipping/720/phase-110.json')
states={int(s['file'][5:8]):s for s in phase['presentationMetrics']['samples']}
def caption(t):
    if t<=132:return '拉扣解锁'
    if t<=144:return '翻盖'
    if t<=150:return '百叶试动'
    if t<=158:return '百叶回到维修位'
    if t<=165:return '断电'
    if t<=172:return '锁片退出'
    if t<=180:return '旧模块沿导向提起'
    if t<=196:return '固定插座露出'
    if t<=210:return '备件对准导向'
    if t<=221:return '新件入座'
    if t<=232:return '锁紧、合电'
    if t<=249:return '作动器带动百叶'
    return '合盖'
steps=sorted(states)
movie=subprocess.Popen(['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1280x756','-r','12','-i','pipe:0','-an','-c:v','libx264','-preset','fast','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',str(dest/'service.mp4')],stdin=subprocess.PIPE)
for i,t in enumerate(steps):
    img=Image.new('RGB',(1280,756),(26,33,35));img.paste(frame(out,720,t),(0,36))
    ImageDraw.Draw(img).text((15,2),caption(t),font=font,fill='#eeece1')
    raw=img.tobytes()
    for _ in range((steps[i+1]-t if i+1<len(steps) else 6)+(7 if t in (137,149,192,244) else 0)):movie.stdin.write(raw)
movie.stdin.close()
assert movie.wait()==0
print('poses',len(states),'maxPinErrorCm',max(s['rodPinErrorCm'] for s in states.values()),'launcher',read(out/'playable.json')['launcher'])

