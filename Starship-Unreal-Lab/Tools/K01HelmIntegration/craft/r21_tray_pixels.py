"""First-visible native faces in the pillar images, measured on each side at matching normals."""
import json
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont

root=Path(__file__).resolve().parents[3]/'Automation/Evidence/K01HelmIntegration'
out=root/'craft-r21/tray-inspection'
raw=np.load(out/'front-tray-samples.npy')
names=json.loads((out/'triangle-material-names.json').read_bytes())
before='K01 quadrant | graphite blue cast enamel'
after='Field | deep-drawn grey route pocket'
result={}


def sample(image,uv):
    h,w=image.shape[:2];p=uv*np.array([w,h])-.5;integer=np.floor(p).astype(int);fx,fy=(p-integer).T;x,y=integer.T
    return (image[y%h,x%w]*(1-fx)*(1-fy)+image[y%h,(x+1)%w]*fx*(1-fy)
            +image[(y+1)%h,x%w]*(1-fx)*fy+image[(y+1)%h,(x+1)%w]*fx*fy)


for side,tag in ((1,'Starboard'),(-1,'Port')):
    imgname=tag.lower()+'-screen-pillar.png'
    for ob,old in (('aft equipment shoulder',before),('pillar service tray',after)):
        key=names.index([tag+' | '+ob,old]);q=raw[(raw[:,2]==key)&(raw[:,-1]==side)&(raw[:,7]>.78)]
        pix=q[:,:2].astype(int);keyForPixel={tuple(p):i for i,p in enumerate(pix)}
        a=[];b=[]
        for i,(x,y) in enumerate(pix):
            for step in ((12,0),(0,12)):
                j=keyForPixel.get((x+step[0],y+step[1]))
                if j is None or q[i,5:8]@q[j,5:8]<.9999:continue
                a.append(i);b.append(j)
        a,b=np.asarray(a),np.asarray(b)
        row=dict(upwardSamples=len(q),sameNormalPairs12px=len(a),maxNormalChangeDegrees=.811)
        for rev in ('r19','r20','r21'):
            f=root/f'craft-{rev}/shipping/haven/1080'/imgname
            if not f.is_file():continue
            image=np.asarray(Image.open(f).convert('RGB'),dtype=float);c=image[pix[:,1],pix[:,0]]
            delta=c[a]-c[b];luma=delta@np.array([.2126,.7152,.0722]);chroma=delta[:,2]-delta[:,0]
            # Exclude occlusion boundaries and hard solar shadows. Keep the entire midrange, including highlights.
            sel=(abs(luma)<15)&(c[a].max(1)<248)&(c[b].max(1)<248)
            native=root/f'native-{rev}';surface=before if rev=='r19' or rev=='r20' and ob.startswith('aft') else after
            mats=json.loads((native/'native-surface-bindings.json').read_bytes())[surface]
            fields=[]
            for channel,index in (('BaseColor',1),('ORM',1),('Normal',0),('Normal',1)):
                tex=np.asarray(Image.open(native/'textures'/(mats[channel]+'.png')).convert('RGB'),dtype=float)[:,:,index]
                data=sample(tex,q[:,3:5]*.5);fields.append(data[a]-data[b])
            fieldCorr=[round(float(np.corrcoef(d[sel],luma[sel])[0,1]),3) if np.std(d[sel])>.001 else None for d in fields]
            row[rev]={'samples':int(sel.sum()),'lumaDifferenceRMS':float(np.std(luma[sel])),
                      'blueMinusRedDifferenceRMS':float(np.std(chroma[sel])), 'roughnessImageCorrelation':fieldCorr[1],
                      'RGBMedian':np.median(c,axis=0).tolist()}
        result[tag+' '+ob]=row
(out/'native-and-photo.json').write_text(json.dumps(result,indent=1),encoding='utf8');print(json.dumps(result))

shots=[root/f'craft-{r}/shipping/haven/1080' for r in ('r20','r21')]
if all((d/'starboard-screen-pillar.png').is_file() and (d/'port-screen-pillar.png').is_file() for d in shots):
    rect=(785,470,1380,915)
    chart=Image.new('RGB',(1206,952),(19,24,26));draw=ImageDraw.Draw(chart)
    font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',18)
    for i,d in enumerate(shots):
        for j,(tag,title) in enumerate((('starboard','右窗柱脚'),('port','左窗柱脚'))):
            box=rect if j==0 else (1920-rect[2],rect[1],1920-rect[0],rect[3]);x=4+599*i;y=4+474*j
            draw.text((x,y),f'R{20+i} · {title} · 游戏原大',font=font,fill='white')
            with Image.open(d/f'{tag}-screen-pillar.png') as im:
                chart.paste(im.convert('RGB').crop(box),(x,y+26))
    chart.save(out/'both-shoulders-native-pair.jpg',quality=95,subsampling=0)
