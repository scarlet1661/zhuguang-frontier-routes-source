"""Cast a continuous blend into the front of C2's right pipe junction, in local ship cm."""
import hashlib
import json
from pathlib import Path

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree


LAB = Path(__file__).resolve().parents[2]
PACKAGE = LAB.parent / 'Starship-Interior/artifacts/gameplay-art/ART-K01-02-service-pump-v1/candidate-casing-p1'
SOURCE = PACKAGE / 'blend/K0102_PumpCasing_C2.blend'
OUT = LAB / 'Automation/Evidence/PumpCasing739r1'
SIGN = np.array([1., -1., 1.])
CENTRE = np.array([20., 10., 2.])
# The cast neck, the upright housing and its crown each face this local chart.
N = np.array([.43, .76, .49])
N /= np.linalg.norm(N)
U = np.array([N[1], -N[0], 0.])
U /= np.linalg.norm(U)
V = np.cross(N, U)
LOW = np.array([11.5, 2., -5.35])
HIGH = np.array([29., 18., 8.1])
FADE = np.array([5.1, 4.1, 2.6])


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def weight(p):
    t = np.clip(np.minimum(p-LOW, HIGH-p) / FADE, 0, 1)
    return float(np.prod(t*t*(3-2*t)))


def intersects_box(a, b, low=LOW, high=HIGH):
    delta = b-a
    still = abs(delta) < 1.e-9
    if np.any(still & ((a < low) | (a > high))):
        return False
    active = ~still
    limits = np.stack(((low[active]-a[active])/delta[active], (high[active]-a[active])/delta[active]))
    return max(limits.min(axis=0).max(initial=0.), 0.) <= min(limits.max(axis=0).min(initial=1.), 1.)


def refine(points, faces, spacing, box=(LOW, HIGH)):
    """Split shared edges once for both incident triangles. Each child retains its UV/normal parent."""
    verts = list(points)
    tris = [(tuple(f), i) for i, f in enumerate(faces)]
    for _ in range(16):
        mids = {}
        for face, _parent in tris:
            for a, b in zip(face, face[1:]+face[:1]):
                edge = tuple(sorted((a, b)))
                if edge not in mids and np.linalg.norm(verts[a]-verts[b]) > spacing and intersects_box(verts[a], verts[b], *box):
                    mids[edge] = len(verts)
                    verts.append((verts[a]+verts[b])*.5)
        if not mids:
            return np.array(verts), tris
        print('junction edge splits',len(mids),'longest cm',round(max(np.linalg.norm(verts[a]-verts[b]) for a,b in mids),3))
        next_tris = []
        for face, parent in tris:
            mid = [mids.get(tuple(sorted((a,b)))) for a,b in zip(face, face[1:]+face[:1])]
            count = sum(x is not None for x in mid)
            if count == 0:
                children = [face]
            elif count == 3:
                a,b,c = face
                u,v,w = mid
                children = [(a,u,w), (u,b,v), (w,v,c), (u,v,w)]
            else:
                i = next(i for i in range(3) if mid[i] is not None and
                         ((mid[(i+1)%3] is not None) == (count == 2)))
                a,b,c = (face[(i+j)%3] for j in range(3))
                u,v = mid[i],mid[(i+1)%3]
                if count == 1:
                    children = [(a,u,c),(u,b,c)]
                elif np.linalg.norm(verts[a]-verts[v]) <= np.linalg.norm(verts[u]-verts[c]):
                    children = [(u,b,v),(a,u,v),(a,v,c)]
                else:
                    children = [(u,b,v),(a,u,c),(u,v,c)]
            next_tris.extend((f,parent) for f in children)
        tris = next_tris
    raise RuntimeError('Cast-junction tessellation did not converge')


