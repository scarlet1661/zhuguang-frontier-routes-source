"""Raise the elastomer wells so that the contact closes below the lip, preserving measured throw."""
from pathlib import Path
import bpy,sys,math
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).parent))
from hab1072 import load,measure,save
src,meta,rows=load()
out=Path(sys.argv[-1])
assert meta['modelSHA256']=='ff004c738b33c999046d03d7fa56a2617b8f8796522603533ba18381bb480048'
assert out.name==src.parent.name+out.name[-3:] and out.name[-3:-1]=='86'
profile=meta['well86']={}
for key in meta['plungers']:
    name=key['guide']
    cap=key['moves'][0]
    n=Vector(key['normal'])
    origin=Vector(key['centreCm'])
    for v in [origin,n]:v.y=-v.y
    bed=key['name'].startswith('Berth')
    top=.714 if bed else 1.017
    old=.329 if bed else .534
    ledge=top-.036
    ob=bpy.data.objects[name]
    assert len(ob.data.vertices)==360
    centre=origin-n*(top-.023)
    axis=Vector(key['up'])
    axis.y=-axis.y
    # Extend the straight bearing part only. Inner dimension and all rolling radii unchanged.
    raised=0
    for pt in ob.data.vertices:
        h=(pt.co-centre).dot(n)
        if h<old-.068:continue
        pt.co+=n*(ledge-old)
        raised+=1
    assert raised==180
    measure(ob,rows[name])
    # A fine stainless bearing flange around a dark, overmoulded rubber dust seal.
    # Rounding immediately inside the rim remains matte. The wall is now exposed at bottom out.
    if not bed:
        ob.data.materials.append(bpy.data.materials['Satin1033'])
        for poly in ob.data.polygons:
            if poly.index//36 in (4,5):poly.material_index=1
        measure(ob,rows[name])
    profile[key['name']]=dict(restProudMm=round(10*(top-.023-ledge),3),
          pressedRecessMm=round(10*(ledge+key['depthCm']-top+.023),3),strokeMm=round(10*key['depthCm'],2))
for side in ('Aft','Forward'):
    prefix='H24 | '+side+' port | '
    ob=bpy.data.objects[prefix+'barrel']
    cx=45 if side=='Forward'else -45
    # Axial UV in the bore, with seam at the crown; avoid stretching the face grain over the barrel.
    m=ob.data
    uv=m.uv_layers.active
    for f in m.polygons:
        coords=[]
        for j in f.loop_indices:
            x,y,z=m.vertices[m.loops[j].vertex_index].co
            angle=math.atan2(x-cx,160-z)/(2*math.pi)+.5
            t=-y-327+.5*math.hypot(x-cx,z-160)
            coords.append([angle,t])
        seam=max(v[0] for v in coords)-min(v[0] for v in coords)>.5
        for j,(u,v) in zip(f.loop_indices,coords):
            uv.data[j].uv=(2*(u+int(seam and u<.5)),v/35)
    measure(ob,rows[ob.name])
    # Cover the pressure leaf's meeting edge with its original rubber finish.
    ob=bpy.data.objects[prefix+'recessed leaf']
    m=ob.data
    m.materials.append(bpy.data.materials['mat_0027'])
    for f in m.polygons:
        if abs(f.normal.x)>.85 and max(abs(m.vertices[j].co.x) for j in f.vertices)<.48:
            f.material_index=1
    measure(ob,rows[ob.name])
    print('EDGE',side,rows[ob.name]['finishTriangles'])
    assert rows[ob.name]['finishTriangles']['mat_0027']>0
save(src,meta,rows,out,'K01-HAB-tactile'+out.name[-3:]+'.blend')