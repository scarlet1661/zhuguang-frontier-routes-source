"""Use the exact MAIN668 build and original trip, changing only its private view-distance scale."""
import sys
import numpy as np
from PIL import Image, ImageDraw
from review666 import game, out, seed
from candidate_review import observe_stop_request
from beacon664_compare import unpack, project

folder=out/'scale10-720'


def review():
    states=game.read(folder/'phase-108.json')['presentationMetrics']['samples']
    normal=out/'terminal/shipping/720'
    previous=game.read(normal/'phase-108.json')['presentationMetrics']['samples']
    assert [s['file'] for s in states]==[s['file'] for s in previous]
    source=next((game.lab.parent/'Starship-Interior/artifacts/gameplay-art').glob(
        'ART-WORLD-02-*/staging-p1/fbx/SM_W02_Relay_MastBeacons_C0_LOD2.fbx'))
    mesh=unpack(source)
    lens=mesh['tris'][mesh['slots']==1]
    rows=[r for r in game.read(out/'assembly-candidate.json')['pieces'] if r.get('nearVisualAsset')]
    results=[]
    panels=[]
    for actual,stock in zip(states[::2],states[1::2],strict=True):
        assert all(actual[k]==stock[k] for k in actual if k!='file')
        images=[Image.open(folder/s['file']).convert('RGB') for s in (stock,actual)]
        for row in rows:
            coords=project(lens,row,actual,images[0].size).reshape(-1,2)
            box=np.r_[np.floor(coords.min(0))-3,np.ceil(coords.max(0))+4].astype(int)
            crop=[img.crop(tuple(box)) for img in images]
            rgb=[np.asarray(c,dtype='int16') for c in crop]
            count=[int(((a[:,:,0]>175)&(a[:,:,0]-a[:,:,1]>45)).sum()) for a in rgb]
            results.append(dict(frame=actual['file'],lamp=row['id'],orangeStock=count[0],orangeCandidate=count[1],
                sourceSHA=[game.digest(folder/s['file']) for s in (stock,actual)]))
            panels.append((actual['file'].split('.')[0],row['id'].split('/')[-1],crop))
    board=Image.new('RGB',(510,272),'#20272b')
    draw=ImageDraw.Draw(board)
    draw.text((8,3),'View distance x10 | stock / candidate | 3x native pixels',fill='white')
    for i,(frame,lamp,crops) in enumerate(panels):
        x=(i%2)*255+8
        y=(i//2)*81+21
        draw.text((x,y),f'{frame} {lamp}',fill='#cbdae0')
        for j,c in enumerate(crops):
            board.paste(c.resize((3*c.width,3*c.height),Image.Resampling.NEAREST),(x+j*118,y+16))
    board.save(folder/'distant-lamps.png')
    game.write(folder/'scale-review.json',dict(client=game.read(out/'normal/plan.json')['normalExecutableSHA'],
        viewDistanceScale=10,scope='Only scalability distance factor changed in independent fixture; other quality settings held. Same-pose stock toggle within this run.',samples=results))
    print([(r['frame'],r['lamp'],r['orangeStock'],r['orangeCandidate']) for r in results])


if __name__=='__main__':
    if sys.argv[1]=='capture':
        observe_stop_request()
        game.capture('Beacon666',folder=folder,height=720,base_version=668,base_content_only=True,
                     seed=seed,view_distance_scale=10)
    else:
        review()
