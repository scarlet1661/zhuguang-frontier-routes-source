"""Normal Haven berth with the centre stripe seated below the unmodified K01 lift."""
from pathlib import Path
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from berth_panels653 import L,ref,read,write,xyz,ue_basis

sys.path.insert(0,str(L/'Tools/RockStation613'))
from beacon_distance671 import build

ev=L/'Automation/Evidence'
out=ev/'LiftPlate678/stripe'
seed=ev/'Crew368/shipping/720/crew368-state-107.json'


def capture(height):
    from candidate_review import game, observe_stop_request
    observe_stop_request()
    b=read(out/'build.json')
    binary=out/b['binary']
    assert b['hostRestored'] and b['baseContent']==665 and ref(binary)['sha256']==b['sha256']
    game.capture('Canopy657',binary=binary,folder=out/str(height),height=height,seed=seed,base_version=665,base_content_only=True)


def review(height):
    before=ev/f'Canopy657/terminal/shipping/{height}'
    after=out/str(height)
    receipt=read(after/'captures.json')
    name='haven-glass.png'
    pair=[before/name,after/name]
    refs=[ref(p) for p in pair]
    assert refs[0]['sha256']==read(before/'originals.json')[name] and refs[1]['sha256']==receipt['images'][name]
    samples=[read(folder/'phase-108.json')['presentationMetrics']['samples'][0] for folder in (before,after)]
    assert samples[0]==samples[1]
    # The intervening isolated source-probe also rendered the original plate with measured exposure.
    control=ev/f'LiftPlate678/{height}'
    same=read(control/'phase-108.json')['presentationMetrics']['samples'][0]
    assert np.array_equal(xyz(same['eye']), xyz(samples[0]['eye']))
    assert np.array_equal(xyz(same['rot']), xyz(samples[0]['rotation']))
    assert same['fov'] == samples[0]['fov']
    raw=[Image.open(p).convert('RGB') for p in pair]
    arrays=[np.asarray(im,dtype=np.int16) for im in raw]
    ctrl=np.asarray(Image.open(control/'stock.png').convert('RGB'),dtype=np.int16)
    w,h=raw[0].size;cam=samples[0];eye=xyz(cam['eye']); axes=ue_basis(xyz(cam['rotation']))
    f=w/2/np.tan(np.deg2rad(cam['fov']/2))
    xx0,yy0,xx1,yy1=[round(t*h/720) for t in (470,425,653,542)]
    sl=np.s_[yy0:yy1,xx0:xx1]
    yy,xx=np.mgrid[yy0:yy1,xx0:xx1]
    rays=axes[0]+((xx[...,None]+.5-w/2)*axes[1]-(yy[...,None]+.5-h/2)*axes[2])/f
    p=eye+rays*((-162.3-eye[2])/rays[...,2:3])
    paint=abs(p[...,0])<2.1
    inside=(p[...,1]>574)&(p[...,1]<714)
    outside=(p[...,1]>750)&(p[...,1]<825)
    delta=np.max(abs(arrays[0][sl]-arrays[1][sl]),axis=2)
    agreement=np.max(abs(ctrl[sl]-arrays[0][sl]),axis=2)
    measures={}
    for label,reg in [('underDeck',inside&paint),('exposed',outside&paint),('besideStripe',inside&(abs(p[...,0])>7)&(abs(p[...,0])<15))]:
        assert reg.any()
        measures[label]=dict(samples=int(reg.sum()),medianRgbDifference=float(np.median(delta[reg])),
                             stockControlDifference=float(np.median(agreement[reg])),over8=int((delta[reg]>8).sum()))
    # Compare a line centre with two flanks at the same distance along the floor.
    # Project over the trimmed deck away from guardposts; the exterior continues forward.
    profiles={}
    for label,distances in [('underDeck',np.arange(582,711,2)),('exposed',np.arange(760,824,2))]:
        values=[]
        for im,z in zip(arrays,(-162.3,-163.3)):
            row=[]
            for y in distances:
                points=np.array([[x,y,z] for x in (-12,0,12)])
                campts=(points-eye)@axes.T
                uv=[w/2,h/2]+campts[:,1:]*[f,-f]/campts[:,:1]-.5
                ix,iy=np.floor(uv).astype(int).T
                tx,ty=(uv-np.floor(uv)).T
                lum=lambda x,y:im[y,x]@[.2126,.7152,.0722]
                light=(1-ty)*((1-tx)*lum(ix,iy)+tx*lum(ix+1,iy))+ty*((1-tx)*lum(ix,iy+1)+tx*lum(ix+1,iy+1))
                row.append((light[0]+light[2])/2-light[1])
            values.append(round(float(np.median(row)),2))
        profiles[label]=values
    crop=(xx0,yy0,xx1,yy1)
    tw,th=xx1-xx0,yy1-yy0
    board=Image.new('RGB',(2*tw+5,th+26),'#192128');draw=ImageDraw.Draw(board)
    font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',15)
    for i,caption in enumerate(('现装货梯','地坪线降至 2 mm')):
        board.paste(raw[i].crop(crop),(i*(tw+5),26));draw.text((i*(tw+5)+3,3),caption,font=font,fill='white')
    board.save(after/'stripe-comparison.png')
    write(after/'stripe-review.json',dict(source=refs,measurements=measures,medianFlankMinusCentreLuma=profiles,camera=cam,
        scope='Source masks from the centre of the 7 cm floor stripe; same ship berth, geometry and camera.'))
    print(measures,profiles)


if __name__=='__main__':
    if sys.argv[1]=='build':build(out,665)
    elif sys.argv[1]=='capture':capture(int(sys.argv[2]))
    else:review(int(sys.argv[2]))
