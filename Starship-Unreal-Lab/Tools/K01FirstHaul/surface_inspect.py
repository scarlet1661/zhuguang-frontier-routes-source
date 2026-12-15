"""Measure the actual loft in orthographic centimetres, not perspective.
Each before/after pair includes the SAME fixed hardware and stowed mechanism
meshes as keelroom. Flight/view proxies, unextracted legacy FBX and interiors
are not outlines: check those through the installed ship independently.
"""
import sys, json
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from hull_trial import tri, utility, frusta, visible, hazards, gasses
from cladding import raw_frames, foundation, fixed, still
from rib_loft import CACHE
from fittings import arrangement, legs, located, sliding, stock
from apertures import upgrades
pc=utility('PROFILE-COMPARE','profile_compare','c439db769b78dcfa47c1ac6fecf74f11cc6775a2e420c8c90c60b9412f51976d')

def render(t,axes,lo,size,scale):
    # Use whole triangles. Project in parallel with no culling. Draw smaller
    # faces last to avoid mistaking subpixel interior holes for altered form.
    p=np.rint((t[:,:,axes]-lo)/scale).astype('i4')
    p[:,:,1]=size[1]-1-p[:,:,1]
    p=p.reshape(-1,6)
    im=Image.new('L',tuple(size),0)
    draw=ImageDraw.Draw(im)
    for row in p.tolist():draw.polygon(row,fill=255)
    return np.array(im)>0
def full(old,new,hardware,scale=.5,save=False):
    moving=[*arrangement(0.)]
    same=tri([*hardware,*located(moving),*[g for _,g in sliding()]])
    plus=tri([*new,*located([piece for piece in moving if piece[1] in upgrades()],upgrades()),
            *[g for k,g in upgrades().items() if k.startswith('PortSkin')]])
    a=np.vstack((same,tri(old)));b=np.vstack((same,plus))
    hi=np.maximum(a.max((0,1)),b.max((0,1)))
    low=np.minimum(a.min((0,1)),b.min((0,1)))
    result=dict(before=[a.min((0,1)).tolist(),a.max((0,1)).tolist()],
                after=[b.min((0,1)).tolist(),b.max((0,1)).tolist()])
    graphic=[]
    for view,label,axes in (('plan','俯视',[0,1]),('beam','登船侧',[0,2]),('head','正面',[1,2])):
        lo=np.floor(low[axes])-16.
        size=1+np.ceil((hi[axes]+16.-lo)/scale).astype('i4')
        before,after=(render(t,axes,lo,size,scale)for t in (a,b))
        dif=pc.compare(before,after,scale)
        result[view]=dif
        x,y=dif['max_diff_x'],dif['max_diff_y']
        where=(lo+np.array([x,size[1]-1-y])*scale).round(2).tolist()
        result[view]['worldMax']=where
        print(view,round(dif['outer_iou']*100,3),dif['d50_cm'],dif['d95_cm'],dif['max_cm'],where,flush=True)
        if save:
            m=Image.fromarray((before.astype('u1')+2*after.astype('u1'))).convert('P')
            m.putpalette([12,19,27,238,153,81,68,216,196,76,93,108])
            m=m.convert('RGB')
            m=m.resize(tuple(np.rint(np.array(m.size)*scale*.591).astype(int)),Image.Resampling.LANCZOS)
            graphic.append((label+'   ·   %.2f%%'%(dif['outer_iou']*100),m))
    if save:
        out=Image.new('RGB',(1480,sum(im.height+56 for _,im in graphic)+80),'#0c131b')
        d=ImageDraw.Draw(out)
        f=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',25)
        d.text((24,17),'红隼  /  同源网格正投影        轮廓重合度        船首向右  ·  机构收起',fill='#cedce6',font=f)
        d.text((1078,17),'原船外露',fill='#ee9951',font=f)
        d.text((1268,17),'重构后外露',fill='#44d8c4',font=f)
        y=65
        for name,frame in graphic:
            d.text((24,y),name,fill='#cedce6',font=f)
            out.paste(frame,((out.width-frame.width)//2,y+40))
            y+=frame.height+56
        out.save(CACHE/'projection.png')
    return result

def nose_seam(old,new,gear):
    # Original lower edge looked white from the side even where a line
    # of sight from above passed entirely through the shell.
    sf=utility('SURFACE-FIT','surface_fit','da744da42374cf62f249b5be24f121d05a9cd96bdf4c3cf29640cf2d12810a99')
    diag=utility('PRESS-RAIL','press_rail','3cd971842491e55bdbc6cc844f44101703e7e91b70fb224e9129f3baaee4324f')
    u,v=np.meshgrid(np.arange(911.5,942.51,.5),np.arange(180,262.51,.5))
    sides={}
    for sign in (-1,1):
        o=np.column_stack([u.ravel(),sign*v.ravel(),400*np.ones(u.size)])
        for label,group in [('original',old+gear),('fit',new+gear)]:
            a=tri(group)
            a=a[((a.min(1)[:,:2]<=o[:,:2].max(0))&(a.max(1)[:,:2]>=o[:,:2].min(0))).all(1)]
            z=400-sf.cast(a,o,np.tile([0.,0.,-1.],(u.size,1)),900)[0].reshape(u.shape)
            diagnostics=diag.inspect_grid(z,np.zeros_like(z,dtype='i4'),.5,3.)
            vals=diagnostics['findings']
            res=dict(samples=int(u.size),belowPanel=int((z<65).sum()),maxStepCm=max(float(abs(np.diff(z,axis=k)).max())for k in (0,1)),flags=vals)
            sides[label+str(sign)]=res
            print(label,sign,res['belowPanel'],round(res['maxStepCm'],2),len(vals),flush=True)
    (CACHE/'nose-seam.json').write_text(json.dumps(sides,indent=1,allow_nan=False))
    for s in (-1,1):
        entry=sides['fit'+str(s)]
        if entry['belowPanel'] or entry['maxStepCm']>=3.:raise RuntimeError('failed corner '+str(s))

def inspect():
    old,parts,hardware=raw_frames(),fixed(),still()
    if 'nose' in sys.argv:nose_seam(old,foundation()+parts,hardware)
    if 'masks' in sys.argv:
        measured=full(old,foundation()+parts,hardware,.5,'board'in sys.argv)
        (CACHE/'outline.json').write_text(json.dumps(measured,indent=1))
    if 'eye' in sys.argv:
        base=frusta(old,hardware,[0,-49,49,-76,76],w=1440)
        print(visible(parts,base),flush=True)
if __name__=='__main__':inspect()
