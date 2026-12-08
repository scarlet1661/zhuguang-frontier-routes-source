"""Compare the accepted reference and both ordinary clients in the user's roof crop."""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01Nozzle832 import review as photo
from K01Roof839.review import BOARDING_ROOF, HIGH, raster_pair

OLD = photo.EVIDENCE/'K01Roof839'
REVISION = 'MAIN840r1' if '--r1' in sys.argv else 'MAIN840'
CASE = photo.EVIDENCE/('K01Roof840r1' if REVISION.endswith('r1') else 'K01Roof840')
OUT = CASE/'review'
LABELS = ['改前 · MAIN839 实拍','改后 · '+REVISION+' 实拍']


def grey_board():
    photo.OUT = OUT
    cells = [(label+' · '+kind,photo.picture(OUT/f'{angle}-{name}.png'))
             for angle,label in [('boarding','登船侧俯斜'),('roof','尾斜俯视')]
             for name,kind in [('assembly','装配灰模'),('parts','独立顶盖')]]
    photo.board('grey.jpg',cells,585,324,2)


def main():
    photo.OUT = OUT
    (before,after) = [folder/'shipping/after/1080' for folder in (OLD,CASE)]
    old_pins = photo.read(before/'inputs.json')
    pins = photo.read(after/'inputs.json')
    assert pins['seedSHA256']==old_pins['seedSHA256']
    recipe = photo.read(CASE/'assets'/pins['assetRecipe']/'overlay.json')
    launcher = photo.read(CASE/'playable.json')
    assert pins['mountedSHA256']==recipe['mountedSHA256']==launcher['bundleSha256']
    model_dir = HERE.parent/CASE.name/'model'
    hull = photo.sha(model_dir/'part_02484.fbx')
    assert photo.read(OUT/'clay.json')=={'part_02484':hull}
    assert recipe['parts']['part_02484']['fbxSHA256']==hull
    assert photo.sha(photo.REF)=='05ca4769ea0d7b1f1ff4948447e1f37ceb545d2ce36933ca4ded3eeeb4810f56'
    concept = photo.picture(photo.REF).resize((1920,1080),Image.Resampling.LANCZOS)
    facts = {}
    for shot in [photo.SIDE,HIGH]:
        a,b,record = raster_pair(before,after,shot,1080)
        facts[shot] = record
        if shot == photo.SIDE:
            photo.board('reference.jpg',[(s,frame.crop(BOARDING_ROOF)) for s,frame in
                        zip(['选定原图 · 设计参考',*LABELS],[concept,a,b])],910,169,1)
            photo.board('boarding.jpg',[(s,im.crop(photo.SIDE_ALL)) for s,im in zip(LABELS,[a,b])],980,332,1)
            record['lidEdgeProfile'] = dict(column=1150,firstRow=450,lastRow=495,
                       **{key:np.asarray(im.convert('L'))[450:496,1150].tolist()
                          for key,im in [('design',concept),('MAIN839',a),(REVISION,b)]})
            dark_band = {}
            edge_samples = [('design',concept),('MAIN839',a),(REVISION,b)]
            if REVISION.endswith('r1'):
                draft,cam,draft_source=photo.shipping(photo.EVIDENCE/'K01Roof840/shipping/after/1080',shot)
                assert cam==record['camera']
                record['draftForEdgeMeasurement']=draft_source
                edge_samples.insert(2,('MAIN840',draft))
            for key,im in edge_samples:
                counts = {}
                pixels = np.asarray(im.convert('L'))
                for x in (1150,1190,1200,1210,1220,1230,1240,1250):
                    counts[str(x)] = int(np.count_nonzero(pixels[458:503,x]<100))
                dark_band[key] = counts
            record['frontEdgeUnder100'] = dict(rowRange=[458,502],columns=dark_band)
            # Use the actual footprint of the near grate from its accepted, directly preceding client.
            with np.load(OLD/'review/boarding-groups.npz') as mesh_pixels:
                names=mesh_pixels['names'].tolist()
                ids=[i for i,name in enumerate(names) if name.startswith('starboard 07')]
                select=np.isin(mesh_pixels['mask'],ids)
                x,y=mesh_pixels['origin']
                h,w=select.shape
            box=(x,y,x+w,y+h)
            delta=np.max(np.abs(np.asarray(a.crop(box),dtype=np.int16)-np.asarray(b.crop(box),dtype=np.int16)),axis=2)
            record['grille'] = dict(coveredPixels=int(select.sum()),over12=int(np.sum(delta[select]>12)),
                                    medianAbsRGBChange=float(np.median(delta[select])))
        else:
            region = record['roofCrop']
            photo.board('roof-close.jpg',[(s,im.crop(region)) for s,im in zip(LABELS,[a,b])],1060,457,1)
    grey_board()
    result=dict(before='MAIN839',after=REVISION,sourceFBX=hull,referenceSHA256=photo.sha(photo.REF),
                reference=str(photo.REF),referenceCrop=BOARDING_ROOF,matchingCameras=facts,
                launcher=launcher['launcher'],installedOnDesktop=launcher['installedOnDesktop'])
    (OUT/'acceptance.json').write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding='utf-8')


if __name__=='__main__':
    main()
