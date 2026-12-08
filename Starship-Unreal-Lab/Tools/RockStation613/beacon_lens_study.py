"""Compare the luminous opening of a stepped beacon head at recorded approach distances."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from launch_channel import unpack, game
from north_drift import xyz, ue_basis
from views import text


out=game.lab/'Automation/Evidence/Mouth624/cockpit-worksite'
source=game.lab.parent/'Starship-Interior/artifacts/gameplay-art/ART-WORLD-02-near-stations-v1/staging-p1/fbx/SM_W02_Relay_MastBeacons_C0_LOD2.fbx'
model=unpack(source)
original=model['tris'][model['slots']==1]
assert len(original)==60 and model['names'][1]=='MI_AGP006_Beacon'
# Use the installed lens envelope and its original angular seams. Recess the
# glass behind a lower plinth and a cap, retaining the mounting and base pole.
candidate=original.copy()
ring_z=np.unique(original[:,:,2])
assert len(ring_z)==7
for z,r,h in zip(ring_z,[0,110,182,164,182,135,0],[-20,10,85,112,286,316,352]):
    selected=original[:,:,2]==z
    xy=original[selected][:,:2]
    old=np.linalg.norm(xy,axis=1).max()
    candidate[selected]=np.column_stack((xy*(r/old if old>.01 else 0),np.full(len(xy),h)))
glass=(original[:,:,2].min(1)>=ring_z[3])&(original[:,:,2].max(1)<=ring_z[4])
assert glass.sum()>0
rows=[p for p in game.read(game.lab/'Content/World428/Data/assembly.json')['pieces'] if p['id'] in ('belt_mine/reuse04','belt_mine/reuse05')]
assert len(rows)==2 and all(r['forcedLod']==3 and r['scale']==1 for r in rows)
result=[]
sheet=Image.new('RGB',(1210,423),'#162126');draw=ImageDraw.Draw(sheet)
text(draw,(22,10),'门架顶灯  ·  改变灯头形状会损失多少远距信号',25)
text(draw,(22,52),'上排为游戏实拍局部；下排为同机位发光面投影，白框内按相同倍率对照。',17)
for col,(folder,name,caption) in enumerate([
    (out.parents[1]/'RockStation614/snowowl/720','mouth','雪鸮驾驶座 · 180 米'),
    (out.parent/'terminal/shipping/720','approach-near','外视 · 734 米'),
    (out.parent/'terminal/shipping/720','approach-far','外视 · 2.04 公里')]):
    snap=next(s for s in game.read(folder/'phase-108.json')['presentationMetrics']['samples'] if s['file']==name+'.png')
    eye=xyz(snap['siteCameraCm'])/100; basis=ue_basis(xyz(snap['rotation']))@ue_basis(xyz(snap['siteRoot'].split('|')[1])).T
    rgb=Image.open(folder/snap['file']).convert('RGB')
    width,height=rgb.size
    def project(tris,row):
        pos=tris[:,:,[1,0,2]]@np.array([row[i+'AxisUe'] for i in 'xyz'])+np.array(row['locationUeCm'])
        cam=(pos/100-eye)@basis.T
        xy=cam[:,:,1:]/cam[:,:,0:1]
        return xy*np.array([1,-1])*width/2/np.tan(np.deg2rad(snap['fov']/2))+[width/2,height/2]
    masks=[]
    for mesh in (original,candidate[glass]):
        mask=Image.new('L',(width*4,height*4))
        painter=ImageDraw.Draw(mask)
        for row in rows:
            xy=project(mesh,row)
            for tri in xy:
                painter.polygon([tuple(p) for p in (tri*4).round().astype(int)],fill=255)
        masks.append(mask.resize(rgb.size,Image.Resampling.BOX))
    a,b=(np.asarray(img)/255 for img in masks)
    yp,xp=np.where(a>.1)
    native=np.array(rgb)
    red=(native[:,:,0]>170)&(native[:,:,1]<160)&(native[:,:,2]<125)
    result.append(dict(frame=name,originalUnoccludedPx=round(a.sum(),1),proposedUnoccludedPx=round(b.sum(),1),
        nativeRedInsideProjection=int((red&(a>.1)).sum()),nativeFile=str(folder/snap['file']),sha=game.digest(folder/snap['file'])))
    # Keep the two lights together in the native excerpt. Inspect one head at
    # the same enlargement for both geometry alternatives (no bloom simulated).
    x=20+400*col
    text(draw,(x,91),caption,18)
    centre=int(np.mean(xp)); cy=int(np.mean(yp))
    crop=(centre-144,cy-49,centre+144,cy+49)
    sheet.paste(rgb.crop(crop),(x,130))
    one=project(original,rows[1]).reshape(-1,2).mean(0)
    bx,by=np.round(one).astype(int)
    for j,im in enumerate(masks):
        region=im.crop((bx-22,by-20,bx+22,by+20)).resize((110,100),Image.Resampling.NEAREST)
        tx=x+j*145
        sheet.paste(region.convert('RGB'),(tx,278))
        draw.rectangle((tx-1,277,tx+110,378),outline='#bec8ca')
        text(draw,(tx,247),('现装整罩','带帽灯头')[j],16)
    text(draw,(x,385),f'两灯发光投影合计 {a.sum():.0f} → {b.sum():.0f} 像素',16)
sheet.save(out/'灯头远近对照.png')
game.write(out/'beacon-study.json',dict(source=game.digest(source),shape='Commission-free geometry study, no changes installed',rows=result))
print(result)
