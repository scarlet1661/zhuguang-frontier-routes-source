"""Capture both forward console-to-wall joints and the adjacent cabin from grounded player positions."""
import argparse

from cockpit_views import camera


FRONT = {
    'starboard-screen-pillar': ([556.21,138.65,167.70], [646.19,167.98,135.40], 57),
    'port-screen-pillar': ([556.21,-138.65,167.70], [646.19,-167.98,135.40], 57),
    'over-shoulder-clean': None,
}

REAR = {
    'seat-track-clean': ([595,-62,92],[681,1,29],62),
    'overhead-shoulder-clean': ([593,-25,169],[657,-150,241],64),
    'seat-base-low': ([605,-75,60],[723,0,24],65),
    'reading-lamp-side': ([534,82,178],[591,125,242],60),
}

CHART = {'chart-latch-clean': ([606,-103,165],[540,-214,153],69)}

def shoot(revision, cameras=FRONT, group='front'):
    stage=camera.load(camera.RELEASE/f'normal-{revision}/static.json')
    native=camera.helm.OUT/('native-'+revision)
    if revision=='r13' and group=='rear':
        cameras={**cameras,**CHART}
    for name,v in cameras.items():
        if v: camera.JOINTS[name]=v
    return camera.photograph(stage,native,'haven',1080,list(cameras),
        camera.helm.OUT/'craft-r13'/revision/group)


def compare():
    from PIL import Image,ImageDraw,ImageFont
    rows={
        'front':[('starboard-screen-pillar','右舷 · 导航屏与窗柱'),('port-screen-pillar','左舷 · 系统屏与窗柱')],
        'rear':[('seat-base-low','座架下缘'),('reading-lamp-side','顶灯与顶衬')],
        'chart':[('chart-latch-clean','航图袋右侧 · 膨胀缝下端')],
    }
    root=camera.helm.OUT/'craft-r13'
    font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',24)
    for group,pairs in rows.items():
        src=[root/rev/group/'haven/1080' for rev in ('r12','r13')]
        if group=='chart':
            src[0]=root.parent/'craft-r11/shipping/helm/haven/1080'
            src[1]=root/'r13/rear/haven/1080'
        receipts=[camera.load(folder/'player-camera.json') for folder in src]
        if receipts[0]['geometry']==receipts[1]['geometry'] or receipts[0]['clientSHA256']!=receipts[1]['clientSHA256']:
            raise ValueError('Expected the same Shipping client photographing distinct installations')
        samples=[{s['view']:s for s in camera.load(folder/'phase-108.json')['presentationMetrics']['samples']} for folder in src]
        board=Image.new('RGB',(1928,580*len(pairs)),(22,28,32))
        draw=ImageDraw.Draw(board)
        for row,(name,caption) in enumerate(pairs):
            if any(samples[0][name][k]!=samples[1][name][k] for k in ('eye','rotation','fov','seated','dock','cruise')):
                raise ValueError('Two ordinary player cameras differ: '+name)
            for col,folder in enumerate(src):
                file=folder/(name+'.png')
                if camera.digest(file)!=receipts[col]['screenshots'][file.name]:
                    raise ValueError('Original changed: '+str(file))
                x,y=col*964,row*580
                draw.text((x+10,y+2),('改前' if col==0 else '改后')+' · '+caption,font=font,fill='white')
                with Image.open(file) as original:
                    board.paste(original.resize((960,540),Image.Resampling.LANCZOS),(x,y+38))
        board.save(root/(group+'-same-camera-shipping.jpg'),quality=95,subsampling=0)
        if group=='front':
            # Match the user's right-side crop; retain the 1080p pixels at native size.
            name='starboard-screen-pillar.png'
            area=(700,220,1190,1050)
            detail=Image.new('RGB',(988,868),(22,28,32))
            labels=ImageDraw.Draw(detail)
            for col,folder in enumerate(src):
                x=col*498
                labels.text((x+8,2),'改前' if col==0 else '改后',font=font,fill='white')
                with Image.open(folder/name) as original:
                    detail.paste(original.crop(area),(x,38))
            detail.save(root/'starboard-joint-original-pixels.jpg',quality=97,subsampling=0)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('revision',choices=('r12','r13','compare'))
    parser.add_argument('group',choices=('front','rear','chart'),default='front',nargs='?')
    args=parser.parse_args()
    if args.revision=='compare':
        compare()
    else:
        shoot(args.revision,{'front':FRONT,'rear':REAR,'chart':CHART}[args.group],args.group)
