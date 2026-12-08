"""Back-project the two visible Concept 01 bin feet onto the MAIN701 site."""
import hashlib
import json
from itertools import product
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from left_face699 import evidence, first_hits, lab, read, site, ue_basis, unpack, xyz


def main():
    package = lab.parent / '交付包/Antigravity-逐光美术/02-砾环采装构图'
    frame = package / '构图-01.png'
    photo = package / '01-泊位原图.png'
    digest = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    assert digest(frame) == '1977a5bf579204d271fb003b37802f39541d149c2c4accfac6c807c4eb4566cf'
    captures = read(evidence/'Bench706/baseline/720/captures.json')
    assert digest(photo) == captures['images']['berth-wide.png']
    shot = next(s for s in captures['samples'] if s['file'] == 'berth-wide.png')
    eye = xyz(shot['siteCameraCm']) / 100
    axes = ue_basis(xyz(shot['rotation'])) @ ue_basis(xyz(shot['siteRoot'].split('|')[1])).T
    focal = 640 / np.tan(np.deg2rad(shot['fov']/2))
    # Front feet chosen on the bottom edge of the two visible uprights.
    feet = {'A':(1045,314), 'B':(1111,321)}
    x0, x1 = 1043, 1113
    y0, y1 = 312, 323
    def crosses_box(points):
        z,x,y = ((points-eye) @ axes.T).transpose(2,0,1)
        return ((z>0).any(1) & (focal*x >= (x0-640)*z).any(1) & (focal*x <= (x1+1-640)*z).any(1)
                & (focal*y >= (360-y1-1)*z).any(1) & (focal*y <= (360-y0)*z).any(1))
    stock = read(evidence/'YardBoom701/normal-r2/packaged-world/review.json')['actual']
    path = Path(stock['path'])
    assert digest(path) == stock['sha256']
    rows = {r['id']:r for r in read(path)['pieces']}
    for tag in ('bridge637','ladder691','reuse02'):
        bounds = rows['belt_mine/'+tag]['boundsUeCm']
        corners = np.array(list(product(*zip(*bounds))))/100
        assert not crosses_box(corners[None]).item(), tag
    scene = site()[0]
    rock = 'foundation574/rock00'
    fbx = evidence/'Foreground660/SM_MineRock_Foreground.fbx'
    rec = read(fbx.parent/'reopen.json')
    assert digest(fbx) == rec['fbxSHA'] and rec['asset'] == rows['belt_mine/'+rock]['visualAsset']
    scene[rock] = unpack(fbx)['tris'][...,[1,0,2]]*.01
    limited = {k:t[mask] for k,t in scene.items() if (mask:=crosses_box(t)).any()}
    xs,ys = np.arange(x0,x1+1)+.5,np.arange(y0,y1+1)+.5
    depth,owners,_ = first_hits(limited,eye,axes,focal,xs,ys,720)
    rx,ry = np.meshgrid(xs-640,360-ys)
    hits = eye + depth[...,None]*(axes[0]+(rx[...,None]*axes[1]+ry[...,None]*axes[2])/focal)
    results={}
    for label,(x,y) in feet.items():
        ix,iy=x-x0,y-y0
        section=np.s_[iy-2:iy+3,ix-2:ix+3]
        assert owners[iy,ix]==list(limited).index(rock)
        ids,counts=np.unique(owners[section],return_counts=True)
        assert min(ids)>=0
        patch=hits[section].reshape(-1,3)
        center=hits[iy,ix]
        results[label]=dict(pixel=[x,y],siteM=center.tolist(),owner=rock,
                            nearbyFirstHits={list(limited)[i]:int(n) for i,n in zip(ids,counts)},
                            pickErrorM=float(np.linalg.norm(patch-center,axis=1).max()),
                            heightRangeM=float(np.ptp(patch[:,2])))
    a,b = [np.array(p['siteM']) for p in results.values()]
    pad=scene['berth']
    edge=pad[:,:,0].min()
    assert np.all(a[:2]<[edge,60]) and np.all(b[:2]<[edge,60]) and min(a[1],b[1])>-60
    # Manual pixel picks in the concept: bottom of end roller and inner rim.
    # All world-vertical lines project through the same vanishing point.
    outlet=np.array([1100.,185.])
    inner_rim=[(1029,214),(1082,206),(1174,215),(1126,225)]
    vertical=axes[:,2]
    direction=np.array([focal*vertical[1]-(outlet[0]-640)*vertical[0],
                        -focal*vertical[2]-(outlet[1]-360)*vertical[0]])
    def fall_x(y):
        return outlet[0]+(y-outlet[1])*direction[0]/direction[1]
    test_row=215
    crossings=[x+(test_row-y)*(xx-x)/(yy-y) for (x,y),(xx,yy) in zip(inner_rim,inner_rim[1:]+inner_rim[:1]) if min(y,yy)<=test_row<max(y,yy)]
    left,right=sorted(crossings)
    fall=dict(outletPixel=outlet.tolist(),innerRimPixels=inner_rim,testRow=test_row,
              gravityX=float(fall_x(test_row)),mouthX=[left,right],
              marginPx=float(min(fall_x(test_row)-left,right-fall_x(test_row))),
              scope='Screen-space vertical from concept roller. Positive margin means it crosses the drawn opening, not proof of aligned world depths.')
    result=dict(conceptSHA=digest(frame),photoSHA=digest(photo),assemblySHA=stock['sha256'],feet=results,fall=fall,
                separationM=float(np.linalg.norm(a-b)),nearestPadEdgeM=float(edge-max(a[0],b[0])),
                padAboveFootM=float(pad[0,0,2]-a[2]),
                scope='Assumes the visible front feet contact the first installed site surface. +/-2px probes. Hidden rear supports, physical foundations and collision unverified.')
    out=evidence/'Bench706'
    (out/'concept-bin-footing.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
    img=Image.new('RGB',(1020,525),'#192127')
    ink=ImageDraw.Draw(img)
    font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',17)
    title=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',23)
    def text(x,y,s,color='#e0e9e7',f=font):ink.text((x,y),s,font=f,fill=color)
    text(20,12,'料斗落脚 · 首稿投影到已装场地',f=title)
    crop=(986,183,1191,337)
    img.paste(Image.open(frame).crop(crop).resize((410,308)),(20,90))
    text(20,55,'Gemini 设计合成局部 · 2×')
    colors=['#8bf5dd','#ffcd87']
    for (label,(x,y)),color in zip(feet.items(),colors):
        u,v=20+(x-crop[0])*2,90+(y-crop[1])*2
        ink.ellipse((u-5,v-5,u+5,v+5),outline=color,width=2)
        text(u-6,v+5,label,color)
    text(480,55,'站点俯视 · 北侧 009 甲板在图外')
    def xy(x,y):return (round(485+(x+118)*8),round(118+(10-y)*8))
    p1,p2=xy(edge,10),xy(-57,-24)
    ink.rectangle([p1,p2],fill='#344951',outline='#a6bbbc')
    text(p1[0]+9,p1[1]+14,'泊位坪')
    coords=[xy(*q[:2]) for q in (a,b)]
    ink.line(coords,fill='#dbe7df',width=2)
    for label,(x,y),color in zip(feet,coords,colors):
        ink.ellipse((x-5,y-5,x+5,y+5),fill=color)
        text(x-25,y-12,label,color)
    text(20,420,'两只可见前脚之间 %.1f m；均落在母岩平面，Z %.2f m。'%(result['separationM'],a[2]))
    text(20,453,'较近的前脚距泊位西边 %.1f m。两脚按中心像素取点，邻近像素可能命中泊位坪。'%result['nearestPadEdgeM'])
    for y in range(185,215,4):
        u=20+(fall_x(y)-crop[0])*2
        v=90+(y-crop[1])*2
        ink.line((u,v,u+2*(fall_x(y+2)-fall_x(y)),v+4),fill='#d5f19d',width=2)
    text(20,485,'按场景铅直方向投影，落线穿过所画斗口，距较近内边约 %.0f px；前后深度待定。'%fall['marginPx'])
    img.save(out/'concept-bin-footing.png')
    print(json.dumps(result))


if __name__=='__main__':main()
