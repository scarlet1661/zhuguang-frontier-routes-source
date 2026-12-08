"""One isolated station-space blockout. OBJ coordinates are UE axes, in metres."""
import hashlib
import json

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from crusher_turn_study import first_crossing, rotation
from left_face699 import evidence, first_hits, read, site, ue_basis, xyz


out = evidence / 'JointLayout705'
section_y = 92.
turn = rotation(-175)


def place(p):
    return (np.asarray(p) - [0, 117.5, 0]) @ turn + [5, 112, 0]


def clip(poly, values):
    result = []
    for i, a in enumerate(poly):
        j = (i + 1) % len(poly)
        if values[i] >= 0:
            result.append(a)
        if (values[i] < 0) != (values[j] < 0):
            result.append(a + (poly[j]-a) * values[i]/(values[i]-values[j]))
    return result


def fan(poly):
    return [[poly[0], poly[i], poly[i+1]] for i in range(1,len(poly)-1)]


def portal():
    # Preserve the original winding on the two removed north head triangles.
    def rect(x0,x1,z0,z1,y):
        return np.array([[x0,y,z0],[x1,y,z0],[x1,y,z1],[x0,y,z1]])
    rim = []
    for box in [(-7,-3.35,28.88,34.92),(3.35,7,28.88,34.92),
                (-3.35,3.35,28.88,29.05),(-3.35,3.35,34.45,34.92)]:
        rim.extend(fan(rect(*box,130)))
    lip = rect(-3.35,3.35,29.05,34.45,130)
    back = lip-[0,1.35,0]
    walls = []
    for i in range(4):
        j=(i+1)%4
        walls.extend(fan([lip[i],lip[j],back[j],back[i]]))
    return place(rim),place(walls),place(fan(back))


def terminal(t):
    fixed, edges = [], []
    for tri in t:
        poly=clip(tri,section_y-tri[:,1])
        fixed.extend(fan(poly))
        if tri[:,1].min()<section_y<tri[:,1].max():
            seam,=([a,b] for a,b in zip(poly,poly[1:]+poly[:1])
                   if abs(a[1]-section_y)<1.e-8 and abs(b[1]-section_y)<1.e-8)
            edges.append(seam)
    assert all(len(e)==2 for e in edges)
    edges=np.asarray(edges)
    zlo,zhi=edges[:,:,2].min(),edges[:,:,2].max()
    p0=np.array([0.,section_y]); p3=place([0,129.55,0])[:2]
    inlet_dir=-np.array([0,1,0])@turn
    p1=p0+[0,3.3]; p2=p3-3.3*inlet_dir[:2]
    def section(u):
        if u==0: return edges
        h=1-u
        centre=h**3*p0+3*h*h*u*p1+3*h*u*u*p2+u**3*p3
        direction=h*h*(p1-p0)+2*h*u*(p2-p1)+u*u*(p3-p2)
        direction/=np.linalg.norm(direction)
        right=np.array([direction[1],-direction[0]])
        points=np.empty_like(edges)
        points[:,:,:2]=centre+edges[:,:,0,None]*right
        points[:,:,2]=edges[:,:,2]*h+u*(30.45+(edges[:,:,2]-zlo)/(zhi-zlo)*1.1)
        return points
    tail=[]
    old=edges
    for u in np.linspace(0,1,13)[1:]:
        new=section(u)
        for (a,b),(c,d) in zip(old,new):
            tail.extend(fan([b,a,c,d]))
        old=new
    # Last face sits inside the opening; cap it for a closed belt end.
    middle=old.reshape(-1,3).mean(0)
    tail.extend([[b,a,middle] for a,b in old])
    # Put the original downstream trestle beneath the new belt. Keep its feet
    # at deck height; locate the top against the actual lowest section point.
    ring=section(.5)
    a,b=section(.499),section(.501)
    def centre(r):
        return (r.reshape(-1,3).min(0)+r.reshape(-1,3).max(0))*.5
    delta=centre(b)-centre(a)
    right=np.array([delta[1],-delta[0],0.])
    right/=np.linalg.norm(right)
    original=t[(t[:,:,1].min(1)>100)&(t[:,:,1].max(1)<102)]
    assert len(original) and original[:,:,2].min() < -2 and original[:,:,2].max()>25
    support=original.copy()
    support[:,:,:2]=centre(ring)[:2]+original[:,:,0,None]*right[:2]+(original[:,:,1,None]-101)*np.array([-right[1],right[0]])
    foot=original[:,:,2].min()
    support[:,:,2]=foot+(original[:,:,2]-foot)*(ring[:,:,2].min()-foot)/(original[:,:,2].max()-foot)
    return np.asarray(fixed),np.asarray(tail),support


