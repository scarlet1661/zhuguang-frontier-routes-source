"""Screen a short gravity drop on the edges of the three installed cut benches."""
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from crusher_turn_study import ray_hits
from left_face699 import evidence, mine_rows, read, site, ue_basis, xyz


def main():
    out=evidence/'Bench706'
    out.mkdir(exist_ok=True)
    scene=site()[0]
    steps=scene['004'].reshape(3,12,3,3)
    steps=[(t.min((0,1)),t.max((0,1))) for t in steps]
    deck=scene['009']
    bounds=[(deck.min((0,1)),deck.max((0,1))),*steps]
    folder=evidence/'Access698/normal/shipping/720/mine'
    capture=read(folder/'captures.json')
    photo=folder/'berth-wide.png'
    shot=next(v for v in capture['samples'] if v['file']==photo.name)
    assert capture['images'][photo.name]==sha256(photo.read_bytes()).hexdigest()
    eye=xyz(shot['siteCameraCm'])/100
    axes=ue_basis(xyz(shot['rotation']))@ue_basis(xyz(shot['siteRoot'].split('|')[1])).T
    focal=640/np.tan(np.deg2rad(shot['fov']/2))
    def project(points):
        q=(points-eye)@axes.T
        return np.column_stack((640+focal*q[:,1]/q[:,0],360-focal*q[:,2]/q[:,0]))

    # Keep triangles intersecting the union of camera-to-bench segments.
    clipped={k:t[(t.min(1)<=[111,165,41]).all(1)&(t.max(1)>=[-57,-111,-2.5]).all(1)] for k,t in scene.items()}
    tris=np.concatenate(list(clipped.values()))
    owners=np.repeat(list(clipped),[len(t) for t in clipped.values()])
    cases=[]
    for n,(lo,hi) in enumerate(steps):
        for edge,normal in [('south',[0,-1,0]),('east',[1,0,0]),('west',[-1,0,0])]:
            normal=np.array(normal); lateral=np.array([-normal[1],normal[0],0])
            axis=int(edge!='south')
            for station in np.arange(np.ceil(lo[axis]+4),hi[axis]-3,2):
                start=np.array([station,lo[1],hi[2]]) if edge=='south' else np.array([hi[0] if edge=='east' else lo[0],station,hi[2]])
                # Start just off the rock. End above a two-metre-high receiving bin.
                start=start+normal*.05
                end=start+normal*4.5
                floorlo,floorhi=bounds[n]
                if np.any(end[:2]-1.5<floorlo[:2]) or np.any(end[:2]+1.5>floorhi[:2]): continue
                end[2]=floorhi[2]+2
                probes=np.array([a+l*lateral for a in np.linspace(start,end,5) for l in (-1.1,0,1.1)])
                px=project(probes)
                inside=(px[:,0]>=0)&(px[:,0]<1280)&(px[:,1]>=52)&(px[:,1]<612)
                hits=ray_hits(eye,probes,tris,owners) if inside.any() else ['outside']*len(px)
                clear=inside&(np.array(hits)=='clear')
                # Conservative broad phase excludes any foreign triangle touching the proposed volume's AABB.
                low,high=probes.min(0)-[1.5,1.5,0],probes.max(0)+[1.5,1.5,0]
                low[2]=floorhi[2]+.01
                obstacles=[k for k,t in clipped.items() if k not in ('004','009') and
                           np.any((t.min(1)<=high).all(1)&(t.max(1)>=low).all(1))]
                cases.append(dict(level=n+1,edge=edge,start=start.tolist(),end=end.tolist(),supportTopM=round(float(floorhi[2]),3),
                                  visible=int(clear.sum()),pixels=np.round(px[[1,13]],2).tolist(),
                                  separationPx=round(float(np.linalg.norm(px[13]-px[1])),2),possibleObstacles=obstacles))
    good=[c for c in cases if c['visible']==15 and not c['possibleObstacles']]
    selected=max(good,key=lambda c:c['separationPx']) if good else None
    released=read(evidence/'YardBoom701/normal-r2/packaged-world/review.json')['actual']
    assert sha256(Path(released['path']).read_bytes()).hexdigest()==released['sha256']
    rows={r['id']:r for r in read(Path(released['path']))['pieces'] if r['site']=='belt_mine'}
    old=mine_rows('Access698')
    assert {k for k in old.keys()|rows.keys() if rows.get(k)!=old.get(k)}=={'belt_mine/reuse02'}
    if selected:
        side=np.array([1,0,0]) if selected['edge']=='south' else np.array([0,1,0])
        points=[p+offset*side for p in np.linspace(selected['start'],selected['end'],5) for offset in (-1.1,0,1.1)]
        for key in ('reuse02','bridge637','ladder691'):
            box=np.asarray(rows['belt_mine/'+key]['boundsUeCm'])/100
            intervals=np.sort((box[None,:,:]-eye)/(np.array(points)[:,None,:]-eye),axis=1)
            assert np.all(np.maximum(0,intervals[:,0].max(1))>np.minimum(1,intervals[:,1].min(1))),key
    result=dict(cases=cases,selected=selected,total=len(cases),clearAndEmpty=len(good),captureSHA=capture['images'][photo.name],releaseAssemblySHA=released['sha256'],
                method='Three positions across width at five stations. Only existing geometry; no proposal built. Screen bounds omit outer HUD areas; inspect actual HUD. Lower support checked over 3 x 3 metres.')
    (out/'bench-sight.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    if selected:
        image=Image.open(photo).convert('RGB'); draw=ImageDraw.Draw(image)
        for position,colour,label in zip(selected['pixels'],['#62efdc','#ffdc7c'],['现装采面唇边','下层承接位置']):
            x,y=position; draw.ellipse((x-4,y-4,x+4,y+4),outline=colour,width=2)
            dy=-32 if label.startswith('现装') else 36
            draw.line((x+4,y,x+40,y+dy),fill=colour,width=1)
            draw.text((x+42,y+dy-9),label,fill=colour,font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',14),stroke_width=1,stroke_fill='#111111')
        image.save(out/'bench-location-720.png')
    print(json.dumps({k:result[k] for k in ('total','clearAndEmpty','selected')},ensure_ascii=True))


if __name__=='__main__': main()
