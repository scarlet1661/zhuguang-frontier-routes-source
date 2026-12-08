"""Build option B on the installed C2 right-neck mesh, in Blender's local metres."""
import hashlib
import json
import math
from collections import Counter
from pathlib import Path

import bmesh
import bpy
import numpy as np

LAB = Path(__file__).resolve().parents[2]
E = LAB/'Automation/Evidence'
SOURCE = E/'PumpCasing739r1'
OUT = E/'PumpShoulder741/final-B'
LOOK = E/'Pump739Selection/upper-casing-options/surface-and-fillet/lookdev.json'
# The BC and ORM source images are both entirely flat inside this UV0 rectangle.
TILE = (680, 800, 96)
PAINT_UV = np.array([.75439453125, .07008625567])


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def smooth(value, lo, hi):
    t = max(0., min(1., (value-lo)/(hi-lo)))
    return t*t*t*(t*(t*6.-15.)+10.)


def finish_weight(p):
    x,y,z = p
    r = math.hypot(x+.08,y+.04)
    seat = smooth(r,.125,.132)*(1-smooth(r,.152,.166))*smooth(z,.061,.078)
    return max(smooth(abs(x),.265,.290),seat)


def wall_edges(bm, paint, lod):
    crown, mouths = [], []
    for edge in bm.edges:
        if len(edge.link_faces)!=2 or not all(paint[f.index] for f in edge.link_faces):
            continue
        vs = [v.co for v in edge.verts]
        ns = [f.normal.z for f in edge.link_faces]
        if (all(abs(p.z-.05)<.00025 and abs(math.hypot(p.x,p.y)-.224)<.0026 and p.y<-.155 for p in vs)
                and edge.calc_face_angle()>math.radians(17.) and max(ns)>.45 and min(map(abs,ns))<.15):
            crown.append(edge)
        # The exposed outer fold of the painted pipe lips. The metal end faces
        # at |x|=.315 and the actual mating planes remain on their original vertices.
        if (all(abs(abs(p.x)-.290)<.00022 for p in vs)
                and all(abs(math.hypot(p.y,p.z)-.076)<.00055 for p in vs)
                and edge.calc_face_angle()>math.radians(55.)):
            mouths.append(edge)
    if not crown or not mouths:
        raise ValueError(f'No original crown/pipe lip to round at LOD{lod}: {len(crown)}/{len(mouths)}')
    return crown,mouths


def interpolate(point, coords, values):
    distance = np.linalg.norm(coords-point,axis=1)
    near = int(distance.argmin())
    if distance[near]<1e-7:
        return values[near]
    ab = np.stack((coords[1]-coords[0],coords[2]-coords[0]),axis=1)
    v,w = np.linalg.lstsq(ab,point-coords[0],rcond=None)[0]
    return np.array([1-v-w,v,w]) @ values


def unit(v):
    return v/max(1e-12,np.linalg.norm(v))


