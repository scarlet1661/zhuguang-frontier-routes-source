"""How much of the crusher top could be seen from the berth even with the gantry removed?"""
import json

import numpy as np
from PIL import Image, ImageDraw

from transfer659_sight import site
from yard_stack_detail import digest, evidence, first_hits, read, ue_basis, xyz


def main():
    scene,_,_ = site()
    crusher = scene['002']
    cap = crusher[np.all(np.isclose(crusher[:,:,2],35),axis=1)]
    prior = read(evidence/'Boulder019/inbound-sight.json')
    assert len(cap)==2
    assert np.allclose([cap.min((0,1)),cap.max((0,1))],prior['crusherTopBoundsM'])
    observations = {}
    out = evidence/'Boulder019'
    for height in (720,1080):
        folder = evidence/f'Access698/normal/shipping/{height}/mine'
        receipt = read(folder/'captures.json')
        shot, = [s for s in receipt['samples'] if s['file']=='berth-wide.png']
        image = folder/shot['file']
        assert digest(image)==receipt['images'][shot['file']]
        eye = xyz(shot['siteCameraCm'])/100
        axes = ue_basis(xyz(shot['rotation'])) @ ue_basis(xyz(shot['siteRoot'].split('|')[1])).T
        lens = height*8/9/np.tan(np.deg2rad(shot['fov']/2))
        q = (cap-eye) @ axes.T
        assert q[:,:,0].min()>0
        screen = np.stack([height*8/9+lens*q[:,:,1]/q[:,:,0],height/2-lens*q[:,:,2]/q[:,:,0]],axis=-1)
        low = np.floor(screen.min((0,1))).astype(int)
        high = np.ceil(screen.max((0,1))).astype(int)
        xs = np.arange(low[0],high[0])+.5
        ys = np.arange(low[1],high[1])+.5
        top,*_ = first_hits({'top':cap},eye,axes,lens,xs,ys,height)
        steel,*_ = first_hits({'gantry':scene['000']},eye,axes,lens,xs,ys,height)
        occupied = np.isfinite(top)
        surviving = top < steel
        widths = np.ptp(screen.reshape(-1,2),axis=0)
        a,b,c = np.moveaxis(screen,1,0)
        u,v = b-a,c-a
        area = float(np.abs(u[:,0]*v[:,1]-u[:,1]*v[:,0]).sum()/2)
        observations[height] = dict(source=str(image),sha256=digest(image),cameraCm=shot['siteCameraCm'],fov=shot['fov'],
            capProjectedAreaPx2=area,horizontalSpanPx=float(widths[0]),averageVerticalCoveragePx=area/float(widths[0]),
            maxPixelCentresInColumn=int(occupied.sum(0).max()),topPixelsWithoutGantry=int(occupied.sum()),
            topPixelsInFrontOfGantry=int(surviving.sum()),cropBounds=[*low.tolist(),*high.tolist()])
        if height==720:
            with Image.open(image) as original:
                board=original.convert('RGB')
            draw=ImageDraw.Draw(board)
            for tri in screen:
                points=list(map(tuple,tri))
                draw.line(points+[points[0]],fill='#62d9e1',width=1)
            board.save(out/'berth-top-projected-720.png')
    (out/'berth-top-projection.json').write_text(json.dumps(dict(
        description='Two-sided top area in isolation, plus existing display gantry occlusion. Image traces the hidden top on the ordinary original. Excludes other objects, HUD and temporal AA.',
        views=observations),indent=2)+'\n',encoding='utf-8')
    for height,row in observations.items():
        print(height,row['horizontalSpanPx'],row['averageVerticalCoveragePx'],row['topPixelsWithoutGantry'],row['topPixelsInFrontOfGantry'],row['maxPixelCentresInColumn'])


if __name__=='__main__':
    main()
