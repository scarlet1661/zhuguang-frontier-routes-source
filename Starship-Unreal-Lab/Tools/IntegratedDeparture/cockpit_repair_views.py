"""Same-camera ordinary client inspection of the sill, brow returns and corrected console shoulders."""
import argparse
from cockpit_joint_views import FRONT
from cockpit_views import camera


DETAIL={
    'port-brow-end':([810,-49,167],[866,-88,130],60),
    'starboard-brow-end':([816,43,172],[869,82,139],60),
}
R10=('demist-service-clean','heels-clean')
GASPER={'starboard-gaspers':([634,128,166],[678,221.25,157],55)}
SIDEWALL={k:([611,-32,174],[611,-32+200*sign,174],123) for k,sign in (('look-port',-1),('look-starboard',1))}


def capture(revision):
    output=camera.helm.OUT/'craft-r14'/revision
    candidate=camera.load(camera.RELEASE/f'normal-{revision}/static.json')
    camera.JOINTS.update(DETAIL)
    camera.JOINTS.update(GASPER)
    camera.JOINTS.update(SIDEWALL)
    camera.JOINTS.update({key:value for key,value in FRONT.items() if value})
    names=list(DETAIL)
    if revision=='r14':
        names.extend([*R10,*FRONT,*GASPER,*SIDEWALL])
    result=camera.photograph(candidate,camera.helm.OUT/f'native-{revision}','haven',1080,names,output)
    if revision=='r14':
        camera.photograph(candidate,camera.helm.OUT/'native-r14','haven',720,list(GASPER),output)
    return result


def compare():
    from PIL import Image,ImageDraw,ImageFont
    font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',23)
    root=camera.helm.OUT/'craft-r14'
    current=root/'r14/haven/1080'
    records={}
    angles=[('starboard-screen-pillar','右舷 · 导航屏至窗柱'),
            ('port-screen-pillar','左舷 · 系统屏至窗柱'),('port-brow-end','左端收边'),
            ('starboard-brow-end','右端收边'),('demist-service-clean','除雾台与风挡下沿'),('heels-clean','脚槽与踏板'),
            ('starboard-gaspers','右壁两个风口'),('over-shoulder-clean','椅后整舱'),
            ('look-port','左舷内衬和防擦条'),('look-starboard','右舷内衬和防擦条')]
    for first in range(0,len(angles),2):
        board=Image.new('RGB',(1928,1160),(22,28,32));draw=ImageDraw.Draw(board)
        for row,(name,caption) in enumerate(angles[first:first+2]):
            if name in R10:original=camera.helm.OUT/'craft-r10/shipping/helm/haven/1080'
            elif name in DETAIL:original=root/'r13/haven/1080'
            elif name in GASPER:original=camera.helm.OUT/'craft-r12/shipping/haven/1080'
            elif name in SIDEWALL:original=camera.helm.OUT/'craft-r12/panorama/haven/1080'
            else:original=camera.helm.OUT/'craft-r13/r12/front/haven/1080'
            camps=[]
            for col,folder in enumerate((original,current)):
                receipt=camera.load(folder/'player-camera.json')
                p=folder/(name+'.png')
                samples=camera.load(folder/'phase-108.json')['presentationMetrics']['samples']
                s=next(v for v in samples if v['view']==name)
                camps.append(tuple(s[k] for k in ('eye','rotation','fov','seated','dock','cruise')))
                if camera.digest(p)!=receipt['screenshots'][p.name]:raise ValueError('Altered original photo '+str(p))
                x=col*964;y=row*580
                draw.text((x+8,y+2),('改前' if not col else '改后')+' · '+caption,font=font,fill='white')
                with Image.open(p) as im:board.paste(im.resize((960,540),Image.Resampling.LANCZOS),(x,y+37))
            if camps[0]!=camps[1]:raise ValueError('Two player perspectives differ: '+name)
            records[name]=[str(original/(name+'.png')),str(current/(name+'.png'))]
        board.save(root/('paired-'+angles[first][0]+'.jpg'),quality=95,subsampling=0)
    camera.write(root/'paired-photos.json',records)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('revision',choices=['r13','r14','compare'])
    rev=p.parse_args().revision
    if rev=='compare':compare()
    else:capture(rev)
