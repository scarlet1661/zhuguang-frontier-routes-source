"""Loft the right branch of the approved B casting from the body into the pipe."""
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

LAB = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(LAB/'Tools'))
from PumpMount739 import right_neck
from PumpShoulder741.model import sha, smooth

BASE = LAB/'Automation/Evidence/PumpShoulder741/final-B'
OUT = BASE.parent/'neck-r2'
SOURCE = BASE/'C02-shoulder-B.blend'
X0, X1 = 9.3, 28.6
BOX = (np.array([X0, -5.3, 0.]), np.array([X1, 20.3, 8.2]))


def loft(points, faces):
    tree = BVHTree.FromPolygons(points.tolist(), faces, all_triangles=True)

    def stock(x, angle):
        direction = np.array([0., math.cos(angle), math.sin(angle)])
        hit = tree.ray_cast(np.array([x, 0., 0.])+40.*direction, -direction, 40.)[0]
        if hit is None:
            raise ValueError(f'Missing casting section at {x}, {angle}')
        return float(np.asarray(hit) @ direction)

    # Measure both axis ends and their tangents on the B mesh. An axial
    # Hermite loft removes the sudden change of slope at the Boolean seam.
    length = X1-X0
    def axis_profile(angle):
        start, end = stock(X0,angle),stock(X1,angle)
        slopes = [(stock(x+.20,angle)-stock(x-.20,angle))/.40 for x in (X0,X1)]
        def radius(t):
            s=1.-t
            return s*s*((1.+2.*t)*start+t*length*slopes[0])+t*t*((1.+2.*s)*end-s*length*slopes[1])
        return radius

    height = axis_profile(math.pi/2)
    # Follow the original flank from the front, especially around x=20 cm.
    # An end-to-end cubic there would put a bulge above the untouched side.
    xs=np.linspace(X0,X1,196)
    flank=np.array([stock(x,0.) for x in xs])
    dx=xs[1]-xs[0]
    offsets=np.arange(-20,21)
    kernel=np.exp(-.5*(offsets*dx/.75)**2)
    kernel/=kernel.sum()
    extended=np.r_[flank[0]+offsets[:20]*dx*(flank[4]-flank[0])/(4*dx),flank,
                   flank[-1]+offsets[21:]*dx*(flank[-1]-flank[-5])/(4*dx)]
    widths=np.convolve(extended,kernel,'valid')

    def target(x, angle):
        t=(x-X0)/length
        power=5.4-3.2*smooth(t,.08,.94)
        c=abs(math.cos(angle))/np.interp(x,xs,widths)
        s=abs(math.sin(angle))/height(t)
        return (c**power+s**power)**(-1./power)

    def section(x, angle):
        initial = stock(x,angle)
        y,z = initial*math.cos(angle),initial*math.sin(angle)
        degrees = math.degrees(angle)
        # Leave the front shoulder bevel, the lower band, the back relief
        # and the lip at the bolted union on their original surfaces.
        w = (smooth(x,X0,17.)*(1.-smooth(x,25.9,X1))*(1.-smooth(degrees,121.,148.))*
             smooth(z,0.,2.8)*(1.-smooth(z,7.85,8.2))*
             smooth(y,-5.3,-3.4)*(1.-smooth(y,17.3,20.3)))
        if w == 0.:
            return initial, initial, w
        goal=target(x,angle)
        return initial, initial+w*(goal-initial), w

    def evaluate(p):
        if np.any(p<=BOX[0]) or np.any(p>=BOX[1]):
            return p, 0., np.array([0.,1.,0.])
        x,y,z = p
        a = math.atan2(z,y)
        radius, current, w = section(x,a)
        if w==0. or abs(math.hypot(y,z)-radius)>.012:
            return p,0.,np.array([0.,1.,0.])
        c,s = math.cos(a), math.sin(a)
        # Interpolate the analytic section normal with B's original corner
        # normals at the blend-out. Raw facet normals would print through.
        dx=(target(x+.07,a)-target(x-.07,a))/.14
        da=(target(x,a+.009)-target(x,a-.009))/.018
        surface_radius=target(x,a)
        normal=np.array([-dx, c+s*da/surface_radius, s-c*da/surface_radius])
        return np.array([x,current*c,current*s]), w, normal/np.linalg.norm(normal)

    return evaluate


def main():
    assert Path(bpy.data.filepath).resolve()==SOURCE.resolve()
    assert sha(SOURCE)=='44f4205505adf444338716c16ce75f7ccb6c1903adb83d73b69acbf02e06fbf8'
    old=json.loads((BASE/'geometry.json').read_bytes())['lods']
    (OUT/'fbx').mkdir(parents=True,exist_ok=True)
    result=[]
    for lod,row in enumerate(old):
        source_fbx=Path(row['file'])
        assert sha(source_fbx)==row['sha256']
        if lod==2:
            result.append(row)
            continue
        obj=bpy.data.objects[source_fbx.stem]
        changed=right_neck.shape(obj,lod,surface=loft,box=BOX,spacing=(1.55,2.20))
        destination=OUT/'fbx'/source_fbx.name
        loc=obj.location.copy()
        obj.location=(0,0,0)
        bpy.ops.object.select_all(action='DESELECT')
        obj.hide_set(False)
        obj.select_set(True)
        bpy.context.view_layer.objects.active=obj
        bpy.ops.export_scene.fbx(filepath=str(destination),use_selection=True,object_types={'MESH'},
                                 axis_forward='-Y',axis_up='Z',global_scale=1,apply_unit_scale=True,
                                 apply_scale_options='FBX_SCALE_UNITS',bake_space_transform=False,
                                 use_mesh_modifiers=True,mesh_smooth_type='EDGE',use_tspace=True,
                                 add_leaf_bones=False,bake_anim=False,path_mode='AUTO')
        obj.location=loc
        obj.hide_set(lod!=0)
        obj.hide_render=lod!=0
        result.append(dict(changed,file=str(destination),sha256=sha(destination)))
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'C02-B-pipe-root.blend'),compress=True)
    report=dict(source=dict(path=str(SOURCE),sha256=sha(SOURCE)),lods=result,
                sectionAxis='right pipe, UE local +X',sectionAnchorsCm=[X0,X1])
    (OUT/'geometry.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print([(r['triangles'],r.get('maxOffsetCm',0.)) for r in result],flush=True)


if __name__=='__main__':
    main()
