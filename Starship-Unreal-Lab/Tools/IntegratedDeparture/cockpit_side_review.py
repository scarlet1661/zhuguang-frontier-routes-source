"""Photograph both normal side views and bind them to the approved R16 camera set."""
import argparse
from cockpit_repair_views import SIDEWALL,camera

ART=camera.helm.OUT
R16=ART/'craft-r16'
NORMAL=camera.RELEASE/'normal-r16'

def photograph():
    camera.JOINTS.update(SIDEWALL)
    camera.photograph(camera.load(NORMAL/'static.json'),ART/'native-r16','haven',1080,
        list(SIDEWALL),R16/'sidewalls')

def bind():
    from PIL import Image,ImageDraw,ImageFont
    previous=ART/'craft-r14/r14/haven/1080'; new=R16/'sidewalls/haven/1080'
    core=R16/'shipping/haven'; review={}
    native=camera.load(ART/'native-r16/cooked.json')['glbSHA256']
    sources=[core/'1080',core/'720',new]
    if {camera.load(d/'player-camera.json')['geometry'] for d in sources}!={native}:
        raise ValueError('These views must all show exactly the same native cockpit')
    for d in sources:
        record=camera.load(d/'player-camera.json')
        for name,sha in record['screenshots'].items():
            p=d/name
            if camera.digest(p)!=sha:raise ValueError('Altered original '+name)
            review[(d.name+'/'+name)]=dict(path=str(p),sha256=sha,receipt=str(d/'player-camera.json'))
    font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',25)
    def pose(where,name):
        sample=next(row for row in camera.load(where/'phase-108.json')['presentationMetrics']['samples'] if row['view']==name)
        return [sample[k] for k in ('eye','rotation','fov','seated','dock','cruise')]
    for name in SIDEWALL:
        if pose(previous,name)!=pose(new,name):raise ValueError('Mismatched view '+name)
        board=Image.new('RGB',(1928,580),(23,28,32));draw=ImageDraw.Draw(board)
        for i,d in enumerate((previous,new)):
            p=d/(name+'.png');raw=camera.load(d/'player-camera.json')
            if camera.digest(p)!=raw['screenshots'][p.name]:raise ValueError('Unverified source '+name)
            draw.text((964*i+8,2),'R14 改前' if i==0 else 'R16 改后',font=font,fill='white')
            with Image.open(p) as im:board.paste(im.resize((960,540),Image.Resampling.LANCZOS),(964*i,38))
        board.save(R16/(name+'-shipping-pair.jpg'),quality=96,subsampling=0)
    result=dict(passed=True,geometry=native,images=review,sourceCount=len(sources))
    camera.write(NORMAL/'final-camera-set.json',result)
    return result

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('action',choices=['photos','bind'])
    args=parser.parse_args()
    if args.action=='photos':photograph()
    else:bind()