def rounded_surface(points, faces):
    """Filter depths on an oblique chart. On a plane this preserves both height and slope."""
    tree = BVHTree.FromPolygons(points.tolist(), faces, all_triangles=True)
    axis = np.arange(-24.,24.01,.5)
    grid = np.zeros((len(axis),len(axis)))
    valid = np.zeros_like(grid)

    def depth(s,t):
        base = CENTRE + s*U + t*V
        hit = tree.ray_cast(base+N*45., -N, 90.)[0]
        return None if hit is None else float((np.asarray(hit)-base)@N)

    for j,t in enumerate(axis):
        for i,s in enumerate(axis):
            z = depth(s,t)
            if z is not None:
                grid[j,i] = z
                valid[j,i] = 1.
    kernel = np.exp(-.5*(np.arange(-13,14)*.5/2.15)**2)
    kernel /= kernel.sum()
    def blur(a):
        for d in (0,1):
            a = np.apply_along_axis(lambda r: np.convolve(r,kernel,'same'), d,a)
        return a
    support = blur(valid)
    smooth = blur(grid)/np.maximum(support,1.e-9)
    dt, ds = np.gradient(smooth,.5)

    def sample(field,i,j,fi,fj):
        return (field[j,i]*(1-fi)+field[j,i+1]*fi)*(1-fj)+(field[j+1,i]*(1-fi)+field[j+1,i+1]*fi)*fj

    def evaluation(p):
        w = weight(p)
        if not w:
            return p, 0., N
        s,t,z = (float((p-CENTRE)@k) for k in (U,V,N))
        top = depth(s,t)
        if top is None or abs(z-top) > .012:
            return p, 0., N
        x,y = (s-axis[0])*2.,(t-axis[0])*2.
        i,j = int(x),int(y)
        args = (i,j,x-i,y-j)
        # At the underside silhouette the chart loses neighbours. Fade into
        # the original surface there instead of extrapolating across free air.
        confidence = np.clip((sample(support,*args)-.83)/.16,0.,1.)
        w *= confidence*confidence*(3-2*confidence)
        if not w:
            return p,0.,N
        h,gu,gv = (sample(a,*args) for a in (smooth,ds,dt))
        normal = N-gu*U-gv*V
        return p + N*(w*(h-z)), w, normal/np.linalg.norm(normal)
    return evaluation


def barycentric(p, xyz):
    for i, q in enumerate(xyz):
        if np.array_equal(p,q):
            return np.eye(3)[i]
    a,b,c = xyz
    normal = np.cross(b-a,c-a)
    axis = int(abs(normal).argmax())
    u = np.cross(p-a,c-a)[axis]/normal[axis]
    v = np.cross(b-a,p-a)[axis]/normal[axis]
    return np.array([1-u-v,u,v])


def edge_count(faces):
    counts = {}
    for face in faces:
        for a,b in zip(face, face[1:]+face[:1]):
            edge = tuple(sorted((a,b)))
            counts[edge] = counts.get(edge,0)+1
    return sum(n!=2 for n in counts.values())