def split_layout(base):
    layout=dict(base)
    crusher=base['002']
    assert np.allclose(crusher[162:164,:,1],130)
    layout['001'],layout['terminal'],layout['trestle']=terminal(base['001'])
    layout['002']=place(np.delete(crusher,[162,163],axis=0))
    layout['frame'],layout['throat'],layout['back']=portal()
    return layout


def save_obj(path, groups):
    with path.open('w',encoding='ascii') as f:
        f.write('# station metres; +X,+Y,+Z same as UE; scale x100 for cm\n')
        offset=1
        for name,tris in groups.items():
            vertices,indices=np.unique(tris.reshape(-1,3).round(8),axis=0,return_inverse=True)
            f.write('g '+name+'\n')
            for x,y,z in vertices: f.write(f'v {x:.8f} {y:.8f} {z:.8f}\n')
            for a,b,c in indices.reshape(-1,3)+offset: f.write(f'f {a} {b} {c}\n')
            offset+=len(vertices)


def view(scene, shot):
    eye=xyz(shot['siteCameraCm'])/100
    axes=ue_basis(xyz(shot['rotation'])) @ ue_basis(xyz(shot['siteRoot'].split('|')[1])).T
    height=720; focal=640/np.tan(np.deg2rad(shot['fov']/2))
    # Full-resolution player frame; no duplicated HUD over a concept image.
    clipped={}
    for name,tris in scene.items():
        cam=(tris-eye)@axes.T
        z=cam[:,:,0]
        keep=np.logical_and.reduce([plane.max(1)>=0 for plane in (
            z-.1,640*z-focal*cam[:,:,1],640*z+focal*cam[:,:,1],
            360*z-focal*cam[:,:,2],360*z+focal*cam[:,:,2])])
        front=keep&(z.min(1)>=.1)
        extra=[]
        for i in np.flatnonzero(keep&~front):
            extra.extend(fan(clip(tris[i],z[i]-.1)))
        clipped[name]=np.concatenate([tris[front],np.asarray(extra).reshape(-1,3,3)])
    # Empty groups are omitted by first_hits.
    clipped={k:v for k,v in clipped.items() if len(v)}
    xs=np.arange(1280)+.5; ys=np.arange(720)+.5
    _,owner,face=first_hits(clipped,eye,axes,focal,xs,ys,height)
    grey=np.full(owner.shape,18,dtype=np.uint8)
    amounts={}
    for i,(k,tris) in enumerate(clipped.items()):
        mask=owner==i
        norm=np.cross(tris[:,1]-tris[:,0],tris[:,2]-tris[:,0])
        norm/=np.maximum(np.linalg.norm(norm,axis=1,keepdims=True),1.e-12)
        norm*=np.where(((eye-tris[:,0])*norm).sum(1)>=0,1.,-1.)[:,None]
        values=(64+147*np.maximum(norm@np.array([.878,-.252,.407]),0)).astype('uint8')
        grey[mask]=values[face[mask]]
        yy,xx=np.where(mask)
        amounts[k]=dict(pixels=len(xx),bounds=[int(xx.min()),int(yy.min()),int(xx.max()),int(yy.max())] if len(xx) else [])
    return Image.fromarray(grey).convert('RGB'),amounts


