"""Compare only the tank, with the same berth camera, in full frames and an unscaled crop."""
import sys
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from crew_module_review import game,out,released
from north_drift import xyz


def compare(height,cheeks=False):
    run=(out/'cheeks' if cheeks else out)/str(height)
    ref=(out/'720' if cheeks else out/'reference-photo') if height==720 else released/f'terminal/shipping/{height}'
    images=[]
    samples=[]
    originals=[]
    for folder in (ref,run):
        m=game.read(folder/'phase-108.json')['presentationMetrics']
        assert m['passed'] and m['arrived'] and m['manualAndResume'] and m['reason']=='returned to hub'
        s=next(s for s in m['samples'] if s['file']=='berth-wide.png')
        p=folder/s['file']
        images.append(Image.open(p).convert('RGB'))
        assert images[-1].size==(height*16//9,height)
        samples.append(s)
        originals.append(dict(file=str(p),sha256=game.digest(p)))
    a,b=samples
    for field in ('fov','exposure','siteRoot'):assert a[field]==b[field]
    assert np.allclose(xyz(a['siteCameraCm']),xyz(b['siteCameraCm']),rtol=0,atol=.02)
    assert np.allclose(xyz(a['rotation']),xyz(b['rotation']),rtol=0,atol=.001)
    delta=np.abs(np.asarray(images[0],dtype=np.int16)-np.asarray(images[1],dtype=np.int16)).max(2)
    scale=height/720
    stats={}
    for name,box in [('tank',(635,158,719,244)),('head',(666,162,716,235)),('mount',(636,200,696,243))]:
        x,y,X,Y=(round(v*scale) for v in box)
        local=delta[y:Y,x:X]
        stats[name]=dict(box=[x,y,X,Y],over12=int((local>12).sum()),over24=int((local>24).sum()),
                         max=int(local.max()),pixels=int(local.size))
    font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',21)
    captions=(('作者候选' if cheeks else '既有最高档') if height==720 else '桌面 MAIN615',
              '鞍座侧板复用舱板材质' if cheeks else '浅弧封头与鞍座')
    for view,box in [('detail',(487,71,789,268)),('full',(0,0,1280,720))]:
        crop=tuple(round(v*scale) for v in box)
        pair=[im.crop(crop) for im in images];w,h=pair[0].size
        board=Image.new('RGB',(2*w,h+35),'#141a22')
        d=ImageDraw.Draw(board)
        for i,(im,label) in enumerate(zip(pair,captions)):
            board.paste(im,(i*w,35));d.text((i*w+8,3),label,font=font,fill='#ede9dd')
        board.save(run/('compare-'+view+'.jpg'),quality=94,subsampling=0)
    game.write(run/'comparison.json',dict(baseline=('author' if cheeks else 'shared LOD0') if height==720 else 'desktop LOD2',originals=originals,
        measurements=stats,camera=b,build=game.read(run/'captures.json')['clientSha256']))
    print(stats)

if __name__=='__main__':compare(int(sys.argv[1]),'--cheeks' in sys.argv[2:])