def rounded(obj,lod,study):
    mesh = obj.data
    assert all(len(f.vertices)==3 for f in mesh.polygons)
    assert len(mesh.materials)==1 and mesh.materials[0].name=='MI_K0102_Pump'
    assert [l.name for l in mesh.uv_layers]==['UVMap','SourceProjection']
    src_p = np.asarray([v.co[:] for v in mesh.vertices])
    src_n = np.asarray([n.vector[:] for n in mesh.corner_normals])
    src_uv = [np.asarray([el.uv[:] for el in l.data]) for l in mesh.uv_layers]
    faces = [(src_p[list(f.vertices)],list(f.loop_indices)) for f in mesh.polygons]
    paint = [np.linalg.norm(src_uv[0][li[0]]-PAINT_UV)<.04 for _,li in faces]
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.faces.ensure_lookup_table()
    bm.edges.ensure_lookup_table()
    bm.normal_update()
    tag = bm.faces.layers.int.new('source_face_741')
    for f in bm.faces:
        f[tag]=f.index+1
    crown,mouths = wall_edges(bm,paint,lod)
    edge_ids=sorted(e.index for e in crown)
    # The radius runs out into the original casting at each end of the arc.
    end_degree=Counter(v for edge in crown for v in edge.verts)
    ends=[v.co.copy() for v,n in end_degree.items() if n==1]
    assert len(ends)==2
    assert all(np.sum(np.linalg.norm(src_p-np.array(end),axis=1)<.009)==1 for end in ends)
    if lod==0:
        assert edge_ids==sorted(study['existingShoulderEdges']),edge_ids
    for edges,width,segments in ((crown,.0045,3 if lod==0 else 2),(mouths,.0023,2 if lod==0 else 1)):
        result=bmesh.ops.bevel(bm,geom=edges,offset=width,offset_type='OFFSET',segments=segments,
                               profile=.5,affect='EDGES',clamp_overlap=True,loop_slide=False,material=0)
        assert result['faces']
        for f in result['faces']:
            f[tag]=0
            f.smooth=True
    # Only the terminal bevel loops lie within 9 mm of these two old corners.
    # The next loop along the arc keeps the full radius; the last facet tapers.
    for end in ends:
        terminal=[v for v in bm.verts if (v.co-end).length<.009]
        assert len(terminal)>2
        for v in terminal:
            v.co=end+(v.co-end)*.08
    bm.normal_update()
    bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>3],
                          quad_method='FIXED',ngon_method='EAR_CLIP')
    bm.normal_update()
    assert all(e.is_manifold for e in bm.edges)
    # Save exact source shading away from the bevel. The boundary loops on the
    # curved strip share their normal with the cast wall or roof that they meet.
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    # Accessing loop triangles avoids triangulating untouched source faces twice.
    mesh.calc_loop_triangles()
    parent=mesh.attributes['source_face_741']
    origin_ids=[el.value-1 for el in parent.data]
    norms=np.empty((len(mesh.loops),3))
    maps=[np.empty((len(mesh.loops),2)) for _ in mesh.uv_layers]
    joins={}
    curves={}
    p=np.asarray([v.co[:] for v in mesh.vertices])
    generated=0
    off_change=[]
    for f in mesh.polygons:
        i=origin_ids[f.index]
        if i<0:
            generated+=1
            for k,vi in zip(f.loop_indices,f.vertices):
                # Weight by polygon corner angle so tessellation does not bias shading.
                j=k-f.loop_start
                prev=p[f.vertices[(j-1)%len(f.vertices)]]-p[vi]
                nxt=p[f.vertices[(j+1)%len(f.vertices)]]-p[vi]
                angle=math.acos(float(np.clip(unit(prev)@unit(nxt),-1,1)))
                curves.setdefault(vi,[]).append(np.array(f.normal)*angle)
            continue
        pos,li=faces[i]
        for k,vi in zip(f.loop_indices,f.vertices):
            n=unit(interpolate(p[vi],pos,src_n[li]))
            norms[k]=n
            for j in (0,1):
                maps[j][k]=interpolate(p[vi],pos,src_uv[j][li])
            if paint[i]:
                joins.setdefault(vi,[]).append(n)
            if min(np.linalg.norm(pos-p[vi],axis=1))<1e-7:
                off_change.append(float(np.linalg.norm(n-src_n[li[int(np.argmin(np.linalg.norm(pos-p[vi],axis=1)))]])))
    assert max(off_change)<1e-5
    for f in mesh.polygons:
        i=origin_ids[f.index]
        if i<0:
            ax=np.abs(np.array(f.normal))
            plane=(2,1) if ax[1]>max(ax[0],ax[2]) else ((0,1) if ax[0]>max(ax[1],ax[2]) else (0,2))
            for k,vi in zip(f.loop_indices,f.vertices):
                norms[k]=unit(np.sum(joins.get(vi,curves[vi]),axis=0))
                maps[0][k]=PAINT_UV
                v=obj.matrix_world @ mesh.vertices[vi].co
                uv=(-v.y,v.z,v.x)
                maps[1][k]=(uv[plane[0]],uv[plane[1]])
        if i<0 or paint[i]:
            weights=[finish_weight(p[vi]) for vi in f.vertices]
            if max(weights)>.0001:
                # The private ORM ramps from 168 to 116 across 48 texels in a
                # stock flat green BC island. Both sides have a padded plateau.
                for k,w in zip(f.loop_indices,weights):
                    maps[0][k]=((704.5+48*w)/1024,1-848.5/1024)
    mesh.attributes.remove(parent)
    for l,uv in zip(mesh.uv_layers,maps):
        l.data.foreach_set('uv',uv.astype('float32').ravel())
    mesh.uv_layers['UVMap'].active=True
    mesh.uv_layers['UVMap'].active_render=True
    mesh.normals_split_custom_set(norms.tolist())
    mesh.update()
    mesh.calc_loop_triangles()
    assert np.allclose(p.min(axis=0),src_p.min(axis=0),atol=1e-6) and np.allclose(p.max(axis=0),src_p.max(axis=0),atol=1e-6)
    assert all(tri.area>1.e-12 for tri in mesh.loop_triangles)
    return dict(sourceTriangles=len(faces),triangles=len(mesh.loop_triangles),crownEdges=edge_ids,pipeLipEdges=len(mouths),
                bevelPolygons=generated,endBevelOffsetMM=.36,nonManifoldEdges=0,boundsUnchanged=True)


def main():
    source=SOURCE/'C2-right-neck.blend'
    study=json.loads(LOOK.read_bytes())
    assert sha(source)==study['inputs']['installedGeometrySource']['sha256']
    assert Path(bpy.data.filepath).resolve()==source.resolve()
    inputs=json.loads((SOURCE/'geometry.json').read_bytes())['lods']
    (OUT/'fbx').mkdir(exist_ok=True,parents=True)
    rows=[]
    for lod,inrow in enumerate(inputs):
        name='SM_K0102_PumpCasing_C2_LOD'+str(lod)
        if lod==2:
            stock=Path(inrow['file'])
            assert sha(stock)==inrow['sha256']
            rows.append(dict(file=str(stock),sha256=sha(stock),triangles=inrow['triangles'],reused=True))
            continue
        obj=bpy.data.objects[name]
        row=rounded(obj,lod,study['options']['B'])
        dest=OUT/'fbx'/(name+'.fbx')
        loc=obj.location.copy()
        obj.location=(0,0,0)
        bpy.ops.object.select_all(action='DESELECT')
        obj.hide_set(False)
        obj.select_set(True)
        bpy.context.view_layer.objects.active=obj
        bpy.ops.export_scene.fbx(filepath=str(dest),use_selection=True,object_types={'MESH'},axis_forward='-Y',axis_up='Z',
                                 global_scale=1,apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',bake_space_transform=False,
                                 use_mesh_modifiers=True,mesh_smooth_type='EDGE',use_tspace=True,add_leaf_bones=False,bake_anim=False,path_mode='AUTO')
        obj.location=loc
        obj.hide_set(lod!=0)
        obj.hide_render=lod!=0
        rows.append(dict(row,file=str(dest),sha256=sha(dest)))
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'C02-shoulder-B.blend'),compress=True)
    (OUT/'geometry.json').write_text(json.dumps(dict(source=study['inputs']['installedGeometrySource'],lods=rows),indent=2)+'\n','utf8')
    print('C02 physical B', [(r['triangles'],r.get('pipeLipEdges')) for r in rows],flush=True)

if __name__=='__main__':
    main()

