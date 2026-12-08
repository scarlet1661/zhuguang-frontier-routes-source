"""Use registered Shipping pixels for both comparison panels and the repair film."""
import json
from pathlib import Path
import subprocess
from PIL import Image,ImageDraw,ImageFont
here=Path(__file__).resolve().parent;ev=here.parents[1]/'Automation/Evidence'
out=ev/here.name;ref=ev/'K01VentBay936';dest=out/'review';dest.mkdir(parents=True,exist_ok=True)
def read(p):return json.loads(p.read_bytes())
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',22)
def frame(root,res,step):return Image.open(root/'shipping'/str(res)/f'walk-{step:03d}.png').convert('RGB')
def strip(items,name):
    w,h=items[0][1].size
    sheet=Image.new('RGB',(w*len(items),h+43),(29,34,36));d=ImageDraw.Draw(sheet)
    for j,(label,image) in enumerate(items):
        sheet.paste(image,(j*w,43));d.text((j*w+14,7),label,font=font,fill=(238,237,226))
    sheet.save(dest/name)
roi=(575,520,1220,1001)
strip([('改前 · MAIN936',frame(ref,1080,149).crop(roi)),('改后 · MAIN937',frame(out,1080,149).crop(roi))],'before-after.png')
sub=(650,667,935,955)
strip([('断电前 · 模块在座',frame(out,1080,149).crop(sub)),('旧件抽出 · 插座露出',frame(out,1080,192).crop(sub)),('新件落座 · 重新锁紧',frame(out,1080,244).crop(sub))],'socket.png')
strip([('上侧 · 提手和锁耳',Image.open(dest/'grey-grip.png').convert('RGB')),('底面 · 插片与偏置导向',Image.open(dest/'grey-plugs.png').convert('RGB'))],'grey-pair.png')
phase=read(out/'shipping/720/phase-110.json')
samples={int(r['file'][5:8]):r for r in phase['presentationMetrics']['samples']}
steps=[149]+[s for s in sorted(samples) if 152<=s<=244]
def action(s):
    if s<152:return '开盖到位'
    if s<159:return '百叶回到维修位'
    if s<165:return '转动断电旋钮'
    if s<172:return '退出弹簧锁片'
    if s<180:return '提起旧模块，脱开插座'
    if s<197:return '移出旧件，露出插座'
    if s<209:return '新模块对准导向位'
    if s<218:return '沿导向压回插座'
    if s<224:return '锁片复位'
    if s<233:return '合电'
    if s<266:return '作动器带动百叶试动'
    return '合盖'
imgs=[];interval=[]
for i,s in enumerate(steps):
    # Keep the adjacent real louvre, the actuator, the socket and the exit side of the handoff together.
    img=frame(out,720,s).crop((260,135,1200,720))
    canvas=Image.new('RGB',(940,626),(31,35,36));canvas.paste(img,(0,41))
    ImageDraw.Draw(canvas).text((14,5),action(s),font=font,fill=(238,238,226))
    imgs.append(canvas)
    next_step=steps[min(i+1,len(steps)-1)]
    ms=round(1000*(next_step-s)/12)
    if s in (149,192,244,266):ms=950
    interval.append(ms)
imgs[0].save(dest/'repair.webp',save_all=True,append_images=imgs[1:],duration=interval,loop=0,method=4,quality=88)
encoder=subprocess.Popen(['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pixel_format','rgb24','-video_size','940x626','-framerate','12','-i','pipe:0','-an','-c:v','libx264','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',str(dest/'repair.mp4')],stdin=subprocess.PIPE)
for image,duration in zip(imgs,interval):
    pixels=image.tobytes()
    for _ in range(max(1,round(duration*12/1000))):encoder.stdin.write(pixels)
encoder.stdin.close()
if encoder.wait():raise RuntimeError('Failed to encode Shipping capture')
result={'binary':read(out/'playable.json')['binarySha256'],'bundle':read(out/'playable.json')['bundleSha256'],'capture':phase['actualPackagedClient'],'timingSeconds':7.75,'droppedInGameItems':0,'usedInGameKits':0,'capture720Steps':sorted(samples),'openLidStroke':samples[244]['louvreDegrees'],'maxLinkPinErrorCm':max(r['rodPinErrorCm'] for r in samples.values()),'releasedSlideCm':samples[149]['thumbY']-samples[192]['thumbY'],'sweepMaxIntersections':{k:max(v) for k,v in read(out/'fit.json').items()}}
(dest/'result.json').write_text(json.dumps(result,indent=2),'utf8')
print(result)

