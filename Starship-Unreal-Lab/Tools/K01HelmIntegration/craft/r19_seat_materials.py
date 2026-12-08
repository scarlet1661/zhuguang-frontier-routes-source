"""Author the two original cut fabrics at their existing 11.3 cm UV periodicity.

The head pad uses a broken twill contact field; the adjoining bias cut uses denser
plain weave. The real R18 nap variation and non-colour masks are retained.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys

import numpy as np
from PIL import Image


NATIVE = Path(__file__).resolve().parents[1]/'native'
CENTRE = 'K01 upholstery | headrest central panel and cheeks'
BIAS = 'K01 upholstery | reinforced slate bias panel'


def load(p):
    return json.loads(p.read_bytes())


def save(p,obj):
    p.write_text(json.dumps(obj,ensure_ascii=False,indent=1),encoding='utf8')


def linear(c):
    return np.where(c<=.04045, c/12.92, ((c+.055)/1.055)**2.4)


def srgb(c):
    return np.where(c<=.0031308,12.92*c,1.055*np.maximum(c,0)**(1/2.4)-.055)


def make_weave(shape, reinforced):
    # All yarn counts and repeats divide the tile period. At the material boundary
    # the sampler wraps a real repeating fabric. Derivatives use periodic neighbours.
    h,w=shape
    y,x=np.indices((h,w),dtype=np.float32)
    nx,ny=(160,160) if reinforced else (144,128)
    u=(x+.5)*nx/w
    v=(y+.5)*ny/h
    # Slight continuous yarn undulation; zero overall bias and exact wrapping.
    u+=.075*np.sin(2*np.pi*(v/ny*5+u/nx*2))+.034*np.cos(2*np.pi*v/ny*11)
    v+=.067*np.sin(2*np.pi*(u/nx*4-v/ny*2))
    ci,ri=np.floor(u).astype('int32'),np.floor(v).astype('int32')
    warp=np.maximum(0.,.5+.5*np.cos(2*np.pi*(u%1-.5)))**.56
    fill=np.maximum(0.,.5+.5*np.cos(2*np.pi*(v%1-.5)))**.56
    def above(col,row):
        if reinforced:
            return (col+row)%2==0
        # Reverse the twill every six ends (about 4.7 mm at real scale).
        return (np.minimum(col%12,11-col%12)+row)%4<2
    # Each continuous thread climbs over the crossing and drops gradually
    # between crossings. An abrupt binary step at a cell boundary leaves
    # an artificial rectangular ridge in the tangent normal.
    def travel(coord,previous,next_):
        phase=(coord-.5)%1.
        blend=phase*phase*(3.-2.*phase)
        return previous*(1-blend)+next_*blend
    cross_y=np.floor(v-.5).astype('int32');cross_x=np.floor(u-.5).astype('int32')
    warp_over=travel(v,above(ci,cross_y),above(ci,cross_y+1))
    fill_under=travel(u,above(cross_x,ri),above(cross_x+1,ri))
    warp_yarn=warp*(.58+.42*warp_over)
    fill_yarn=fill*(1.-.42*fill_under)
    relief=np.maximum(warp_yarn,fill_yarn)
    tone=relief-np.mean(relief)
    direction=warp_yarn-fill_yarn
    return relief,tone,direction


def process(old, reinforced):
    bc=linear(old['BaseColor']/255.)
    orm=old['ORM'].copy()
    height,tone,direction=make_weave(bc.shape[:2],reinforced)
    oldl=bc@np.array([.2126,.7152,.0722])
    # Separate dyed yarn from the pale blue inherited under bright grazing light.
    # The contact face gets a little more diffuse mid-tone in shadow; reinforced
    # crown and side cuts remain the darker, less saturated textile.
    dye=np.array([43,48,49] if reinforced else [69,74,75])/255.
    roll=np.clip(oldl/max(.001,np.mean(oldl)),.65,1.38)
    yarn=1.+(.31 if reinforced else .40)*tone+(.048 if reinforced else .08)*direction
    newbc=srgb(linear(dye)[None,None,:]*(.58+.42*roll[:,:,None])*yarn[:,:,None])
    rough=old['ORM'][:,:,1]/255.
    rough=(.849 if reinforced else .806)+.52*(rough-np.median(rough))-.065*tone+.021*direction
    orm[:,:,1]=np.round(255*np.clip(rough,.64,.94)).astype('uint8')
    # Fine threads rise by 0.045 to 0.075 mm relative to the old nap. Use
    # real tangent gradients per centimetre; DirectX row direction is downward.
    h,w=height.shape
    depth=.0045 if reinforced else .0075
    dx=(np.roll(height,-1,1)-np.roll(height,1,1))*(w/11.3)*.5*depth
    dy=(np.roll(height,-1,0)-np.roll(height,1,0))*(h/11.3)*.5*depth
    prior=old['Normal'].astype('float32')/127.5-1
    normal=np.stack((prior[:,:,0]*.62-dx,prior[:,:,1]*.62-dy,np.maximum(prior[:,:,2],.8)),axis=-1)
    normal/=np.linalg.norm(normal,axis=-1,keepdims=True)
    return {'BaseColor':np.rint(255*np.clip(newbc,0,1)).astype('uint8'),
            'ORM':orm,'Normal':np.rint((normal+1)*127.5).clip(0,255).astype('uint8')}


def prepare(base,target):
    target.mkdir(exist_ok=True,parents=True)
    materials=load(base/'material-plan.json')
    instances={r['source']:'MI_'+k[2:]for k,r in materials.items()}
    bindings=load(base/'native-surface-bindings.json')
    plan={}
    for name in (CENTRE,BIAS):
        old={}
        for key,original in bindings[name].items():
            with Image.open(base/'textures'/(original+'.png')) as im:
                old[key]=np.asarray(im.convert('RGB'))
        maps=process(old,name==BIAS)
        record={}
        for key,arr in maps.items():
            if key=='ORM' and not np.array_equal(arr[:,:,[0,2]],old[key][:,:,[0,2]]):
                raise ValueError('R19 changed occlusion or metalness')
            tex='T_K01_R19_'+key+'_'+hashlib.sha256(arr.tobytes()).hexdigest()[:16]
            f=target/(tex+'.png')
            Image.fromarray(arr).save(f)
            record[key]=dict(before=bindings[name][key],after=tex,file=str(f),
                             sha256=hashlib.sha256(f.read_bytes()).hexdigest())
        plan[name]=dict(instance=instances[name],maps=record)
    return plan


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('native',type=Path)
    parser.add_argument('--prepare-only',type=Path)
    args=parser.parse_args()
    out=args.native.resolve()
    if out.name!='native-r19':
        raise ValueError('Select the isolated native-r19 host')
    base=out.with_name('native-r18')
    product=(args.prepare_only or out/'textures').resolve()
    plan=prepare(base,product)
    from r19_console_coating import prepare as console_finishes
    plan.update(console_finishes(base,product))
    save((product if args.prepare_only else out)/'whole-cabin-surfaces.json',plan)
    if args.prepare_only:
        return
    os.environ['K01_NATIVE_OUT']=str(out)
    sys.path.insert(0,str(NATIVE))
    import build_native as host
    script=NATIVE/'ue_finish_cabin_r9.py'
    host.run('seat-woven-covers-r19',[host.engine,host.project,'-run=pythonscript',f'-script={script}',
                                     '-NoShaderCompile',*host.flags])
    bound=load(out/'whole-cabin-finish-readback.json')
    if bound!={k:{n:v['after'] for n,v in r['maps'].items()} for k,r in plan.items()}:
        raise ValueError('The cockpit material instance bindings differ from the R19 recipes')
    table=load(out/'native-surface-bindings.json')
    table.update(bound);save(out/'native-surface-bindings.json',table)


if __name__=='__main__':
    main()
