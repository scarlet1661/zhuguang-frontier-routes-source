"""Section through near mark N2 and the work deck, using the installed visual geometry."""
import json
from math import hypot

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from shoulder_transit import evidence, scene


def section(tris, y):
    lines = []
    for tri in tris:
        points = []
        for a, b in zip(tri, np.roll(tri, 1, axis=0)):
            if (a[1] <= y < b[1]) or (b[1] <= y < a[1]):
                p = a + (b-a) * (y-a[1]) / (b[1]-a[1])
                points.append(p[[0,2]])
        if len(points) == 2:
            lines.append(points)
    return lines


def main():
    folder = evidence / 'DriftCut719/right-wall'
    review = json.loads((folder/'cross-view.json').read_bytes())
    marks = review['samples']['approach-near']
    rock = scene.loadfbx(review['sourceRock']['file'], review['sourceRock']['sha256'])
    y_cut = marks[1]['siteM'][1]
    pieces = ['berth','008','009']
    with np.load(evidence/'Mouth620/bench/site.npz') as cache:
        decks = {key:cache[key] for key in pieces}
    rows = []
    for mark in marks:
        xy = np.array(mark['siteM'][:2])
        distance = {}
        for key, deck in decks.items():
            lo, hi = deck[:,:,:2].min((0,1)), deck[:,:,:2].max((0,1))
            # Each deck's horizontal projection fills its axis-aligned rectangle.
            corners = {tuple(p) for p in deck[:,:,:2].reshape(-1,2)}
            assert corners == {(x,y) for x in [lo[0],hi[0]] for y in [lo[1],hi[1]]}
            nearest = np.clip(xy,lo,hi)
            distance[key] = round(hypot(*(xy-nearest)), 2)
        rows.append(dict(marker='N'+str(mark['id']), horizontalM=distance))
    canvas = Image.new('RGB',(970,370),'#161c22')
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',17)
    def text(x,y,s,color='#e3e9ea'):
        draw.text((x,y),s,font=font,fill=color)
    def pt(x,z):
        return (round(120+1.96*x), round(145-1.96*z))
    for z in [-80,-40,0,40]:
        _,py=pt(0,z)
        draw.line((45,py,940,py),fill='#36434d')
        text(4,py-9,str(z))
    for tris,color in [(rock,'#a4b1b8'),(decks['008'],'#61dece')]:
        for a,b in section(tris,y_cut):
            draw.line((pt(*a),pt(*b)),fill=color,width=2)
    # Remove the off-plot geometry before labels.
    draw.rectangle((0,0,969,46),fill='#161c22')
    draw.rectangle((0,322,969,369),fill='#161c22')
    text(18,12,'砾环南侧剖面  ·  经过 N2   |   横向、竖向等比例，单位米')
    x,_,z=marks[1]['siteM']
    px,py=pt(x,z)
    draw.ellipse((px-5,py-5,px+5,py+5),fill='#ffc164')
    text(px+9,py+4,'N2  洞口外岩面','#ffc164')
    text(120,112,'008 南作业甲板','#61dece')
    for x in [0,100,200,300,400]:
        px,_=pt(x,0)
        text(px-7,324,str(x))
    text(736,345,'站点 +X 朝进港来向')
    canvas.save(folder/'near-berth-section.png')
    data=dict(sectionYM=y_cut,sourceRock=review['sourceRock'],distances=rows,
              scope='Horizontal distance to existing deck footprints. The side view includes only mother rock and deck 008 at N2 Y. The berth and deck 009 do not cross this section.')
    (folder/'near-berth-section.json').write_text(json.dumps(data,indent=2),encoding='utf8')
    print(rows)


if __name__=='__main__':
    main()
