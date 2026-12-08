"""Build independent, periodic PBR textures from the editable material coupons."""
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
from PIL import Image


def split(out):
    textures=out/'textures'
    plan=json.loads((out/'material-plan.json').read_text(encoding='utf8'))
    sources={channel:np.asarray(Image.open(textures/filename).convert('RGB')) for channel,filename in
             [('Color','T_K01NativeCoating.png'),('ORM','T_K01NativeORM.png'),('Normal','T_K01NativeNormal.png')]}
    mapping={}
    for code,material in plan.items():
        if material.get('glass') or material.get('emitMap'):continue
        row,col=divmod(material['tile'],16)
        maps={}
        for channel,source in sources.items():
            # Cropping away the bake gutter and reflecting the grain doubles its
            # period; UV scale 0.5 on the native side preserves its physical pitch.
            tile=source[row*128+4:row*128+124,col*128+4:col*128+124]
            # 128*2 is a legal mipped UE texture, unlike 120*2.
            tile=np.asarray(Image.fromarray(tile).resize((128,128),Image.Resampling.BILINEAR))
            right=tile[:,::-1].copy()
            if channel=='Normal':right[:,:,0]=255-right[:,:,0]
            top=np.concatenate((tile,right),axis=1)
            bottom=top[::-1].copy()
            if channel=='Normal':bottom[:,:,1]=255-bottom[:,:,1]
            bitmap=np.concatenate((top,bottom),axis=0)
            digest=sha256(bitmap.tobytes()).hexdigest()[:16]
            file=textures/f'T_Cabin{channel}_{digest}.png'
            if not file.exists():Image.fromarray(bitmap).save(file)
            maps[channel]=file.name
        mapping[code]=maps
    (out/'isolated-surfaces.json').write_text(json.dumps(mapping,indent=1),encoding='utf8')


if __name__=='__main__':
    import sys
    split(Path(sys.argv[1]))
