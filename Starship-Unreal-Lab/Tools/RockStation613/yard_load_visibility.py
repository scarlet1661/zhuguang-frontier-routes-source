"""Measure the hypothetical 2 m load in recorded views, including occlusion by the box stacks."""
from itertools import product
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from yard_stack_detail import current, digest, evidence, first_hits, lab, read, ue_basis, unpack, xyz


def main():
    source = lab.parent/'Starship-Interior/artifacts/gameplay-art/ART-WORLD-11-belt-mine-worksite-v1/analysis-yard-crane-reach-p0/data/move.json'
    move = read(source)
    reach = read(current/'reach-engineering.json')
    assert digest(source) == reach['package']['verifiedContents']['data/move.json']
    size = np.array(move['hoisted']['load'])
    corners = np.array(list(product(*[(-s/2,s/2) for s in size[:2]],(0,size[2]))))
    sides = ((0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3))
    cube = corners[[triangle for a,b,c,d in sides for triangle in ((a,b,c),(a,c,d))]]
    states = {}
    for action in ('pick','place'):
        row = move[action]
        for name,z in [('surface',row['surfaceZ']),('raised',move['hoisted']['loadBottomZ'])]:
            states[action+'-'+name] = cube + [*row['hookXY'],z]
    scope = read(current/'scope.json')
    lod = scope['lods']['2']
    fbx = Path(lod['file'])
    obj = fbx.parent.parent/'obj'/fbx.with_suffix('.obj').name
    assert digest(fbx)==lod['sha256'] and digest(obj)==lod['objSHA']
    tags = []
    for line in obj.read_text().splitlines():
        if line.startswith('g '):
            group = line.split()[1]
        elif line.startswith('f '):
            tags.append(group)
    raw = unpack(fbx)['tris']
    assert len(raw)==len(tags)
    stacks = raw[[g.startswith('stack_') for g in tags]][:,:,[1,0,2]]/100 + np.array(scope['row']['locationUeCm'])/100
    assert len(stacks)>0
    records = {}
    for folder in [current/'normal-r2/shipping/720',evidence/'Access698/normal/shipping/720/mine']:
        receipt = read(folder/'captures.json')
        for shot in receipt['samples']:
            name = shot['file']
            if name=='mouth-stock.png':
                continue
            path = folder/name
            assert digest(path)==receipt['images'][name]
            eye = xyz(shot['siteCameraCm'])/100
            axes = ue_basis(xyz(shot['rotation'])) @ ue_basis(xyz(shot['siteRoot'].split('|')[1])).T
            focal = 640/np.tan(np.deg2rad(shot['fov']/2))
            with Image.open(path) as original:
                board = original.convert('RGB')
            assert board.size==(1280,720)
            draw = ImageDraw.Draw(board)
            measurements = {}
            for label,tris in states.items():
                local = (tris.reshape(-1,3)-eye) @ axes.T
                assert local[:,0].min()>0
                xy = [640+focal*local[:,1]/local[:,0],360-focal*local[:,2]/local[:,0]]
                x,y = xy
                bounds = [int(np.floor(x.min())),int(np.floor(y.min())),int(np.ceil(x.max())),int(np.ceil(y.max()))]
                x0,y0,x1,y1 = bounds
                xs = np.arange(max(0,x0),min(1280,x1))+.5
                ys = np.arange(max(0,y0),min(720,y1))+.5
                row = dict(bounds=bounds,footprintPixels=0,clearOfStacksPixels=0)
                if len(xs) and len(ys):
                    depth,*_ = first_hits({'load':tris},eye,axes,focal,xs,ys,720)
                    blocked,*_ = first_hits({'stacks':stacks},eye,axes,focal,xs,ys,720)
                    row.update(footprintPixels=int(np.isfinite(depth).sum()),clearOfStacksPixels=int((depth < blocked-1e-6).sum()))
                    color = '#49dac6' if row['clearOfStacksPixels'] else '#ffb457'
                    draw.rectangle(bounds,outline=color)
                    draw.text((x0,y1+2),label,fill=color,stroke_width=1,stroke_fill='black')
                measurements[label] = row
            records[name] = dict(source=str(path),sha256=receipt['images'][name],poses=measurements)
            if name in ('mouth.png','approach-near.png'):
                board.save(current/('load-projection-'+name))
    result = dict(method='720p pixel centres. Only stationary stacks are depth-tested. Marked boxes show the projected envelope even when occluded. Counts are upper bounds before other structures, player ship, HUD and illumination.',stackTriangles=len(stacks),moveSHA=digest(source),views=records)
    (current/'load-visibility.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    for view,entry in records.items():
        print(view,[(k,r['footprintPixels'],r['clearOfStacksPixels']) for k,r in entry['poses'].items()])


if __name__=='__main__':
    main()