def shape(obj,lod,*,surface=rounded_surface,box=(LOW,HIGH),spacing=(2.85,4.)):
    src = obj.data
    points = np.array([list(v.co) for v in src.vertices])*(100*SIGN)
    faces = [tuple(poly.vertices) for poly in src.polygons]
    assert all(len(f)==3 for f in faces)
    normal = np.array([list(n.vector) for n in src.corner_normals])
    uvs = [np.array([list(loop.uv) for loop in layer.data]) for layer in src.uv_layers]
    assert len(uvs)==2 and src.materials[0].name=='MI_K0102_Pump'
    pre, children = refine(points,faces,spacing[lod],box)
    evaluate = surface(points,faces)
    result = [evaluate(p) for p in pre]
    moved = np.array([entry[0] for entry in result])
    weights = np.array([entry[1] for entry in result])
    cast_normals = np.array([entry[2]*SIGN for entry in result])
    newfaces = [f for f,_ in children]
    assert edge_count(faces)==edge_count(newfaces)==0
    me = bpy.data.meshes.new(src.name+'_CastBlend')
    me.from_pydata((moved*SIGN/100).tolist(),[],newfaces)
    me.materials.append(src.materials[0])
    me.update()
    for layer in src.uv_layers:
        me.uv_layers.new(name=layer.name)
    outuv = np.zeros((2,len(me.loops),2))
    outn = np.empty((len(me.loops),3))
    oldkeys = {tuple(sorted(e.vertices)):e.use_edge_sharp for e in src.edges}
    for edge in me.edges:
        edge.use_edge_sharp = oldkeys.get(tuple(sorted(edge.vertices)),False) and bool(min(weights[v] for v in edge.vertices)<.999)
    flips = 0
    intact = 0
    for poly,(f,parent) in zip(me.polygons,children):
        orig = src.polygons[parent]
        xyz = points[list(faces[parent])]
        loops = list(orig.loop_indices)
        poly.use_smooth = orig.use_smooth
        if tuple(f)==faces[parent] and not np.any(weights[list(f)]):
            intact += 1
        a,b,c = moved[list(f)]
        if np.cross(b-a,c-a)@np.cross(xyz[1]-xyz[0],xyz[2]-xyz[0]) <= 0.:
            flips += 1
            if flips<=3:
                print('Reversed triangle',parent,'vertices',list(f),'before',pre[list(f)].round(3).tolist(),'after',moved[list(f)].round(3).tolist())
        for li,k in zip(poly.loop_indices,f):
            bar = barycentric(pre[k],xyz)
            assert min(bar)>-1.e-5, (f,parent,bar)
            for j,uv in enumerate(uvs):
                outuv[j,li] = bar @ uv[loops]
            oldn = bar @ normal[loops]
            oldn /= np.linalg.norm(oldn)
            w = weights[k]
            n = oldn*(1-w)+cast_normals[k]*w
            outn[li] = n/np.linalg.norm(n)
    assert flips==0, flips
    for j,layer in enumerate(me.uv_layers):
        layer.data.foreach_set('uv',outuv[j].astype('float32').ravel())
    me.uv_layers[src.uv_layers.active.name].active = True
    me.uv_layers[src.uv_layers.active.name].active_render = True
    me.normals_split_custom_set(outn.tolist())
    me.update()
    obj.data = me
    displacement = np.linalg.norm(moved-pre,axis=1)
    assert .18 < displacement.max() < 2.5
    assert np.allclose(points.min(axis=0),moved.min(axis=0)) and np.allclose(points.max(axis=0),moved.max(axis=0))
    used = pre[displacement>.001]
    return dict(sourceTriangles=len(faces), triangles=len(newfaces), directSourceFacesOutsideBlend=intact,
                changedVerticesOver001cm=len(used), maxOffsetCm=round(float(displacement.max()),3),
                editedLocalBoundsCm=np.round([used.min(axis=0),used.max(axis=0)],3).tolist(),
                nonManifoldEdges=0, reversedOrCollapsedFaces=flips)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    names = ['SM_K0102_PumpCasing_C2_LOD'+str(i) for i in range(3)]
    with bpy.data.libraries.load(str(SOURCE),link=False) as (src,dest):
        assert set(names)<=set(src.objects)
        dest.objects = list(names)
    folder = OUT/'fbx'
    folder.mkdir(parents=True,exist_ok=True)
    report = []
    for lod,obj in enumerate(dest.objects):
        bpy.context.scene.collection.objects.link(obj)
        name = names[lod]+'.fbx'
        if lod==2:
            row = dict(sourceTriangles=298,triangles=298,reusedByPath=True,file=str(PACKAGE/'fbx'/name))
        else:
            row = shape(obj,lod)
            loc = obj.location.copy()
            obj.location = (0,0,0)
            bpy.ops.object.select_all(action='DESELECT')
            obj.select_set(True)
            bpy.context.view_layer.objects.active=obj
            bpy.ops.export_scene.fbx(filepath=str(folder/name),use_selection=True,object_types={'MESH'},
                                     axis_forward='-Y',axis_up='Z',global_scale=1,apply_unit_scale=True,
                                     apply_scale_options='FBX_SCALE_UNITS',bake_space_transform=False,
                                     use_mesh_modifiers=True,mesh_smooth_type='EDGE',use_tspace=True,
                                     add_leaf_bones=False,bake_anim=False,path_mode='AUTO')
            obj.location = loc
            row['file'] = str(folder/name)
        row['sha256'] = sha(Path(row['file']))
        report.append(row)
        obj.hide_set(lod!=0)
        obj.hide_render = lod!=0
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'C2-right-neck.blend'),compress=True)
    (OUT/'geometry.json').write_text(json.dumps(dict(sourceSHA256=sha(SOURCE),lods=report),indent=2)+'\n','utf8')
    print(json.dumps(report),flush=True)


if __name__=='__main__':
    main()
