"""Reduce the cross-grain gloss on the two formed stainless heel plates.

Both slides have their own physical UV domain, 32.4 cm heel-to-toe. Only
the roughness mask varies here. Colour scratches, tangent relief, wear
envelope, occlusion, metallic reflectance and the pedal rubber all carry on.
"""
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image

NAMES=tuple(f'K01 pedals | worn heel slide {s}' for s in (-1,1))


def along_grain(mask, sigma):
    # Extend in the direction the boot travels, across the offending
    # transverse finish marks. The endpoints belong to a unique cut texture.
    width=max(4,round(4*sigma))
    ext=np.pad(mask,((0,0),(width,width)),mode='reflect')
    freq=np.fft.rfftfreq(ext.shape[1])[None,:]
    wave=np.exp(-2*np.pi**2*sigma**2*freq**2)
    return np.fft.irfft(np.fft.rfft(ext,axis=1)*wave,n=ext.shape[1],axis=1)[:,width:-width]


def prepare(base,target):
    base=Path(base);target=Path(target);target.mkdir(parents=True,exist_ok=True)
    table=json.loads((base/'material-plan.json').read_bytes())
    names={r['source']:'MI_'+k[2:]for k,r in table.items()}
    current=json.loads((base/'native-surface-bindings.json').read_bytes())
    result={}
    for name in NAMES:
        original=current[name]['ORM']
        with Image.open(base/'textures'/(original+'.png')) as im:
            source=np.asarray(im.convert('RGB'))
        rough=source[:,:,1].astype('float32')
        # 2.3 mm along the sliding direction. A quarter of the original
        # fine transverse scuff remains. Longitudinal brushing is not blurred sideways.
        sigma=.23/32.4*rough.shape[1]
        profile=along_grain(rough,sigma)
        new=source.copy()
        new[:,:,1]=np.rint(profile+.25*(rough-profile)).clip(0,255).astype('uint8')
        if not np.array_equal(new[:,:,[0,2]],source[:,:,[0,2]]):
            raise ValueError('Changed packed channels outside roughness')
        if abs(np.median(new[:,:,1])-np.median(rough))>1:
            raise ValueError('Underlying metal roughness moved')
        relative=np.std((new[:,:,1]-along_grain(new[:,:,1],sigma)))/np.std(rough-profile)
        if not .15<relative<.68:
            raise ValueError(('Unexpected cross-grain response',relative))
        identifier='T_K01_R20_Heel_ORM_'+hashlib.sha256(new.tobytes()).hexdigest()[:16]
        f=target/(identifier+'.png');Image.fromarray(new).save(f)
        result[name]={'instance':names[name],'maps':{'ORM':{'before':original,'after':identifier,'file':str(f.resolve()),
                                      'sha256':hashlib.sha256(f.read_bytes()).hexdigest()}}}
    return result


if __name__=='__main__':
    import argparse
    cmd=argparse.ArgumentParser(description=__doc__)
    cmd.add_argument('base',type=Path);cmd.add_argument('target',type=Path)
    a=cmd.parse_args();m=prepare(a.base,a.target)
    (a.target/'heel-mask-plan.json').write_text(json.dumps(m,indent=1),encoding='utf8')
    print({k:r['maps']['ORM']['after']for k,r in m.items()})
