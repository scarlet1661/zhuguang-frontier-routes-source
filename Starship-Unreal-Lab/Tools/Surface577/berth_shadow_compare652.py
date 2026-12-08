"""Use fixed hull/deck samples and a restored frame to separate lighting from temporal noise."""
from PIL import Image,ImageDraw
import numpy as np
from berth_light652 import out,normal,read,write,ref


def compare(h):
    folder=out/str(h); source=read(folder/'phase-108.json')['presentationMetrics']['samples']
    frames=[Image.open(folder/r['file']).convert('RGB') for r in source]
    imgs=[np.asarray(im,dtype=float) for im in frames]; scale=h/720
    previous=normal.parents[1]/f'terminal/shipping/{h}/orbit-feet.png'
    old=read(previous.parent/'phase-108.json')['presentationMetrics']['samples'][0]
    assert all(old[k]==source[0][k] for k in ('eye','rot','fov'))
    assert read(folder/'status.json')['passed'] and all(ref(folder/r['file'])['sha256']==read(folder/'originals.json')[r['file']] for r in source)
    # Regions specified on the published baseline, before looking at any test frame.
    regions={
      'outerShadowOnPortApron':[(220,464),(342,439),(370,453),(337,484),(238,487)],
      'underForeFoot':[(526,468),(552,470),(584,466),(583,475),(540,481),(514,476)],
      'darkLowerHull':[(395,422),(480,412),(493,431),(403,442)],
      'midPaintedHull':[(573,335),(728,325),(732,346),(570,357)],
      'litApron':[(75,515),(148,515),(148,540),(75,540)],
    }
    stats={}
    for name,pts in regions.items():
        mask=Image.new('1',frames[0].size)
        ImageDraw.Draw(mask).polygon([(round(x*scale),round(y*scale)) for x,y in pts],fill=1)
        use=np.asarray(mask,dtype=bool)
        stats[name]=[]
        for row,a in zip(source,imgs):
            rgb=a[use];delta=np.abs(rgb-imgs[0][use]).max(1)
            stats[name].append(dict(file=row['file'],medianDisplayedLuma=round(float(np.median(rgb@np.array([.2126,.7152,.0722]))),2),
                                    changedAbove12=int((delta>12).sum()),pixels=len(delta)))
    for i,label in [(1,'shadowless'),(2,'aligned')]:
        pair=Image.new('RGB',(800,602))
        for k,im in enumerate([frames[0],frames[i]]):
            box=tuple(round(n*scale) for n in (150,238,1110,598))
            pair.paste(im.crop(box).resize((800,300),Image.Resampling.LANCZOS),(0,302*k))
        pair.save(out/f'{label}-{h}.jpg',quality=94)
    write(folder/'comparison.json',dict(originals=[ref(folder/r['file']) for r in source],cameraSource=ref(previous),
          samples=source,displayLumaRegions=stats,regionPolygonsIn720p=regions))
    print({k:[s['medianDisplayedLuma'] for s in v] for k,v in stats.items()})


if __name__=='__main__':
    import sys
    compare(int(sys.argv[1]))
