"""Present one chosen physical light level at native scale on the same crop."""
import json,math,sys
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
HERE=Path(__file__).resolve().parent
OUT=HERE.parents[1]/'Automation/Evidence'/HERE.name
RIG=OUT.parent/'K01ForeFootYoke903'
def read(p):
    return json.loads(p.read_bytes())
def bounds():
    mesh=np.load(RIG/'author.npz');poses=read(RIG/'expected-poses.json')['200']
    all_points=[]
    for name in ('Box','Fork','BraceSlide','Shoe','Rocker','SlideBlock','Brace'):
        pose=poses[name]
        forward,up=np.array(pose['forward']),np.array(pose['up'])
        rot=np.column_stack([forward,np.cross(up,forward),up])
        all_points.append(mesh[name].reshape(-1,3)@rot.T+pose['loc'])
    p=np.concatenate(all_points)-[730,655,-118]
    f=np.array([482-730,202-655,-83+118.],float);f/=np.linalg.norm(f)
    right=np.cross([0.,0.,1.],f);right/=np.linalg.norm(right);up=np.cross(f,right)
    zoom=640/math.tan(math.radians(19));z=p@f
    xs=640+zoom*(p@right)/z;ys=360-zoom*(p@up)/z
    x=int((xs.min()+xs.max())/2);y=int((ys.min()+ys.max())/2)
    w=max(560,int(np.ceil(xs.max()-xs.min()+76)));h=max(320,int(np.ceil(ys.max()-ys.min()+62)))
    a=max(0,min(x-w//2,1280-w));b=max(0,min(y-h//2,720-h))
    return (a,b,a+w,b+h)
def main(cd):
    d=Path(read(OUT/'result.json')['directory']);roi=bounds()
    old=RIG/'shipping/f81691489426/720/side-00.png'
    with Image.open(old) as im:before=im.convert('RGB').crop(roi)
    with Image.open(d/f'side-{cd}.png') as im:after=im.convert('RGB').crop(roi)
    w,h=before.size;sheet=Image.new('RGB',(w*2+18,h+48),'#1a2226')
    draw=ImageDraw.Draw(sheet);font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',21)
    for x,img,label in [(6,before,'机库原光'),(12+w,after,'同机位 · 侧前方补光')]:
        sheet.paste(img,(x,40));draw.text((x+2,5),label,font=font,fill='#f0efeb')
    dest=OUT/'review';dest.mkdir(exist_ok=True);sheet.save(dest/'side-light-pair.jpg',quality=96,subsampling=0)
    (dest/'selection.json').write_text(json.dumps(dict(lightCd=cd,sideCrop=roi,source=str(d),baseline=str(old)),indent=2))
if __name__=='__main__':main(int(sys.argv[1]))
