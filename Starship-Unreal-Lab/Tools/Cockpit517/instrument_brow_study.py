"""Project a folded glare hood over the C03 central instrument in two real cameras."""
from pathlib import Path
import hashlib
import json
import re

import numpy as np
from PIL import Image, ImageDraw


LAB = Path(__file__).resolve().parents[2]
EVIDENCE = LAB / 'Automation/Evidence'


def load(path):
    return json.loads(path.read_bytes())


def corners(x, half_width, top, bottom):
    return [[x, -half_width, top], [x, half_width, top],
            [x, half_width, bottom], [x, -half_width, bottom]]


def project(points, eye, angles, size, fov):
    p, y, r = np.deg2rad(angles)
    assert abs(r) < 1e-8
    basis = np.array([[np.cos(p)*np.cos(y), np.cos(p)*np.sin(y), np.sin(p)],
                      [-np.sin(y), np.cos(y), 0],
                      [-np.sin(p)*np.cos(y), -np.sin(p)*np.sin(y), np.cos(p)]])
    depth, right, up = ((np.array(points) - eye) @ basis.T).T
    assert depth.min() > 0
    focal = size[0]/(2*np.tan(np.deg2rad(fov/2)))
    return np.column_stack((size[0]/2+focal*right/depth, size[1]/2-focal*up/depth)), depth.mean()


def triplet(text):
    return np.array([float(value) for value in re.findall(r'=([-+\d.]+)', text)])


def main():
    out = EVIDENCE / 'Cockpit517/central-brow-study'
    out.mkdir(exist_ok=True)
    bindings = load(LAB / 'Content/Vessels/C03/bindings.json')
    screen = next(s for s in bindings['instruments']['screens'] if s['key']=='instrument0')
    assert screen['position']==[927.9, 0, 200] and (screen['width'], screen['height'])==(70,35)
    spec = load(LAB.parent / 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1/candidate-p3-cockpit-r1/data/p3.json')
    slab = next(s for s in spec['interiorPieces'] if s['name']=='instrument_0_plane')
    assert np.array_equal(np.min(slab['V'],axis=0),[928,-37,180.5])
    assert np.array_equal(np.max(slab['V'],axis=0),[930,37,219.5])
    active = corners(927.9,35,217.5,182.5)
    housing = corners(928,37,219.5,180.5)
    # A continuous folded canopy, supported at both end cheeks. The light
    # and paint values below are illustrative, all lengths are ship cm.
    top_back, top_front = 219.4,218.9
    x_back, x_front = 928.0,924.0
    def span(x,z):
        return [[x,-36.8,z],[x,36.8,z]]
    def strip(a,b):
        return [a[0],a[1],b[1],b[0]]
    surfaces = [(strip(span(x_back,top_back),span(x_front,top_front)),(112,118,118)),
                (strip(span(x_back,top_back-.35),span(x_front,top_front-.35)),(47,54,55)),
                (strip(span(x_front,top_front),span(x_front,top_front-.35)),(147,151,150))]
    for sign in (-1,1):
        for lateral, colour in ((36.8,(81,87,88)),(36.45,(52,57,58))):
            y=sign*lateral
            surfaces.append(([[x_back,y,top_back],[x_front,y,top_front],
                              [x_front,y,216.7],[x_back,y,203]],colour))
        surfaces.append(([[x_front,sign*36.8,216.7],[x_back,sign*36.8,203],
                          [x_back,sign*36.45,203],[x_front,sign*36.45,216.7]],(115,120,119)))
    approach_folder=EVIDENCE/'Liner529/terminal/shipping/720'
    approach=next(s for s in load(approach_folder/'phase-108.json')['presentationMetrics']['samples'] if s['file']=='approach.png')
    pilots=EVIDENCE/'Mechanisms718/normal-r1'
    rows=[]
    for h in (720,1080):
        seated=next(s for s in load(pilots/'shipping'/str(h)/'phase-125.json')['presentationMetrics']['samples'] if s['file']=='c03-cockpit.png')
        image_row=next(i for i in load(pilots/'visual-review.json')['images'] if i['state']=='c03-cockpit' and i['height']==h)
        rows.append((f'seated-{h}', Path(image_row['path']), image_row['sha256'], np.array(seated['camera'])-[0,0,98.5], [0,0,0],76))
    rows.append(('approach-720',approach_folder/'approach.png',load(approach_folder/'originals.json')['approach.png'],
                 triplet(approach['camera'])-[0,0,98.5],triplet(approach['rotation']),approach['fov']))
    result={}
    for name,path,expected,eye,angles,fov in rows:
        assert hashlib.sha256(path.read_bytes()).hexdigest()==expected
        original=Image.open(path).convert('RGB')
        scale=4
        high_size=tuple(k*scale for k in original.size)
        def shape(verts):
            pos,depth=project(verts,eye,angles,original.size,fov)
            return [tuple(p) for p in np.rint(pos*scale).astype(int)],depth
        masks=[]
        for vertices in (active,housing):
            mask=Image.new('1',high_size)
            ImageDraw.Draw(mask).polygon(shape(vertices)[0],fill=1)
            masks.append(np.asarray(mask))
        overlay=Image.new('RGBA',high_size)
        draw=ImageDraw.Draw(overlay)
        for (points,depth),tone in sorted(((shape(v),c) for v,c in surfaces),key=lambda x:-x[0][1]):
            draw.polygon(points,fill=(*tone,255))
        covered=np.asarray(overlay)[:,:,3]>0
        result[name]=dict(realFrame=str(path),sha256=expected,eye=eye.tolist(),projectedAreaPx=float(covered.sum()/scale**2),
                          overlapsActiveDisplayPx=float((covered&masks[0]).sum()/scale**2),
                          outsideFrontHousingPx=float((covered&~masks[1]).sum()/scale**2),
                          activeCorners=project(active,eye,angles,original.size,fov)[0].round(2).tolist())
        original.paste(overlay.resize(original.size,Image.Resampling.LANCZOS),mask=overlay.getchannel('A').resize(original.size,Image.Resampling.LANCZOS))
        original.save(out/f'{name}-design.png')
    (out/'projection.json').write_text(json.dumps(dict(views=result,hoodDepthCm=4,sheetCm=.35,
        method='CPU 4x4 projection on Shipping photographs. Flat illustrative tones. Active-screen overlap is a projected upper bound; no scene depth, lighting or shadow simulation.'),indent=2),encoding='utf-8')
    print(json.dumps(result))


if __name__=='__main__':
    main()
