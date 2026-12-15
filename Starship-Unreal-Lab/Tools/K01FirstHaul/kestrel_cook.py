"""Ship-relative hard surfaces, version 166. Model once in the K01 workshop.
UE imports static triangles with the original pivots, just as in the berth
GLB. The preview uses a different basis. Neither is stored as an author copy.
"""
import hashlib,json,shutil,sys
from functools import lru_cache
from collections import defaultdict
from pathlib import Path
import numpy as np
from kiln import issue,HERE,OUT,digest,load
import lookout as gl
import windscreen_fit as liner

ROOT='FirstHaulKestrel'
FITS='SM_KestrelFits'
COAT=('M_Carrier','T_Carrier','T_Stamp','T_Enamel')
CARRIER={'SM_K01_ForwardShell829':'SM_KestrelCrown','part_02484':'SM_KestrelPressure','part_02487':'SM_KestrelPort','part_02488':'SM_KestrelStarboard'}
FILES=('kestrel_cook.py','windscreen_fit.py','quarterlight.py','locks_import.py','kiln.py','lookout.py','rib_loft.py','presswork.py','press_die.py','forming.py',
       'workshell.py','hullpaint.py','hullpaint_editor.py','shipscan.inl','shipwright.py','die.inl','foundry_type.py',
       'apertures.py','cladding.py','gasket51.py','sill52.py','fair53.py','pressform48.py','sill.py','afterdeck.py','canopy.py','brow.py','foils.py','crowns.py','haunch44.py','heatshield.py','hotliner.py','sternpost49.py','native_sill.py','liner_seat.py','mullion50.py','chine45.py','well46.py','trunnions.py','cowling43.py','loft_deck.py','pumps41.py')
PRINT=OUT/'refinish/tern'
CURRENT=OUT/'kestrel-current.json'
def sha(b):return hashlib.sha256(b).hexdigest()
def inputs():
    return {'native-r34':digest(liner.e.GLB),'frame-blank':digest(liner.BLANK),**{x:digest(HERE/x)for x in FILES},
            **{x:digest(PRINT/x) for x in ['palette.json']+[k+'.png'for k in COAT[1:]]}}

def mesh_columns(p,n):
    # +X bow, +Y starboard, +Z roof. The importer exchanges Y/Z.
    # Retain metre-scale coordinates in float32 through the transfer.
    a=p[:,1]-p[:,0];b=p[:,2]-p[:,0]
    area=np.cross(a,b)
    axis=np.abs(area).argmax(axis=1)
    u=np.where(axis[:,None]==0,p[:,:,1],p[:,:,0])
    v=np.where(axis[:,None]==2,p[:,:,1],p[:,:,2])
    out=np.concatenate((p[:,:,[0,2,1]]*.01,n[:,:,[0,2,1]],u[:,:,None]*.01,-v[:,:,None]*.01),axis=2)
    out=out.astype('<f4')
    if np.linalg.norm(n,axis=-1).min()<.96:raise ValueError('invalid normal')
    if not np.isfinite(out).all():raise ValueError('non-finite geometry')
    return out

