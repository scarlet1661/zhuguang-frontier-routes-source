"""Pair unscaled Shipping screenshots with their camera- and hash-matched originals."""
import argparse
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFont
from candidate_review import game
from mouth624_review import same_view
from whole_rock_berth_shadow import measure


def assemble(sha, berth_only=False):
    root = game.lab / 'Automation/Evidence/DriftCut719/whole-motherrock'
    private = root / 'private-import' / sha
    target = private / ('berth-first-review' if berth_only else 'review')
    target.mkdir(exist_ok=True)
    index = game.read(root / 'whole-rock-review-cameras.json')['stockViews']
    voyage_stock = game.read(root / 'desktop-stock/baseline.json')['resolutions']
    font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 21)
    labels = {'approach-near':'进港','berth-wide':'泊位','rear-underside':'背面','approach-shoulder':'斜上方','approach-far':'远景进港'}
    if berth_only:
        labels = {'berth-wide': labels['berth-wide']}
    pairs, excluded = {}, {}
    for h in (720,1080):
        for name,label in labels.items():
            exterior = name in ('approach-shoulder','rear-underside')
            if exterior:
                stock=index[str(h)][name]
                baseline,= [r for r in game.read(root/stock['source'])['frames'] if r['sample']['file']==name+'.png']
                png,=(root/'exterior-pair').glob(f'*/{sha}/{h}/{name}.png')
            else:
                baseline=voyage_stock[str(h)]['frames'][name+'.png']
                # Use the observer that captures the indexed simulation positions;
                # retain the earlier missed-frame run for diagnosis only.
                observer=root/'voyage-build/stock-positions/WayfarerCavern613Audit.inl'
                build=game.read(root/'voyage-build/721'/game.digest(observer)[:10]/'build.json')
                png=private/'voyage'/build['sha256'][:10]/'stock-clock'/str(h)/(name+'.png')
            old=game.lab/baseline['path']
            capture=game.read(png.parent/'captures.json')
            phase=game.read(png.parent/'phase-108.json')
            metrics=phase['presentationMetrics']
            assert phase['passed'] and phase['actualPackagedClient']
            assert metrics['berthRockPath']==game.read(private/'reopen.json')['asset']+'.SM_MotherRock'
            s,=[s for s in metrics['samples'] if s['file']==png.name]
            assert game.digest(old)==baseline['sha256'] and game.digest(png)==capture['images'][png.name]
            try:
                same_view(baseline['sample'],s)
            except ValueError as err:
                if name!='approach-far': raise
                excluded[f'{name}-{h}']=str(err)
                continue
            with Image.open(old) as left, Image.open(png) as right:
                assert left.size==right.size==(h*16//9,h)
                w=left.width
                sheet=Image.new('RGB',(2*w,h+37),(20,22,26))
                d=ImageDraw.Draw(sheet)
                for i,(im,side) in enumerate(((left,'改前'),(right,'整岩候选'))):
                    sheet.paste(im,(i*w,37))
                    d.text((i*w+12,3),f'{label}  ·  {side}  ·  {h}p',font=font,fill='white')
                sheet.save(target/f'{name}-{h}.png')
                diff=np.asarray(ImageChops.difference(left.convert('RGB'),right.convert('RGB')))
            pairs[f'{name}-{h}']=dict(stock=str(old),candidate=str(png),stockSHA=baseline['sha256'],
                candidateSHA=capture['images'][png.name],camera=s['siteCameraCm'],rotation=s['rotation'],
                fov=s['fov'],exposure=s['exposure'],pixelsChangedOver12=int((diff.max(axis=2)>12).sum()))
    game.write(target/'pairs.json',dict(sourceSHA=sha,pairs=pairs,unpairedFar=excluded))
    measure(target/'pairs.json')
    print(target)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('sha')
    parser.add_argument('--berth-only', action='store_true',
                        help='Review the voyage berth frames before commissioning the exterior captures.')
    args = parser.parse_args()
    assemble(args.sha, args.berth_only)
