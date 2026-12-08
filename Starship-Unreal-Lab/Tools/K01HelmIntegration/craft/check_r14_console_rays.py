"""Trace the thin diagonal seen on the installed side shoulders, using the photographed eye."""
import json
import math
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from check_r13_console_wall import object_tree, native_triangles, BVHTree
LAB=HERE.parents[2]
EV=LAB/'Automation/Evidence/K01HelmIntegration'
GROUP='R13 | Console-to-wall shoulder closures'

def trace(write=None):
    view=bpy.context.evaluated_depsgraph_get()
    rows=json.loads((EV/'native-r13/source-map.json').read_bytes())['objects']
    bounds=np.array([[655,154,35],[913,320,163]])
    def inside(values):
        a,b=np.array(values)
        return b[0]>bounds[0,0] and a[0]<bounds[1,0] and max(abs(a[1]),abs(b[1]))>bounds[0,1] and b[2]>35 and a[2]<163
    originals={r['object'] for r in rows if inside(r['nativeBounds'])}
    originals.update(o.name for o in bpy.data.collections[GROUP].objects)
    trees={}
    for name in originals:
        obj=bpy.data.objects.get(name)
        if obj and obj.type in {'MESH','CURVE','FONT','SURFACE'} and not obj.hide_render:
            tree,tri=object_tree(obj,view)
            if len(tri): trees[name]=tree
    stock=json.loads((LAB/'SourceData/import-manifest.json').read_bytes())['parts']
    retained=set(json.loads((EV/'native-r13/shipping-flightdeck.json').read_bytes())['retire'])
    stock=[r for r in stock if r['id'] not in retained and inside([r['boundsMin'],r['boundsMax']])]
    for ident,tri in native_triangles(stock).items():
        pts=(tri*[1,-1,1]).reshape(-1,3)
        tree=BVHTree.FromPolygons(pts,np.arange(len(pts)).reshape(-1,3).tolist(),all_triangles=True)
        trees[ident]=tree
    hits={}
    for sign in (-1,1):
        eye=Vector((556.21,sign*138.65,167.70))
        forward=(Vector((646.19,sign*167.98,135.40))-eye).normalized()
        right=forward.cross(Vector((0,0,1))).normalized()
        up=right.cross(forward).normalized()
        for x,y in ((918,355),(941,361),(953,364),(965,367),(973,370),(981,372),(970,625),(1050,850),(950,710),
                    (818,180),(840,170),(837,224),(790,281),(772,404),(817,790),(828,856),
                    (802,891),(910,312),(970,441),(1025,482),(1083,646),(1250,612),
                    (996,864),(1030,856),(1048,852),(1066,848),(1100,840),(1365,831),(1442,875)):
            for dy in (-5,0,5):
                px=x if sign<0 else 1919-x
                ray=(forward+math.tan(math.radians(57/2))*((px+.5-960)*right+(540-y-dy-.5)*up)/960.).normalized()
                layers=[]
                for name,tree in trees.items():
                    p,n,i,d=tree.ray_cast(eye,ray)
                    if p is not None and d<=450: layers.append((round(d,3),name,[round(v,2) for v in p],round(n.dot(ray),3),i))
                hits[f'{px},{y+dy}']=sorted(layers)[:5]
    if write:
        write.parent.mkdir(parents=True,exist_ok=True)
        write.write_text(json.dumps(hits,indent=1),encoding='utf8')
    for k,v in hits.items():
        if int(k.split(',')[0]) in (918,941,953,965,973,981): print(k,v[:3])
    return hits

def bearings(output):
    """Compare every bearing triangle to the actual two skins at samples on the triangle."""
    from r14_console_return import height
    result={}
    dg=bpy.context.evaluated_depsgraph_get()
    for side in ('Starboard','Port'):
        def ob(s):return bpy.data.objects[side+' | '+s]
        for x,p in ((669,'aft equipment shoulder'),(778,'pillar service tray'),(883,'forward sill shoulder')):
            support=ob('under-tray bearing channel '+str(x))
            skin=ob(p)
            plate_tree,plate_tris=object_tree(skin,dg)
            member_tree,tris=object_tree(support,dg)
            calc=[]
            for tri in tris:
                samples=[*tri,tri.mean(axis=0), (tri[0]+tri[1])/2,(tri[1]+tri[2])/2,(tri[2]+tri[0])/2]
                calc.extend(samples)
            # Each neighbouring triangle may share physical sample points.
            values=np.unique(np.round(np.asarray(calc),4),axis=0)
            margin=100;overlap=-100;miss=0
            for xx,yy,zz in values:
                try:
                    above=height(skin,xx,yy,False)
                    below=height(skin,xx,yy,True)
                except ValueError:
                    miss+=1
                    continue
                margin=min(margin,above-zz);overlap=max(overlap,zz-below)
            result[support.name]={'sampled':len(values),'outsidePanel':miss,'minZBelowTopCm':round(float(margin),4),
                                  'maxZIntoUndersideCm':round(float(overlap),4),'trianglePairsAtBearing':len(member_tree.overlap(plate_tree))}
        cheek=ob('rolled aft end cheek and lower return')
        sheet=ob('aft equipment shoulder')
        cheek_tree,_=object_tree(cheek,dg)
        sheet_tree,_=object_tree(sheet,dg)
        result[cheek.name]={'contactPairsWithFold':len(cheek_tree.overlap(sheet_tree))}
    output.write_text(json.dumps(result,indent=1),encoding='utf8')
    print(result)
    for k,d in result.items():
        if 'minZBelowTopCm' in d:
            assert d['outsidePanel']==0 and d['minZBelowTopCm']>.10 and 0<d['maxZIntoUndersideCm']<.55,(k,d)
        else:
            assert d['contactPairsWithFold']>0,(k,d)

if __name__=='__main__':
    trace(EV/'craft-r14'/'console-inspection'/(Path(bpy.data.filepath).stem+'-obstruction.json'))
