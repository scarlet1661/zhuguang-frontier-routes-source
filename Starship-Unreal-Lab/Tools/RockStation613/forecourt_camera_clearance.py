"""Compare the two deck fronts with recorded hulls and external camera-to-ship lines."""
import json
import re

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from forecourt_edge_review import E, OUT, sha


def xyz(s):
    return np.array([float(n) for n in re.findall(r'[XYZ]=([-\d.]+)', s)]) / 100


def crossing(a, b, x):
    if min(a[0], b[0]) <= x <= max(a[0], b[0]) and a[0] != b[0]:
        return a + (b-a) * ((x-a[0])/(b[0]-a[0]))


def run():
    edges = json.loads((OUT/'edge-review.json').read_bytes())['decks']
    results = {}
    for ship, directory in [('红隼', E/'BinFold715/normal/shipping/720'),
                            ('雪鸮', E/'RockStation614/snowowl/720')]:
        log = directory/'phase-108.json'
        raw = json.loads(log.read_bytes())
        m = raw['presentationMetrics']
        assert raw['actualPackagedClient'] and raw['passed'] and m['arrived'] and m['outboundStarted']
        if ship == '雪鸮':
            assert sha(log) == json.loads((directory.parent/'review.json').read_bytes())['reportSHA']
        hull_radius = np.linalg.norm(np.maximum(abs(xyz(m['hullMin'])), abs(xyz(m['hullMax']))))
        legs = {}
        chart = Image.new('RGB', (850,635), '#17202a')
        draw = ImageDraw.Draw(chart)
        font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 16)
        title = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 21)
        def px(p):
            return (270+p[0]*1.55, 333-p[1]*1.55)
        def deck(lo, hi, label):
            box = [px((lo[0],hi[1])), px((hi[0],lo[1]))]
            draw.rectangle(box, fill='#37444e', outline='#d4d0b4', width=2)
            draw.text((box[0][0]+6,box[0][1]+3),label,font=font,fill='white')
        with np.load(E/'Mouth620/bench/site.npz') as site:
            for key,label in [('berth','泊位'),('008','008'),('009','009')]:
                v=site[key].reshape(-1,3)
                deck(v.min(0),v.max(0),label)
        draw.text((20,12),ship+' · 砾环进出港实录俯视（站点米）',font=title,fill='white')
        draw.text((20,46),'青线：进港外视相机至船心    橙线：离港外视相机至船心    白线：船心轨迹',font=font,fill='#ccd5dc')
        for leaving, label in [(False,'inbound'),(True,'outbound')]:
            track=[r for r in m['track'] if r['outbound']==leaving]
            body=np.array([xyz(r['body']) for r in track])
            cam=np.array([xyz(r['camera']) for r in track])
            color='#73b5bb' if not leaving else '#cf8951'
            close=np.flatnonzero((body[:,0]>=-1)&(body[:,0]<=200)&np.array([r['external'] for r in track]))
            for i in close[np.linspace(0,len(close)-1,min(len(close),22)).astype(int)]:
                draw.line([px(body[i]),px(cam[i])],fill=color,width=1)
            draw.line([px(p) for p in body],fill='white',width=2)
            legs[label]={}
            for k,edge in edges.items():
                x=edge['edgeX']
                low,high=edge['extentY']
                # Hull lower bound uses the whole leg and a rotation-independent radius.
                gap=max(low-body[:,1].max(),body[:,1].min()-high,0.)-hull_radius
                rays=[p for r,a,b in zip(track,body,cam,strict=True) if r['external']
                      and (p:=crossing(a,b,x)) is not None]
                hits=[p for p in rays if low<=p[1]<=high]
                legs[label][k]=dict(hullLateralClearanceLowerBoundM=round(float(gap),2),
                    sightlineAtEdgeSamples=len(rays), sightlineInsideEdgeSpanSamples=len(hits),
                    sightlineZRangeM=[round(float(f([p[2] for p in hits])),2) for f in (min,max)] if hits else None)
        draw.text((20,590),'线段取自游戏记录；图为俯视投影，穿过色块不等同于碰撞。',font=font,fill='white')
        chart.save(OUT/('path-kestrel.png' if ship=='红隼' else 'path-snowowl.png'))
        results[ship]=dict(receipt=str(log),sha256=sha(log),hullBoundingRadiusM=round(float(hull_radius),3),legs=legs)
    (OUT/'track-clearance.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf8')
    print(json.dumps(results,ensure_ascii=True))


if __name__=='__main__':
    run()
