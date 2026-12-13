"""Integrate light from two windscreen-visible patches of the cruise field.
The static phase table uses the actual authored, tileable L8 texture and the
UV scale of its FBX. At runtime no texture readback, timers or camera offsets.
"""
import hashlib, math
from pathlib import Path
from PIL import Image
import numpy as np

def profiles():
    f=Path(__file__).resolve().parents[3]/'Starship-Interior/artifacts/gameplay-art/ART-FLIGHT-01-flight-visuals-v1/staging-p1/textures/T_FX_SheathFlow.png'
    if hashlib.sha256(f.read_bytes()).hexdigest()!='2275c5d67fe95eb62c5e726b901c74d68a8d23b77751054be428ae2d01d70f4d':
        raise ValueError('unrecognised Field 01 texture')
    with Image.open(f) as src:
        assert src.mode=='L' and src.size==(256,256)
        tex=np.asarray(src,dtype=float)
    u=(np.arange(256)+.5)/256
    v=u[:,None]
    gauss=lambda x,s:np.exp(-.5*(((x+.5)%1-.5)/s)**2)
    def patch(a):
        strip=(tex@gauss(u-3*a/360,.026)).reshape(-1,1)
        weights=gauss(v-.24-np.arange(64)/64,.043)
        p=(strip*weights).sum(axis=0)
        return np.clip(p/p.mean(),.48,1.63)
    return '{'+',\n'.join('{'+','.join('%.5ff'%x for x in patch(a))+'}' for a in (151,29))+'}'

def install(read,write,unit,patch):
    f='WayfarerFlightVisuals.h'
    s=patch(read(f),'    WFFlightVisuals::FState State;', '''    WFFlightVisuals::FState State;
    UPROPERTY() TArray<TObjectPtr<class URectLightComponent>> FieldReturns;''')
    write(f,s)
    f='WayfarerFlightVisuals.cpp'
    s=patch(read(f),'#include "Components/DirectionalLightComponent.h"', '#include "Components/DirectionalLightComponent.h"\n#include "Components/RectLightComponent.h"')
    s=patch(s,'    const auto& Campaign=R.Game->Session.Data();',
            unit('sheath_light.inl').replace('@@FIELD@@',profiles())+
            '    const auto& Campaign=R.Game->Session.Data();')
    write(f,s)
