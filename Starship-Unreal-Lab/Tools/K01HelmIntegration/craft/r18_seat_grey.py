"""Untextured CPU ray views of actual editable surfaces at the chair, avoiding the live client GPU."""
from math import radians,tan
from pathlib import Path
import json,sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
import r18_seat_finish


CAMS={
    'lower_harness':((727,-59,68),(713.65,-35.2,55.9),57,45),
    'headrest':((749,-22,188),(697,0,172),53,99),
    'headrest_carrier':((653,-18,173),(689,0,171),68,70),
    'heel_press':((766,3,83),(806,0,38),75,110)}


def gray_view(graph,objects,eye,target,hfov,far):
    near=Vector(eye); forward=(Vector(target)-near).normalized()
    right=forward.cross(Vector((0,0,1))).normalized();up=right.cross(forward).normalized()
    verts,faces,corner_sets,smooth=[],[],[],[]
    for o in objects:
        corners=[o.matrix_world@Vector(v)for v in o.bound_box]
        lo=Vector(tuple(min(x[i] for x in corners) for i in range(3)))
        hi=Vector(tuple(max(x[i] for x in corners) for i in range(3)))
        if sum(max(lo[i]-eye[i],eye[i]-hi[i],0)**2 for i in range(3))>far*far:
            continue
        e=o.evaluated_get(graph);m=e.to_mesh()
        try:
            m.calc_loop_triangles()
            offset=len(verts);verts.extend(e.matrix_world@v.co for v in m.vertices)
            normal_matrix=e.matrix_world.to_3x3().inverted().transposed()
            normals=[(normal_matrix@c.vector).normalized() for c in m.corner_normals]
            corner_sets.append(normals)
            for t in m.loop_triangles:
                faces.append(tuple(offset+i for i in t.vertices))
                smooth.append((len(corner_sets)-1,tuple(t.loops)) if m.polygons[t.polygon_index].use_smooth else None)
        finally:
            e.to_mesh_clear()
    tree=BVHTree.FromPolygons(verts,faces,all_triangles=True)
    w,h=460,300;scale=tan(radians(hfov)*.5);buf=bytearray(w*h)
    # The comparison uses the same broad studio direction and shadow floor.
    light=(-forward*.63+right*.62+up*.65).normalized()
    fill=(-forward*.65-right*.68+up*.16).normalized()
    for y in range(h):
        row=forward+up*((h-2*y-1)/w*scale)
        for x in range(w):
            ray=(row+right*((2*x+1-w)/w*scale)).normalized()
            p,n,idx,_=tree.ray_cast(near,ray,far)
            if p is None:
                value=29
            else:
                geom=n if n.dot(ray)<=0 else -n
                row_normals=smooth[idx]
                if row_normals is not None:
                    vi=faces[idx];a=verts[vi[0]];ab=verts[vi[1]]-a;ac=verts[vi[2]]-a;ap=p-a
                    bb=ab.dot(ab);cc=ac.dot(ac);bc=ab.dot(ac);abp=ap.dot(ab);acp=ap.dot(ac)
                    det=bb*cc-bc*bc
                    if det>1.e-13:
                        b=(cc*abp-bc*acp)/det;c=(bb*acp-bc*abp)/det
                        normals=corner_sets[row_normals[0]];ii=row_normals[1]
                        n=(normals[ii[0]]*(1-b-c)+normals[ii[1]]*b+normals[ii[2]]*c).normalized()
                if n.dot(geom)<0:n=-n
                key=max(n.dot(light),0.)
                occ=tree.ray_cast(p+geom*.025,light,26.)[0] if key>.19 else None
                diff=.16+.52*key*(.65 if occ is not None else 1.)+.22*max(n.dot(fill),0.)
                gloss=max(0,n.dot((light-ray).normalized()))**28
                value=min(253,round(218*diff**.63+20*gloss))
            buf[y*w+x]=value
    return f'P5\n{w} {h}\n255\n'.encode()+buf


if __name__=='__main__':
    ev=Path(__file__).resolve().parents[3]/'Automation/Evidence/K01HelmIntegration'
    dst=ev/'craft-r18/seat-inspection';dst.mkdir(exist_ok=True,parents=True)
    entries=json.loads((ev/'native-r17/source-map.json').read_bytes())['objects']
    names=[r['object']for r in entries]
    # Restrict to chair and footwell. Nearby arm brackets and shell fittings
    # remain; the reference shell elsewhere is unnecessary for these close cameras.
    names=[r['object'] for r in entries if r['nativeBounds'][0][0]<868 and r['nativeBounds'][1][0]>638
           and r['nativeBounds'][0][1]<73 and r['nativeBounds'][1][1]>-73 and r['nativeBounds'][0][2]<192]
    for phase in ('r17','r18'):
        if phase=='r18':
            r18_seat_finish.apply();names.append(r18_seat_finish.GLAND)
        graph=bpy.context.evaluated_depsgraph_get()
        objects=[bpy.data.objects[k]for k in names]
        for label,params in CAMS.items():
            (dst/f'{phase}-{label}.pgm').write_bytes(gray_view(graph,objects,*params))
