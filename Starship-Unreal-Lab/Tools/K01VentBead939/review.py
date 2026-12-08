from pathlib import Path
import json
import numpy as np
from PIL import Image,ImageDraw,ImageFont
here=Path(__file__).resolve().parent;ev=here.parents[1]/'Automation/Evidence'
base=ev/'K01VentTrim938';out=ev/here.name
review=out/'review';review.mkdir(exist_ok=True)
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',21)
def read(p):return json.loads(p.read_bytes())
def sample(path):
    return next(r for r in read(path)['presentationMetrics']['samples'] if r['file']=='walk-149.png')
def project(xy,z,cam,angle,fov,w,h):
    yaw,pitch=angle
    forward=np.array([np.cos(yaw)*np.cos(pitch),np.sin(yaw)*np.cos(pitch),np.sin(pitch)])
    right=np.array([-np.sin(yaw),np.cos(yaw),0])
    up=np.cross(forward,right);v=np.column_stack((xy,z))-cam
    scale=(w/2/np.tan(np.radians(fov/2)))/(v@forward)
    return np.column_stack((w/2+scale*(v@right),h/2-scale*(v@up)))
def lookup(grey,x,y):
    i=np.floor(x).astype(int);j=np.floor(y).astype(int);a=x-i;b=y-j
    return (1-b)*((1-a)*grey[j,i]+a*grey[j,i+1])+b*((1-a)*grey[j+1,i]+a*grey[j+1,i+1])
def ripple(image,state):
    # Look along an exposed straight run on the brighter right arm, on each side of its crest.
    # Use the same strip in model centimetres for both captures. A linear brightness gradient
    # along the arm contributes zero to the second difference.
    from re import findall
    cam=np.array([float(x) for x in findall(r'[-+]?\d+(?:\.\d+)?',state['camera'])])
    pitch,yaw,_=np.radians([float(x) for x in findall(r'[-+]?\d+(?:\.\d+)?',state['rotation'])])
    luma=np.asarray(image.convert('L'),float)
    c=np.array([-85.,-215.]);end=np.array([-104.,-196.]);d=(end-c)/np.linalg.norm(end-c);n=np.array([-d[1],d[0]])
    vals=[]
    for offset in np.linspace(-2.6,2.6,17):
        xy=c+np.linspace(5.8,12.8,29)[:,None]*d+offset*n
        z=326.05682-1.3+(xy[:,0]+85)*(-.0145556)+(xy[:,1]+180)*((326.05682-1.3-(323.46567-2.4))/63)-17.2+.9*(1+np.cos(np.pi*offset/3.3))
        px=project(xy,z,cam,(yaw,pitch),state['fov'],*image.size)
        lum=lookup(luma,px[:,0],px[:,1])
        vals.extend(abs(lum[2:]+lum[:-2]-2*lum[1:-1]))
    return round(float(np.mean(vals)),3)
results={}
for h in (720,1080):
    images=[];values=[]
    for root in (base,out):
        f=root/f'shipping/{h}';state=sample(f/'phase-110.json')
        im=Image.open(f/state['file']).convert('RGB');assert im.size==(h*16//9,h)
        values.append(ripple(im,state))
        rect=tuple(round(v*h/1080) for v in (665,581,1150,875))
        images.append(im.crop(rect))
    width,height=images[0].size
    sheet=Image.new('RGB',(width*2+4,height+41),(29,34,36));draw=ImageDraw.Draw(sheet)
    for i,label in enumerate(('MAIN938 · 改前','MAIN939 · 改后')):
        x=i*(width+4);sheet.paste(images[i],(x,41));draw.text((x+10,5),label,font=font,fill=(238,236,228))
    sheet.save(review/f'bead-{h}.png');results[str(h)]={'before':values[0],'after':values[1]}
(review/'ripple.json').write_text(json.dumps(results,indent=2));print(results)

