"""Compare wall removal with the restored-wall repeat in both predicted windshield regions."""
import numpy as np
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from pane_wall642 import out,validate
from diagnose import read,ref,write,sha
from canopy636 import xyz


def main():
    folder=out/'720'
    report=read(folder/'phase-108.json')
    validate(report)
    assert read(folder/'status.json')['passed']
    by_file=read(folder/'originals.json')
    study=read(out/'hangar-paths.json')
    view=next(v for v in study['views'] if v['yawOffset']==-5)
    row=report['presentationMetrics']['samples'][0]
    assert np.allclose(xyz(row['eye']),xyz(view['eye']),atol=.01,rtol=0)
    assert np.allclose(xyz(row['rotation']),xyz(view['rotation']),atol=.01,rtol=0)
    world=read(Path(study['world']['path']))
    panel=next(p for p in world['parts'] if p['id']=='wpart_00329')
    assert np.allclose(xyz(row['wallLocation']),panel['origin'],atol=.1,rtol=0)
    assert row['wall'].endswith('batch_002_wpart_00329') and row['fov']==view['fov']
    files=[folder/row['file'] for row in report['presentationMetrics']['samples']]
    assert all(sha(p)==by_file[p.name] for p in files)
    first,off,last=[np.asarray(Image.open(p).convert('RGB'),dtype=float) for p in files]
    regions=np.asarray(Image.open(out/'wall-regions.png'))
    assert regions.shape==first.shape[:2]==(720,1280)
    remove=np.abs(off-(first+last)*.5).mean(2)
    noise=np.abs(first-last).mean(2)
    region=regions>0
    yy,xx=np.nonzero(region)
    near=np.zeros_like(region)
    near[yy.min()-12:yy.max()+13,xx.min()-12:xx.max()+13]=True
    areas={'reflectedPanel':regions==1,'reflectedBackgroundWall':regions==2,
           'adjacent':near&~region,'restOfFrame':~near}
    measured={}
    for name,pixels in areas.items():
        values=remove[pixels]
        measured[name]=dict(n=len(values),meanAbsRGB=float(values.mean()),p95=float(np.percentile(values,95)),
                  restoredRepeatMean=float(noise[pixels].mean()),exceeds12=int((values>12).sum()))
    assert measured['reflectedPanel']['n']==894 and measured['reflectedBackgroundWall']['n']==1766
    write(out/'wall-response.json',dict(originals=[ref(p) for p in files],mask=ref(out/'wall-regions.png'),areas=measured,
          receipt=ref(folder/'phase-108.json'),scope='Absolute RGB differences at 720p, predicted source pane includes foreground occluders. Control is the same wall restored in the third frame.'))
    board=Image.open(files[0]).convert('RGB')
    d=ImageDraw.Draw(board);d.rectangle((xx.min()-2,yy.min()-2,xx.max()+2,yy.max()+2),outline='#e2bf68',width=1)
    font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',18)
    d.text((22,67),'原玻璃 · 黄色框为前窗测量区域',font=font,fill='white',stroke_width=1,stroke_fill='black')
    board.save(out/'measured-view.jpg',quality=93)
    print(measured)


if __name__=='__main__':
    main()