def main():
    out.mkdir(exist_ok=True)
    base=site()[0]; plan=split_layout(base)
    save_obj(out/'001-conveyor.obj',{k:plan[k] for k in ('001','terminal','trestle')})
    save_obj(out/'002-crusher.obj',{k:plan[k] for k in ('002','frame','throat','back')})
    body=np.concatenate([plan[k] for k in ('002','frame','throat','back')])
    parts={'crusher':body,'terminal':plan['terminal'],'trestle':plan['trestle']}
    hits={}
    for label,moved in parts.items():
        for k in base:
            if k in ('001','002'): continue
            tris=base[k]
            region=(tris.min(1)<=moved.max((0,1))).all(1)&(tris.max(1)>=moved.min((0,1))).all(1)
            if region.any():
                witness=first_crossing(moved,tris[region])
                if witness: hits[label+' / '+k]=witness['siteM']
    for k,t in [('fixed upstream',plan['001']),('new terminal',plan['terminal']),('trestle',plan['trestle'])]:
        witness=first_crossing(body,t)
        if witness:hits['crusher / '+k]=witness['siteM']
    source=evidence/'Access698/normal/shipping/720/mine'
    captures=read(source/'captures.json')
    metrics={}
    for name in ['berth-wide','approach-near']:
        filename=name+'.png'
        assert hashlib.sha256((source/filename).read_bytes()).hexdigest()==captures['images'][filename]
        shot=next(s for s in captures['samples'] if s['file']==filename)
        before,bcounts=view(base,shot)
        after,acounts=view(plan,shot)
        pair=Image.new('RGB',(1280,1488),'#20272d')
        d=ImageDraw.Draw(pair);font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',16)
        for off,img,label in [(0,before,'现装几何'),(744,after,'联合布局灰盒')]:
            pair.paste(img,(0,off+24))
            d.text((12,off),label+'  |  720p 原机位 · CPU 单灰，无 HUD',font=font,fill='white')
        pair.save(out/(name+'-pair.png'))
        x,y,r,b=(35,52,430,296) if name=='berth-wide' else (500,80,735,204)
        w,h=r-x,b-y
        detail=Image.new('RGB',(2*w+6,h+27),'#20272d')
        detail_draw=ImageDraw.Draw(detail)
        for i,(im,label) in enumerate([(before,'现装几何'),(after,'联合布局灰盒')]):
            left=i*(w+6)
            detail.paste(im.crop((x,y,r,b)),(left,27))
            detail_draw.text((left+3,3),label,font=font,fill='white')
        detail.save(out/(name+'-detail.png'))
        keys=['001','002','004','terminal','trestle','frame','throat','back']
        metrics[name]={'before':{k:bcounts[k] for k in keys if k in bcounts},
                       'after':{k:acounts[k] for k in keys if k in acounts},
                       'cameraImageSHA':captures['images'][filename]}
    # The machine is on deck 009. Its foot penetration is inherited from stock.
    skip=np.array(read(evidence/'FeedPocket629/study.json')['skipLip'])
    mouth=place([0,130,32])
    report=dict(siteUnits='metres',jointY=section_y,crusherOldPivot=[0,117.5,0],
                crusherNewPivot=[5,112,0],yaw=-175,portalLocalPlaneY=130,
                portalWidthHeightM=[6.7,5.4],terminalEndSiteM=place([0,129.55,31.55]).round(4).tolist(),
                upstreamSectionEdges='station Y=92, matching seam coordinates',
                strictSurfaceCrossings=hits,views=metrics,
                skipLipSource='MAIN629 uninstalled concept skip, not the live 004 mining face',
                skipLipSiteM=skip.tolist(),mouthCentreSiteM=mouth.tolist(),
                skipToMouthStraightDistanceM=float(np.linalg.norm(mouth-skip)),
                fixedFootDepthsM={'crusher':float(base['002'][:,:,2].min()),'trestle':float(plan['trestle'][:,:,2].min()),'deckTop':float(base['009'][:,:,2].max())},
                verdict='Archive only. Berth view exposes belt end and pocket but does not show how material gets from the mining face to this machine. No Shipping render or release.',
                scope='CPU geometry only; no collisions or gameplay changes. Final belt reaches the crusher head. No asset spans the distant mining skip lip to this system.',
                sources={p['source']:p['sourceSHA'] for p in read(evidence/'Surface577/connections/main-review.json')['parts']})
    (out/'layout.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'crossings':hits,'berth':metrics['berth-wide']['after']},separators=(',',':')))


if __name__=='__main__': main()