def packet():
    from cladding import press_glass
    from native_sill import trace
    from apertures import upgrades
    from rib_loft import emit,groups
    a,b,hardware,_,original,cut=press_glass()
    frame_data=trace(original,cut,hardware)
    core={s.name:[s] for s in a if s.name in CARRIER}
    moving=upgrades()
    layers={CARRIER[k]:core[k] for k in CARRIER}
    layers[FITS]=b
    mapping={k:'SM_Kestrel'+s.name for k,s in moving.items()}
    layers.update({mapping[key]:[s]for key,s in moving.items()})
    assert len(CARRIER)==4 and len(layers)==len(CARRIER)+1+len(moving)
    slots=list(dict.fromkeys(k for geos in layers.values() for g in geos for k in g.slots))
    doc=gl.File([gl.pbr(k,[.5,.5,.5],.5,.08) for k in slots])
    modelhash=sha(emit(a+b)[0])
    # Check web atlas coordinates, material IDs and geometry before cooking.
    key=sha((modelhash+''.join(digest(HERE/x)for x in ['foundry_type.py','workshell.py','hullpaint.py','shipscan.inl','shipwright.py'])).encode())
    ink=load(PRINT/'palette.json')
    if ink['key']!=key or any(digest(PRINT/p)!=h for p,h in ink['checksums'].items()):
        raise ValueError('Projection out of date. Run workshell.py base tern')
    plan={}
    for name,geos in layers.items():
        pieces=defaultdict(list)
        pivot=geos[0].pivot
        if name not in CARRIER.values() and abs(pivot).max()>1e-8:raise ValueError(name)
        for g in geos:
            assert np.all(g.pivot==pivot)
            columns=mesh_columns(g.xyz[:,::-1]-pivot,g.n)
            for j,slot in enumerate(g.slots):
                cells=columns[g.mat==j]
                if len(cells):pieces[slot].append(cells)
        if name in CARRIER.values():assert list(pieces)==geos[0].slots
        parts=[];sides=[];removed=0
        for slot,blocks in pieces.items():
            q=np.concatenate(blocks,axis=0);cm=q[:,:,:3]*100.
            # Only collapse a triangle when its edge is below UE import
            # resolution. Keep any rejected micro-triangles in the source.
            v=np.abs(cm-np.roll(cm,1,axis=1)).max(axis=2)
            valid=(v.min(axis=1)>2.01e-5)
            removed+=int((~valid).sum())
            raw=q[valid].reshape(-1,8)
            bits=np.ascontiguousarray(raw).view('V32').ravel()
            _,idx,rev=np.unique(bits,return_index=True,return_inverse=True)
            points=raw[idx]
            parts.append((slots.index(slot),points,rev.reshape(-1)))
            sides.append(points[:,:3])
        doc.attach(name,mesh=doc.mesh(name,parts))
        v=np.concatenate(sides,axis=0)[:,[0,2,1]]*100
        plan[name]=dict(triangles=sum(len(f)//3 for i,p,f in parts),bounds=[v.min(0).tolist(),v.max(0).tolist()],
            materials=list(pieces),pivotCm=pivot.tolist(),importCollapse=removed)
        if removed and (name not in CARRIER.values() or removed>100):raise ValueError((name,removed))
    jambs=liner.append(doc,plan)
    physical={k:dict(srgb=h,rough=r,metal=m)for k,h,r,m,words in groups}
    return doc.bytes(),plan,frame_data,dict(frame=sha(frame_data),glass=jambs,moving=mapping,paint=physical,web=modelhash,slots=sorted(set(slots)))

def shader():
    s=(HERE/'die.inl').read_text('utf8')
    def patch(a,b):
        nonlocal s
        assert a in s
        s=s.replace(a,b)
    patch('416','472');patch('5./3.','1.5');patch('10./9.','1.')
    patch('float weight=stamp.a','float weight=Projection*stamp.a')
    patch('*.74+micro.yz*.129','*.38+micro.yz*.021')
    from workshell import copy_fit
    patch('float metal=',copy_fit()+'\nfloat metal=')
    patch('.056*scratch','.014*scratch')
    patch('Substrate=lerp(.095,.83,metal);','Substrate=lerp(FixedMetal,lerp(.095,.83,metal),Projection);')
    patch('.181*metal+scratch*.13','.181*metal*Projection+scratch*.043')
    return s

def cook(test=False,*,source59=None):
    data,plan,frame_data,extras=packet()
    state=inputs()
    uid=sha(data)
    mark='kestrel-'+sha((uid+json.dumps(state,sort_keys=True)).encode())[:15]
    print(mark,len(data),sum(x['triangles']for x in plan.values()),sum(x['importCollapse']for x in plan.values()),flush=True)
    if test:return
    target=OUT/mark if source59 is None else source59
    report=target/'sections.json'
    def setup(host):
        (host/'wharf.glb').write_bytes(data)
        (host/'wharf.json').write_text(gl.js(plan),'utf8')
        for tex in COAT[1:]:
            shutil.copyfile(PRINT/(tex+'.png'),host/(tex+'.png'))
        (host/'Isolation972').write_text('972')
        (host/'die.hlsl').write_text(shader(),'utf8')
        s=(HERE/'locks_import.py').read_text('utf8').replace('/Game/FirstHaulLocks','/Game/'+ROOT)
        # The shared importer is also an input of already verified
        # cargo and bulkhead lots. Only this kit carries the R34 liner.
        uvcheck="    slots=[str(s.get_editor_property"
        assert s.count(uvcheck)==1
        s=s.replace(uvcheck,"    if 'uvChannels' in row and m.get_num_tex_coords(0)!=row['uvChannels']:\n        raise ValueError(['lost liner UVs',name,m.get_num_tex_coords(0)])\n"+uvcheck)
        s+="\nPath("+repr(str(report))+").write_text(json.dumps(report,sort_keys=True),'utf8')\n"
        src=(HERE/'hullpaint_editor.py').read_text('utf8').replace('FirstHaulCarrier',ROOT).replace('K01_CARRIER','FIRST_HAUL_LOCKS').replace('984','972')
        k='for idx,(pin,name) in enumerate'
        assert src.count(k)==1
        src=src.replace(k,"nodes['Projection']=expr(U.MaterialExpressionScalarParameter,-925,0,parameter_name='Projection',default_value=1.)\nnodes['FixedMetal']=expr(U.MaterialExpressionScalarParameter,-925,75,parameter_name='FixedMetal',default_value=.09)\n"+k)
        dst=host/'keelprints.py'
        dst.write_text(s+src,'utf8')
        return dst
    if source59 is not None:
        from project59 import HOST,REL,require,store
        require(source59==HOST/'Author/Lots/972','private authoring only')
        from native_sill import CORNERS,put
        put(CORNERS,frame_data)
        script=setup(source59)
        require(inputs()==state,'concurrent exterior edit')
        # Contract for UBT only. The editor slot report needs independent
        # validation before release or any client can see these meshes.
        store(REL/'skin-source.json',dict(key=mark,inputs=state,glb=uid,assets=plan,parts=extras,material=COAT[0]))
        return script
    raise RuntimeError('New glazing requires 5.9 editor assembly. Historical 5.8 packs are read-only.')

def source_catalog():
    from project59 import HOST,REL,require
    r=load(REL/'skin-source.json')
    root=HOST/'Author/Lots/972'
    require(r['inputs']==inputs() and r['glb']==digest(root/'wharf.glb')
           and r['assets']==load(root/'wharf.json'),'stale exterior source')
    from native_sill import CORNERS
    require(digest(CORNERS)==r['parts']['frame'],'frame mismatch')
    slots={k:v['materials'] for k,v in r['assets'].items()}
    return r['key'],r,slots

def catalog():
    entry=load(CURRENT)
    k=entry['key']
    if not k.startswith('kestrel-') or not k[8:].isalnum():raise ValueError(k)
    dest=OUT/k
    assert entry['receipt']==digest(dest/'receipt.json')
    assert entry['slots']==digest(dest/'sections.json')
    r=load(dest/'receipt.json')
    assert r['inputs']==inputs() and entry['web']==r['parts']['web']
    return k,r,{v['name']:v['materials']for v in load(dest/'sections.json')}

if __name__=='__main__':
    if '--test' in sys.argv:cook(True)
    else:
        from project59 import HOST,private
        private()
        src=HOST/'Author/Lots/972'
        src.mkdir(exist_ok=True,parents=True)
        cook(source59=src)
