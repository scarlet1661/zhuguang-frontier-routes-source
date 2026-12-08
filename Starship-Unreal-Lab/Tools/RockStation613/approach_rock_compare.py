"""Match the actual inbound view and distinguish C00 from its unchanged foreground stones."""
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from approach_rock import game, out, release
from north_drift import xyz


def compare(height, trial):
    base=release/f'terminal/shipping/{height}'
    mask_file=out/'c00-mask-720.png'
    assert game.digest(mask_file)==game.read(out/'scope.json')['maskSHA']
    cameras=[]
    images=[]
    originals=[]
    for folder in (base,trial):
        route=game.read(folder/'phase-108.json')['presentationMetrics']
        assert route['passed'] and route['photoSurface'] and route['manualAndResume'] and route['reason']=='returned to hub'
        cam=next(s for s in route['samples'] if s['file']=='approach-far.png')
        cameras.append(cam)
        path=folder/cam['file']
        image=Image.open(path).convert('RGB')
        assert image.size==(height*16//9,height)
        images.append(image)
        originals.append(dict(path=str(path),sha256=game.digest(path)))
    a,b=cameras
    for k in ('fov','exposure','siteRoot'):assert a[k]==b[k],k
    for k,tol in [('rotation',.001),('siteCameraCm',.02)]:
        assert np.allclose(xyz(a[k]),xyz(b[k]),atol=tol,rtol=0),k
    mask=np.asarray(Image.open(mask_file).resize(images[0].size,Image.Resampling.NEAREST))>0
    diff=np.abs(np.asarray(images[0],dtype=np.int16)-np.asarray(images[1],dtype=np.int16)).max(2)
    stats=dict(height=height,originals=originals,maskPixels=int(mask.sum()),
               changedOver12=int((diff[mask]>12).sum()),medianDelta=float(np.median(diff[mask])))
    game.write(trial/'c00-comparison.json',stats)
    box=tuple(round(k*height/720) for k in (247,12,491,250))
    font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',19)
    for filename,pics in [('approach-detail.jpg',[im.crop(box) for im in images]),
                          ('approach-pair.jpg',[im.resize((800,450), Image.Resampling.LANCZOS) for im in images])]:
        w,h=pics[0].size
        board=Image.new('RGB',(w*2+4,h+36),'#181e22')
        pen=ImageDraw.Draw(board)
        for i,(im,cap) in enumerate(zip(pics,['MAIN618 · 现装','C00 · 实拍对照'])):
            x=i*(w+4)
            board.paste(im,(x,36));pen.text((x+7,3),cap,font=font,fill='white')
        board.save(trial/filename,quality=94,subsampling=0)
    print(stats)


if __name__=='__main__':
    from pathlib import Path
    compare(int(sys.argv[1]),Path(sys.argv[2]).resolve())
