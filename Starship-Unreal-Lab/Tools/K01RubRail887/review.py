from pathlib import Path
import json
import sys
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01Boarding843 import review as plate
from K01NoseCheek883.review import capture,digest
BASE='K01SillReturn886'
out=plate.EVIDENCE/HERE.name
def main():
    package=Path(plate.read(out/'selected-assets.json')['directory'])
    recipe=plate.read(package/'recipe.json')
    assert all(digest(HERE/'model'/(k+'.fbx'))==v['sha256'] for k,v in recipe['rows'].items())
    assert digest(package/'mounted/files.json')==plate.read(out/'playable.json')['bundleSha256']
    before,after=capture(BASE),capture(HERE.name)
    plate.OUT=out/'review'
    plate.OUT.mkdir(exist_ok=True)
    report={}
    for h in (1080,720):
        folders=[v/str(h) for v in (before,after)]
        a,b=[plate.read(p/'captures.json') for p in folders]
        assert a['clientSha256']==b['clientSha256']
        for p in folders:
            receipt=plate.read(p/'phase-110.json')
            assert receipt['actualPackagedClient'] and not receipt['personalSaveAccessed'] and receipt['passed']
        for name in ['haven-glass.png','stern-whole.png']:
            pair=[next(s for s in q['samples'] if s['file']==name) for q in [a,b]]
            assert all(pair[0][k]==pair[1][k] for k in ['camera','rotation','fov','exposure'])
            images=[plate.original(p/name) for p in folders]
            diff=np.max(np.abs(np.asarray(images[0],int)-np.asarray(images[1],int)),axis=2)>12
            report[str(h)+'/'+name]={'before':digest(folders[0]/name),'after':digest(folders[1]/name),'changed':int(diff.sum()),'camera':pair[1]['camera'],'exposure':pair[1]['exposure']}
            if name=='haven-glass.png':
                for desc,roi in [('fore',(650,392,945,459)),('shoulder',(287,384,536,436))]:
                    x,y,r,bottom=[round(v*h/720) for v in roi]
                    val=int(diff[y:bottom,x:r].sum())
                    assert val>25
                    report[str(h)+'/'+name][desc]=val
    ref=plate.original(plate.REFERENCE)
    a,b=[plate.original(p/'1080/haven-glass.png') for p in (before,after)]
    def triple(name,refbox,box,size):
        plate.board(name,[('选定原图 · 设计参考',ref.crop(refbox)),('MAIN886 · 改前实拍',a.crop(box)),('MAIN887 · 改后实拍',b.crop(box))],size,3)
    triple('rail-reference.jpg',(836,493,1252,630),(953,557,1440,718),(534,177))
    triple('shoulder-reference.jpg',(365,480,707,588),(412,548,826,679),(486,156))
    plate.board('whole-reference.jpg',[(label,im.crop(box)) for label,im,box in [
        ('选定原图 · 设计参考',ref,(305,340,1405,685)),('MAIN886 · 改前实拍',a,(345,352,1600,794)),('MAIN887 · 改后实拍',b,(345,352,1600,794))]],(870,298),1)
    plate.board('stern-pair.jpg',[(label,plate.original(p/'1080/stern-whole.png')) for label,p in [('尾斜 · MAIN886',before),('尾斜 · MAIN887',after)]],(715,402),2)
    plate.board('rail-clay.jpg',[(text,plate.original(plate.OUT/('clay-'+key+'.png'))) for text,key in [('登船侧 · 装配灰模','boarding-rail'),('另一舷尾斜 · 装配灰模','aft-rail')]],(550,328),2)
    (plate.OUT/'photo-check.json').write_text(json.dumps(report,indent=2))
    print(report)
if __name__=='__main__':main()
