"""Composite the rendered prop into the approved still, retaining its foreground lip."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import numpy as np

root=Path(__file__).resolve().parents[2]/'Automation/Evidence/K01Port18Study'
out=root/'petal-nozzle'
concept=Image.open(Path.home()/'.codex/generated_images/01a147cd-16e2-7792-aa7f-c2d6f0243b2b/exec-680ccb70-044e-417c-a605-9091d0db78a9.png').convert('RGB')
board=Image.open(root/'review/rcs-r6-aircraft-forms.png').convert('RGB')
nozzle=Image.open(out/'registered.png').convert('RGBA')
nozzle=nozzle.crop(nozzle.getchannel('A').getbbox())
aa=Image.Resampling.LANCZOS
fontpath='C:/Windows/Fonts/msyh.ttc'

def label(im,xy,s,size=19):
    ImageDraw.Draw(im).text(xy,s,font=ImageFont.truetype(fontpath,size),fill=(224,227,225))

# The photographed shoulder remains foreground. Trace the inside of the aperture;
# areas outside the trace must stay byte-identical on both stills.
rim=[(289,297),(290,278),(293,267),(298,254),(306,242),(316,231),(328,223),
     (344,216),(361,212),(378,211),(384,212),(383,216),(376,225),(363,242),
     (353,256),(343,271),(334,282),(326,289),(314,294),(301,296)]
crop=(226,177,443,320)
mag=4
old=concept.crop(crop).resize(((crop[2]-crop[0])*mag,(crop[3]-crop[1])*mag),aa)
mask=Image.new('L',old.size)
ImageDraw.Draw(mask).polygon([((x-crop[0])*mag,(y-crop[1])*mag) for x,y in rim], fill=255)
composite=old.copy()
layer=Image.new('RGBA',old.size)
prop=nozzle.resize((77*mag,71*mag),aa)
layer.alpha_composite(prop,((286-crop[0])*mag,(217-crop[1])*mag))
effective=np.minimum(np.array(mask),np.array(layer.getchannel('A')))
# The hangar strip reaches the tips; the back of the collar is under the pale lip.
# Confine the soft contact shade to the cavity, keeping the painted rim untouched.
shadow=Image.new('L',old.size)
shadow.paste(layer.getchannel('A'),(2*mag,3*mag))
shadow=np.asarray(shadow.filter(ImageFilter.GaussianBlur(2*mag)),float)/255
shadow *= np.asarray(mask,float)/255
composite=Image.fromarray((np.asarray(old)*(1-.31*shadow[...,None])).astype('uint8'))
shaded=Image.fromarray(np.rint(np.asarray(layer.convert('RGB'),float)*[.84,.83,.81]).astype('uint8'))
composite.paste(shaded,mask=Image.fromarray(effective))
assert np.array_equal(np.asarray(composite)[np.asarray(mask)==0],np.asarray(old)[np.asarray(mask)==0])
detail=Image.new('RGB',(1092,410),(23,29,32))
for side,(im,title) in enumerate([(old,'B · 原弧唇'),(composite,'B · 弧唇内的短喷嘴')]):
    size=(534,352)
    detail.paste(im.resize(size,aa),(8+542*side,49))
    label(detail,(12+542*side,11),title)
detail.save(out/'port-detail-pair.png')

# Register the prop to the actual last B review board. Search the trim boundary
# in the supplied image rather than approximating a new whole-ship viewpoint.
reference=concept.crop((268,193,399,309))
target=board.convert('L')
best=(-2,None)
for width in range(22,29):
    h=round(width*reference.height/reference.width)
    templ=np.asarray(reference.resize((width,h),aa).convert('L')).astype(float)
    templ-=templ.mean()
    for y in range(640,652):
        for x in range(336,348):
            cand=np.array(target.crop((x,y,x+width,y+h)),float)
            cand-=cand.mean()
            corr=(cand*templ).sum()/max(1,np.linalg.norm(cand)*np.linalg.norm(templ))
            if corr>best[0]:
                best=(corr,(x,y,width,h))
score,(bx,by,bw,bh)=best
assert score>.93,(score,best[1])
sx,sy=bw/reference.width,bh/reference.height
x0=round(bx+(crop[0]-268)*sx)
y0=round(by+(crop[1]-193)*sy)
x1=round(bx+(crop[2]-268)*sx)
y1=round(by+(crop[3]-193)*sy)
size=(x1-x0,y1-y0)
# Only replace the model pixels; preserve the existing board's color adjustment.
delta=np.array(composite.resize(size,aa),dtype=int)-np.array(old.resize(size,aa),dtype=int)
rect=np.array(board.crop((x0,y0,x1,y1)),dtype=int)
changed=board.copy()
changed.paste(Image.fromarray(np.clip(rect+delta,0,255).astype('uint8')),(x0,y0))
whole=Image.new('RGB',(847,574),(23,29,32))
for i,(im,title) in enumerate([(board,'改前 · B 肩线'),(changed,'改后 · 分瓣短喷嘴')]):
    label(whole,(9,4+285*i),title)
    whole.paste(im.crop((4,596,835,843)),(8,35+285*i))
whole.save(out/'port-whole-pair.png')
clay=Image.new('RGB',(1040,220),(34,38,39))
for i,(filename,name) in enumerate([('clay-front','正视'),('clay-quarter','斜侧'),('clay-side','侧视')]):
    part=Image.open(out/(filename+'.png')).convert('RGBA')
    part=part.crop(part.getchannel('A').getbbox())
    part.thumbnail((315,145),aa)
    x=345*i+(345-part.width)//2
    clay.paste(part,(x,113-part.height//2),part)
    label(clay,(345*i+17,175),name,17)
clay.save(out/'port-clay-views.png')
print('Matching B image:',best,'Rendered nozzle delta in original review board:',np.count_nonzero(abs(delta).max(axis=2)>3))
