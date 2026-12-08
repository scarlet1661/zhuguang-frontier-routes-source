"""Index and crop the actual dock captures without writing inside either source."""
import numpy as np
from PIL import Image
from east_head651 import out,pkg,read,write,ref


def main():
    rays=read(out/'berth-rays.json')
    bounds=np.asarray(rays['projectedBounds720'])
    images=[];metrics=[]
    for h in (720,1080):
        dest=out/str(h); status=read(dest/'status.json'); receipt=read(dest/'phase-108.json')
        assert status['passed'] and receipt['passed'] and receipt['presentationMetrics']['restored']
        original=read(dest/'originals.json')
        for view in (['berth'] if h==720 else ['berth','deck']):
            a,b=[dest/f'{view}-{tag}.png' for tag in ('before','after')]
            for path in (a,b):
                imref=ref(path); assert imref['sha256']==original[path.name]
                images.append(dict(height=h,view=view,**imref))
            with Image.open(a) as old, Image.open(b) as new:
                assert old.size==new.size==(h*16//9,h)
                if view=='berth':
                    x0,y0,x1,y1=(bounds*h/720).round().astype(int).ravel().tolist()
                    rect=(x0,y0,x1+1,y1+1)
                    diff=np.abs(np.asarray(old.convert('RGB').crop(rect),dtype='int16')-np.asarray(new.convert('RGB').crop(rect),dtype='int16')).max(2)
                    metrics.append(dict(height=h,projectedRectPx=rect,changedAbove12=int((diff>12).sum())))
                    if h==720:
                        pair=Image.new('RGB',(640,2*160+2))
                        # 1:1 crops retain the visual scale of the 720p original.
                        for i,img in enumerate((old,new)):pair.paste(img.crop((0,80,640,240)),(0,162*i))
                        pair.save(out/'berth-before-after-720.png')
                if view=='deck':new.convert('RGB').resize((960,540),Image.Resampling.LANCZOS).save(out/'deck-1080-preview.jpg',quality=92)
    write(out/'originals-for-claude.json',dict(package=ref(pkg/'SHA256SUMS.txt'),images=images,
          sourceDepth=ref(out/'berth-rays.json'),imageChanges=metrics))
    print(metrics)


if __name__=='__main__':main()
