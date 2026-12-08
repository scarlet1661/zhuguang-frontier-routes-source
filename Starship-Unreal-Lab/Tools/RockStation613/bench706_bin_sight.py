"""Sight section at MAIN706's receiving point, using the real berth cameras."""
import json

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from left_face699 import evidence, read, ue_basis, xyz


def main():
    root=evidence/'Bench706'
    selected=read(root/'bench-sight.json')['selected']
    cx,cy,top=selected['end']
    floor=selected['supportTopM']
    # Identical reference heights for both resolutions; these are illustration inputs.
    crest=np.array([cx,cy,floor+1.5])
    half_width=1.5
    results={}
    for h in (720,1080):
        path=evidence/'Access698/normal/shipping'/str(h)/'mine/captures.json'
        shot,=[s for s in read(path)['samples'] if s['file']=='berth-wide.png']
        eye=xyz(shot['siteCameraCm'])/100
        ray=eye-crest
        sides=half_width/abs(ray[:2])
        axis=int(np.argmin(sides));t=sides[axis]
        crossing=crest+t*ray
        assert axis==1 and ray[axis]<0
        cam=ue_basis(xyz(shot['rotation']))@ue_basis(xyz(shot['siteRoot'].split('|')[1])).T
        focal=h*8/9/np.tan(np.deg2rad(shot['fov']/2))
        def py(point):
            q=(point-eye)@cam.T
            return h/2-focal*q[2]/q[0]
        high=crossing.copy();high[2]=top
        low=crossing.copy();low[2]=floor+1.
        # Threshold for the centre crest to clear a two-metre front wall.
        min_crest=(top-t*eye[2])/(1-t)-floor
        values=dict(nearWall='south',boundarySiteM=crossing.tolist(),maxFrontHeightAtRayM=float(crossing[2]-floor),
                    minCrestHeightWithFullFrontM=float(min_crest),originalRimAboveCrestPx=float(py(crest)-py(high)),
                    lowerRimBelowCrestPx=float(py(low)-py(crest)))
        assert values['lowerRimBelowCrestPx']>0 and values['originalRimAboveCrestPx']>0
        results[str(h)]=values
    record=dict(assumptions=dict(clearInteriorWidthM=3,crestAboveFloorM=1.5,highRimAboveFloorM=2,lowFrontExampleM=1),
                calculated=results,meaning='Only the central crest and south rim are tested. Sections are conditional on the trial dimensions; no trial geometry or brightness simulated.')
    (root/'bin-sight-section.json').write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8')
    im=Image.new('RGB',(760,280),'#15212a');d=ImageDraw.Draw(im)
    ft=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',17)
    def text(x,y,s,color):d.text((x,y),s,font=ft,fill=color)
    text(16,10,'从泊位看箱内矿堆 · 按实拍眼点作剖面', 'white')
    text(16,40,'测算用箱内净宽 3 m，矿堆顶距箱底 1.50 m。', '#c8d7dc')
    for i,(ht,label) in enumerate([(2,'南沿高 2.0 m'),(1,'南沿高 1.0 m')]):
        ox=i*365+25
        def xy(u,z):return (ox+55+u*82,219-z*57)
        c=results['720']['maxFrontHeightAtRayM']
        d.line([xy(0,0),xy(3,0)],fill='#a2afba',width=4)
        d.polygon([xy(.4,0),xy(1.5,1.5),xy(2.8,0)],fill='#978065')
        d.line([xy(0,ht),xy(0,0)],fill='#f6c270',width=6)
        d.line([xy(-.5,c+(c-1.5)/3),xy(1.5,1.5)],fill='#70e1db',width=2)
        text(ox+15,237,label+('：遮住堆顶' if i==0 else '：露出堆顶'),'#dce9e9')
    im.save(root/'bin-sight-section.png')
    print(json.dumps(results))


if __name__=='__main__': main()
