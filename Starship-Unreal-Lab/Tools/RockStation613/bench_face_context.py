"""Locate both previously tried receivers against the installed loading equipment."""
from itertools import groupby
from pathlib import Path
import hashlib
import json

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from left_face699 import evidence, read, site, ue_basis, xyz
from crusher_turn_study import ray_hits


def main():
    out = evidence/'Bench706'
    captures = read(out/'baseline/720/captures.json')
    shot = next(s for s in captures['samples'] if s['file']=='berth-wide.png')
    path = out/'baseline/720/berth-wide.png'
    assert hashlib.sha256(path.read_bytes()).hexdigest()==captures['images'][path.name]
    stock = read(evidence/'YardBoom701/normal-r2/packaged-world/review.json')['actual']
    source = Path(stock['path'])
    assert hashlib.sha256(source.read_bytes()).hexdigest()==stock['sha256']
    rows = {r['id']:r for r in read(source)['pieces']}
    for index in ('004','002','009','north-wall624'):
        assert 'belt_mine/'+index in rows
    assert all('belt_mine/'+key not in rows for key in ('workface694','chute706'))
    eye = xyz(shot['siteCameraCm'])/100
    axes = ue_basis(xyz(shot['rotation']))@ue_basis(xyz(shot['siteRoot'].split('|')[1])).T
    focal = 640/np.tan(np.deg2rad(shot['fov']/2))
    def project(points):
        cam=(np.asarray(points)-eye)@axes.T
        return np.stack((640+focal*cam[...,1]/cam[...,0],360-focal*cam[...,2]/cam[...,0]),axis=-1)
    points = {
        'northRock': np.array(read(evidence/'FeedPocket629/study.json')['lip']).mean(0),
        '694': np.array(read(evidence/'Workface694/open-bunker/visual-decision.json')['endAndCrestSiteM'][1]),
        '004': np.array(read(out/'bench-sight.json')['selected']['start']),
        '706': np.array(read(out/'bench-sight.json')['selected']['end']),
        '002': np.array(read(evidence/'FeedPocket629/study.json')['crusherHopperTop'])
    }
    scene = site()[0]
    bounds = np.array([eye,*points.values()])
    pieces = {k:t[(t.min(1)<=bounds.max(0)+.01).all(1)&(t.max(1)>=bounds.min(0)-.01).all(1)] for k,t in scene.items()}
    tris = np.concatenate(list(pieces.values()))
    owners = np.repeat(list(pieces),[len(t) for t in pieces.values()])
    routes = {}
    for key in ('694','706'):
        begin,end = points[key],points['002']
        delta=end-begin
        samples=np.linspace(begin,end,101)
        hits = ray_hits(eye,samples,tris,owners)
        pixels=project(samples)
        clear=[o=='clear' and y>=52 for o,(_,y) in zip(hits,pixels)]
        routes[key]=dict(horizontalM=round(float(np.linalg.norm(delta[:2])),2),riseM=round(float(delta[2]),2),
            clearSamplesInSceneModel=int(sum(clear)),longestClearRunInSceneModel=max((sum(1 for _ in g) for v,g in groupby(clear) if v),default=0),
            totalSamples=101, endBlocker=hits[-1],endPixel=pixels[-1].round(1).tolist())
    font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',16)
    im=Image.open(path).convert('RGB')
    dr=ImageDraw.Draw(im)
    colors={'northRock':'#a1e4ff','694':'#a1e4ff','004':'#ffd47b','706':'#ffd47b','002':'#ffaca5'}
    for key,txt,pos in [('northRock','北壁采面',(890,65)),('694','694 矿堆位置',(900,210)),
        ('004','原三级采阶 004',(360,130)),('706','706 箱口位置',(410,258)),('002','破碎机顶斗（被遮）',(12,65))]:
        x,y=map(round,project(points[key]))
        cx,cy=pos
        dr.line([(x,y),(cx+6,cy+12)],fill=colors[key],width=1)
        dr.ellipse((x-3,y-3,x+3,y+3),outline=colors[key],width=2)
        l,t,r,b=dr.textbbox((cx,cy),txt,font=font)
        dr.rectangle((l-3,t-2,r+3,b+2), fill='#17232d')
        dr.text((cx,cy),txt,font=font,fill=colors[key])
    im.save(out/'two-faces-berth.png')
    plan=Image.new('RGB',(900,360),'#19232b')
    dr=ImageDraw.Draw(plan)
    def xy(p):return (int(100+4*(p[0]+171)),int(275-4*(p[1]-107)))
    for k in ('694','706'):
        a,b=xy(points[k]),xy(points['002'])
        dr.line((a,b),fill=colors[k],width=2)
    for k,txt,offset in [('northRock','北壁采面',(0,-32)),('694','694 仓内矿堆',(-20,15)),('004','004 采面唇边',(-108,-26)),('706','706 箱口',(-92,10)),('002','002 顶斗',(-20,-32))]:
        x,y=xy(points[k]); dr.ellipse((x-4,y-4,x+4,y+4),fill=colors[k])
        dr.text((x+offset[0],y+offset[1]),txt,font=font,fill=colors[k])
    dr.text((20,12),'砾环北侧 · 俯视定位（站点坐标，4 px/m）',font=font,fill='white')
    dr.text((20,46),'694 矿堆至顶斗    水平 %.1f m    上升 %.1f m'%(routes['694']['horizontalM'],routes['694']['riseM']),font=font,fill=colors['694'])
    dr.text((20,72),'706 箱口至顶斗    水平 %.1f m    上升 %.1f m'%(routes['706']['horizontalM'],routes['706']['riseM']),font=font,fill=colors['706'])
    dr.text((20,325),'两条直线仅量到同一顶斗的水平距离。694 与 706 是分开试过的方案。',font=font,fill='#ccd5dc')
    plan.save(out/'two-faces-plan.png')
    result=dict(stockSHA=stock['sha256'],photoSHA=captures['images'][path.name],
        coordinatesM={k:p.round(3).tolist() for k,p in points.items()},projection720={k:project(p).round(1).tolist() for k,p in points.items()},
        betweenTrialReceiversPlanM=round(float(np.linalg.norm((points['694']-points['706'])[:2])),2),toCrusher=routes,
        limitations='The 706 comparison point is the selected bin mouth centre; 694 is the recorded crest. Straight lines measure endpoints only. CPU visibility counts refer to the site model (excluding later small pieces), with the top 52 HUD rows excluded. They do not establish route feasibility or rendered visibility.')
    (out/'two-faces.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
    print(routes)


if __name__=='__main__':main()
