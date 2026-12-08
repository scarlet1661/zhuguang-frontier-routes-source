"""Read the normal 720p frame using the reel's source silhouette and unchanged adjacent wall."""
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from reel687 import L,out,p,read,ref,write,module
from berth_panels653 import ue_basis,xyz

base=out.parent/'LiftPlate678/stripe/720'
pair=[f/'haven-glass.png' for f in (base,out/'720')]
cams=[]
for frame in pair:
    rec=read(frame.parent/'captures.json')
    assert ref(frame)['sha256']==rec['images'][frame.name]
    cams.append(rec['samples'][0])
assert cams[0]==cams[1]
spec=read(p/'data/binding.json')['newVisual']
fbx=module('reel_review_fbx',p/'source/k1_fbx.py')
m,=fbx.batch_models(p/spec['fbx']).values()
v=m['V']*[100,-100,100]+spec['locationWorldCm']
tri=[]; roles=[]
for start,n,slot in zip(m['starts'],m['sizes'],m['mat']):
    vs=v[m['corners'][start:start+n]]
    for j in range(1,n-1):
        tri.append(vs[[0,j,j+1]])
        onPlug=vs[:,0].min()>1360
        roles.append(('holder' if onPlug else 'bracket','plug' if onPlug else 'flange','cable')[slot])
cam=cams[0]; t=(np.array(tri)-xyz(cam['eye']))@ue_basis(xyz(cam['rotation'])).T
f=640/np.tan(np.deg2rad(cam['fov']/2))
uv=[640,360]+t[:,:,1:]/t[:,:,:1]*[f,-f]
x,y=np.floor(uv.min((0,1))).astype(int)-3
r,b=np.ceil(uv.max((0,1))).astype(int)+4
yy,xx=np.mgrid[y:b,x:r]; pt=np.stack([xx+.5,yy+.5],axis=-1)
owner=np.full(xx.shape,-1);depth=np.zeros(xx.shape)
def cross(a,b):return a[...,0]*b[...,1]-a[...,1]*b[...,0]
for i,(a,j,k) in enumerate(uv):
    det=cross(j-a,k-a)
    if abs(det)<1.e-10:continue
    s=cross(j-a,pt-a)/det;q=cross(pt-a,k-a)/det
    inv=(1-s-q)/t[i,0,0]+q/t[i,1,0]+s/t[i,2,0]
    valid=(s>=0)&(q>=0)&(s+q<=1)&(inv>depth)
    owner[valid]=i;depth[valid]=inv[valid]
ids=np.array(roles)[owner];hit=owner>=0
imgs=[Image.open(i).convert('RGB') for i in pair]
lum=[np.asarray(im)@[.2126,.7152,.0722] for im in imgs]
stats={}
for key in sorted(set(roles)):
    pick=hit&(ids==key)
    vals=[a[y:b,x:r][pick] for a in lum]
    stats[key]=dict(pixels=int(pick.sum()),medianLumaBeforeAfter=[round(float(np.median(v)),2) for v in vals])
assert all(row['pixels']>0 for row in stats.values())
mask=np.zeros((720,1280),bool);mask[312:391,1045:1200]=True;mask[y:b,x:r]=False
drift=float(np.median(np.abs(lum[1][mask]-lum[0][mask])))
assert drift<2
write(out/'review.json',dict(originals=[ref(i) for i in pair],camera=cam,box720=[int(a) for a in (x,y,r,b)],
    nativeLumaBySourceProjection=stats,adjacentWallMedianAbsDelta=drift,
    scope='Private Shipping placement. Subpixel boundaries and antialiasing can mix adjacent materials.'))
board=Image.new('RGB',(520,168),'#19232c');draw=ImageDraw.Draw(board)
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',15)
for i,(im,title) in enumerate(zip(imgs,['现装机库','挂上卷盘后'])):
    board.paste(im.crop((985,246,1235,376)),(i*260+5,33))
    draw.text((i*260+8,5),title+' · 720p 原大',font=font,fill='white')
board.save(out/'native-pair.png')
print(stats,drift)
