"""Low-gloss baked cockpit enamel on the real working faces identified in Shipping."""
import hashlib
import json

import numpy as np


NAMES=("Field | pore-finished service console -1","Field | pore-finished service console 1")


def prepare(base,target):
    from PIL import Image
    table=json.loads((base/"material-plan.json").read_bytes())
    ids={v["source"]:"MI_"+k[2:] for k,v in table.items()}
    current=json.loads((base/"native-surface-bindings.json").read_bytes())
    result={}
    for name in NAMES:
        old={k:np.asarray(Image.open(base/"textures"/(v+".png")).convert("RGB"))
             for k,v in current[name].items()}
        # Retain the underlying finish's hand contact variation. The working face is
        # petrol graphite through its full paint thickness; normal trim keeps its own slot.
        rgb=old["BaseColor"]/255
        linear=np.where(rgb<=.04045,rgb/12.92,((rgb+.055)/1.055)**2.4)
        tone=linear.mean(axis=2)
        tone=np.clip(tone/max(np.median(tone),.001),.78,1.22)
        srgb_target=np.array([36.,44.,43.])/255
        pigment=((srgb_target+.055)/1.055)**2.4
        out_linear=pigment[None,None,:]*(.62+.38*tone[:,:,None])
        encoded=np.where(out_linear<=.0031308,12.92*out_linear,1.055*out_linear**(1/2.4)-.055)
        bc=np.rint(encoded*255).astype("uint8")
        orm=old["ORM"].copy()
        grain=old["ORM"][:,:,1].astype(float)
        orm[:,:,1]=np.clip(np.rint(198+.48*(grain-np.median(grain))),177,217).astype("uint8")
        orm[:,:,2]=0  # intact enamel, including the gently polished wrist-side band
        normal=(old["Normal"].astype(float)-127.5)/127.5
        normal[:,:,:2]*=.68
        normal/=np.maximum(np.linalg.norm(normal,axis=2,keepdims=True),1e-6)
        maps={"BaseColor":bc,"ORM":orm,"Normal":np.clip(np.rint((normal+1)*127.5),0,255).astype("uint8")}
        record={}
        for key,arr in maps.items():
            tex="T_K01_R19_Deck_"+key+"_"+hashlib.sha256(arr.tobytes()).hexdigest()[:16]
            filename=target/(tex+".png")
            Image.fromarray(arr).save(filename)
            record[key]=dict(before=current[name][key],after=tex,file=str(filename),
                             sha256=hashlib.sha256(filename.read_bytes()).hexdigest())
        result[name]=dict(instance=ids[name],maps=record)
    return result


def apply():
    import bpy
    # Preserve side returns, bare guide bevels, journal hardware, screens and legends.
    # The dark worktop, punched selector faces and its two mounting castings are one
    # family; contact controls and enamel folds retain their individual materials.
    selectors=(
        ("Power bay | punched faceplate","Deck finish | grey-green baked enamel, service polish"),
        ("Navigation well | machined wheel deck","Deck finish | grey-green baked enamel, service polish"),
        ("K01 selector | removable instrument cover","K01 quadrant | graphite blue cast enamel"),
        ("K01 port | single cast saddle with paired lever windows","K01 quadrant | graphite blue cast enamel"),
        ("K01 selector | folded tapered carrier","K01 selector | satin petrol grey powdercoat"),
        ("K01 service bridge | backup panel integral formed seat.001","Deck finish | grey-green baked enamel, service polish"),
    )
    changed=[]
    for name,old in selectors:
        obj=bpy.data.objects[name]
        m=obj.data
        old_index=m.materials.find(old)
        if old_index<0:
            raise ValueError((name,old))
        m.calc_loop_triangles()
        points=[obj.matrix_world@v.co for v in m.vertices]
        sign=-1 if sum(v.y for v in points)/len(points)>0 else 1
        target=NAMES[int(sign==1)]
        dest=m.materials.find(target)
        if dest<0:
            m.materials.append(bpy.data.materials[target])
            dest=len(m.materials)-1
        rot=obj.matrix_world.to_3x3().inverted().transposed()
        selected=[f for f in m.polygons if f.material_index==old_index and (rot@f.normal).normalized().z>.66]
        if not selected:
            raise ValueError(("No upward painted faces",name))
        for f in selected:
            f.material_index=dest
        changed.append(name)
    return changed
