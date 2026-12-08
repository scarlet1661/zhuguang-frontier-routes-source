"""Review two unaltered Shipping frames and their aft edge at the source pixel scale."""
import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01Keel927.review import sheet
from PIL import Image
from K01KeelEdge928.client import OUT,keel

def main():
    dest=OUT/'review'
    dest.mkdir(exist_ok=True)
    import K01Keel927.review as layout
    layout.DEST=dest
    for height in (720,1080):
        row=keel.game.read(OUT/f'result-{height}.json')
        assert Path(row['directory']).parent.name=='after-'+row['bundle']
        for view,label in [('fore','船腹斜前'),('aft','尾下斜视')]:
            paths=[Path(row[k])/(view+'-092.png') for k in ('before','directory')]
            if height==1080:
                sheet([(label+' · MAIN927',paths[0]),(label+' · 边缘细化',paths[1])],view+'-pair.jpg',960)
                if view=='aft':
                    for name,path in zip(('before','after'),paths):
                        with Image.open(path) as im:
                            assert im.size==(1920,1080)
                            im.crop((543,385,1455,894)).save(dest/(name+'-detail.png'))
                    sheet([(label+' · 原边缘',dest/'before-detail.png'),(label+' · 新收边',dest/'after-detail.png')],'aft-detail.jpg',912)
    sheet([('独立龙骨 · 边缘截面',dest/'clay-isolated.png'),('尾框接头',dest/'clay-aft-junction.png'),('机鼻接头',dest/'clay-nose-junction.png')],'clay-views.jpg',600)
if __name__=='__main__':main()
