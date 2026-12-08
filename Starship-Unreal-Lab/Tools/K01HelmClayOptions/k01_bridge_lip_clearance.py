"""Measure free sight to the top edge of the berth LCD from the actual pilot eye."""
import bpy
import json
import sys
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def main():
    scene=bpy.context.scene
    eye=scene.objects['K01 normal seated view'].matrix_world.translation.copy()
    role='flight' if '--flight' in sys.argv else 'berth'
    w,h=(1760,864) if role=='flight' else (880,990)
    name='Binnacle | '+role+' top casting rolled impact edge'
    edge=scene.objects[name]
    grp=bpy.data.collections['K01 pilot | demountable instrument binnacle']
    all_meshes=[o for o in grp.objects if o.type=='MESH' and not o.hide_render]
    meshes=bpy.context.evaluated_depsgraph_get()
    def bake(objects):
        vs=[];fs=[];who=[]
        for o in objects:
            ev=o.evaluated_get(meshes);me=ev.to_mesh();me.calc_loop_triangles()
            off=len(vs);vs.extend(o.matrix_world@v.co for v in me.vertices)
            for tri in me.loop_triangles:
                fs.append(tuple(off+i for i in tri.vertices));who.append(o.name)
            ev.to_mesh_clear()
        return BVHTree.FromPolygons(vs,fs,all_triangles=True),who
    lip,ids=bake([edge]); full,full_ids=bake([o for o in all_meshes if o!=edge])
    lcd=scene.objects['K01 '+role+' | LCD on recessed bonded layer']
    a,b,c,d=[lcd.matrix_world@v.co for v in lcd.data.vertices]
    def ray(u,v):
        p=(1-u)*(1-v)*a+u*(1-v)*b+u*v*c+(1-u)*v*d;return (p-eye).normalized(),(p-eye).length,p
    def get(tree,offset,pq):
        direction,length= pq[:2];point,_,idx,_=tree.ray_cast(eye-offset,direction,length+.02)
        return point,idx
    zero=Vector((0,0,0))
    points=[]
    for y in range(35):
        for x in range(61):
            u=(x+.5)/61;v=(y+.5)/35;r=ray(u,v)
            pt,idx=get(lip,zero,r)
            if idx is not None:points.append((u,v,tuple(pt),tuple(r[2])))
    bounds={'indices':{'columns':sorted({int(p[0]*61) for p in points}),'rowsBottomUp':sorted({int(p[1]*35) for p in points})},
            'worldAABB':[(min(p[2][i] for p in points),max(p[2][i] for p in points)) for i in range(3)]} if points else {}
    high=[(u,v,ray(u,v)) for u in [x/160 for x in range(161)] for v in [1-y/h for y in range(46)]]
    results={};overall={}
    for label,axis in [('raiseZ',Vector((0,0,1))),('shortenPositiveX',Vector((1,0,0)))]:
        for distance in [0,.25,.50,.75,1.,1.25,1.5,1.75,2,2.25,2.5,3,3.5,4]:
            count=0;others=set()
            for u,v,p in high:
                if get(lip,axis*distance,p)[1] is not None:count+=1
                _,idx=get(full,zero,p)
                if idx is not None and full_ids[idx]!=name:others.add(full_ids[idx])
            results.setdefault(label,{})[distance]=count
            if not count:break
        overall[label]=sorted(others)
    rowbounds=[]
    for i in range(161):
        hits=[round((1-v)*h) for u,v,p in high[i*46:(i+1)*46] if get(lip,zero,p)[1] is not None]
        if hits:rowbounds.append((round(i/160*w),max(hits)))
    # Every pixel centre across the top 32 artwork rows. The thin ceramic
    # mask is an intentional optical edge; this test isolates external housing.
    from collections import Counter
    first=Counter();examples={}
    for iy in range(32):
        for ix in range(w):
            pq=ray((ix+.5)/w,1-(iy+.5)/h)
            p1,i1=get(lip,zero,pq);p2,i2=get(full,zero,pq)
            if i1 is None and i2 is None:continue
            which=name if i1 is not None and (i2 is None or (p1-eye).length<(p2-eye).length) else full_ids[i2]
            first[which]+=1
            if which not in examples:examples[which]=[ix,iy,ix,iy]
            else:
                r=examples[which];r[0]=min(r[0],ix);r[1]=min(r[1],iy);r[2]=max(r[2],ix);r[3]=max(r[3],iy)
    data={'source':bpy.data.filepath,'rawLCDSize':[w,h],'centreGrid':bounds,
          'topEdgeOcclusionByColumn':rowbounds,'rayCountAtTop':len(high),'translatedLipHits':results,'remainingCowlWithoutLip':overall,
          'top32RowsEveryTexel':{'rays':w*32,'clear':w*32-sum(first.values()),'byCowl':dict(first),'boundsInArtwork':examples}}
    out=Path(bpy.data.filepath).parent/'verification'/(role+'-lip.json');out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(data,indent=2),encoding='utf-8')
    print('sample hits',bounds,'top art pixels',min(rowbounds,default=None),max(rowbounds,default=None),max([y for _,y in rowbounds],default=None),'census',results,'others',overall)


main()
