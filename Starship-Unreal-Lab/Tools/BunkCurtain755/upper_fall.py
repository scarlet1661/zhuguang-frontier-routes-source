"""Loft the free upper panel between the sewn header and the centred web. Blender, ship cm."""
from pathlib import Path
import json

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree


LAB=Path(__file__).resolve().parents[2]
ROOT=LAB/"Automation/Evidence/K01BunkCurtainStudy/strap-a"
SOURCE=ROOT/"mid-tie"
OUT=ROOT/"upper-fall"
FBX=OUT/"fbx"
FBX.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(SOURCE/"K01-BunkCurtain-A.blend"))
bpy.context.preferences.filepaths.save_version=0
spec=json.loads((SOURCE/"geometry.json").read_bytes())
cloth=bpy.data.objects["part_00160"]
mesh=cloth.data
old=np.array([v.co[:] for v in mesh.vertices])*(1,-1,1)
assert np.allclose(old,np.load(SOURCE/"part_00160.npz")["pointsUE"],rtol=0,atol=.00003)
uv=np.empty((len(old),2))
for loop in mesh.loops:
    uv[loop.vertex_index]=mesh.uv_layers["UVMap"].data[loop.index].uv[:]
# The full-width panel precedes the two sewn side returns and separate ring tabs.
steps=np.diff(uv[:,1])
cols=int(np.flatnonzero(steps>1e-6)[0])+1
body_end=int(np.flatnonzero(steps< -1e-6)[0])+1
body=old[:body_end].reshape(-1,cols,3)
rows=len(body)
cut=82.+147./.94*uv[:body_end:cols,1]
u=uv[:cols,0]
assert np.all(np.diff(u)>0) and np.all(np.diff(cut)>0)
lo,hi=161.7,221.4


def ease(x):
    x=np.clip(x,0.,1.)
    return x*x*(3.-2.*x)


def at_cut(h):
    i=np.searchsorted(cut,h)-1
    a=(h-cut[i])/(cut[i+1]-cut[i])
    return (1.-a)*body[i]+a*body[i+1]


# Section of the hanging canvas, laid out from the left selvedge to the right.
# X is a fraction of half-width, Y is real depth in cm toward the aisle.
# The broad forward lap turns back on itself, exposing its return from the
# bedside. The other lap lies shallower and behind it, with a trailing edge.
profile=np.array([
    (-1.,-.5),(-.91,.7),(-.77,2.05),(-.64,2.50),(-.57,1.30),
    (-.62,-1.00),(-.57,-2.65),(-.46,-3.05),(-.31,-.95),(-.17,2.20),
    (.00,4.05),(.10,3.85),(.01,1.75),(-.105,-.65),(-.025,-2.20),
    (.19,-2.50),(.34,-.05),(.50,1.68),(.56,1.32),(.76,-1.12),(1.,-1.38)])


def rolled_section(s):
    q=np.clip(s,0.,1.)*(len(profile)-1)
    i=np.minimum(q.astype(int),len(profile)-2)
    f=(q-i)[:,None]
    a,b,c,d=(profile[np.clip(i+j,0,len(profile)-1)] for j in (-1,0,1,2))
    return .5*(2*b+(c-a)*f+(2*a-5*b+4*c-d)*f*f+(3*b-a-3*c+d)*f*f*f)


grip,header=at_cut(lo),at_cut(hi)
def contour(p):
    return np.column_stack((2*(p[:,0]-p[0,0])/(p[-1,0]-p[0,0])-1,p[:,1]-p[:,1].mean()))

grip_contour,header_contour=contour(grip),contour(header)
new=old.copy()
panel=new[:body_end].reshape(rows,cols,3)
for i,h in enumerate(cut):
    if not lo<h<hi:
        continue
    t=(h-lo)/(hi-lo)
    sweep=np.sin(np.pi*t)
    # Edges start converging near the hangers. The right side feeds into the
    # tie a little sooner, and doesn't collect an outward-facing pocket.
    a=t+.050*sweep
    b=t-.065*sweep
    left=(1-a)*grip[0,0]+a*header[0,0]
    right=(1-b)*grip[-1,0]+b*header[-1,0]
    s=u+.20*t*np.sin(np.pi*u)
    shape=rolled_section(s)
    lip=np.exp(-((s-.50)/.22)**2)
    shape[:,0]-=.32*t*(1-shape[:,0]**2)*lip
    shape[:,1]-=.75*sweep*ease((s-.63)/.21)
    # The two dominant folds meet the small pleats already sewn into the top
    # and the actual compressed section in the buckle, with continuous slopes.
    w_grip=1-ease(t/.37)
    w_header=ease((t-.66)/.34)
    shape=w_grip*grip_contour+(1-w_grip-w_header)*shape+w_header*header_contour
    x=left+(right-left)*(.5+.5*shape[:,0])
    y=(1-t)*grip[:,1].mean()+t*header[:,1].mean()+shape[:,1]
    z=h+(1-t)*(grip[:,2]-lo)+t*(header[:,2]-hi)
    z-=1.1*sweep*(.25+.75*np.sin(np.pi*u)**2)*(.25+.75*(1-lip))
    proposal=np.column_stack((x,y,z))
    blend=ease((h-lo)/3.8)*ease((hi-h)/4.8)
    panel[i]=body[i]+blend*(proposal-body[i])

# Move the two turned side hems with their sewn edge. Below the web, the
# bottom hem, the strap and its slider, and all five ring tabs use the old mesh.
for side,j in enumerate((0,-1)):
    start=body_end+side*3*rows
    old_edge=old[start:start+3*rows].reshape(rows,3,3)
    assert np.allclose(old_edge[:,0],body[:,j],rtol=0,atol=.00003)
    new[start:start+3*rows].reshape(rows,3,3)[:] += (panel[:,j]-body[:,j])[:,None,:]
changed=np.linalg.norm(new-old,axis=1)>.00001
assert np.any(changed) and np.array_equal(new[old[:,2]<=161.65],old[old[:,2]<=161.65])
assert np.array_equal(new[old[:,2]>=222.],old[old[:,2]>=222.])
assert np.array_equal(new[body_end+6*rows:],old[body_end+6*rows:])
for v,p in zip(mesh.vertices,new):
    v.co=tuple(p*(1,-1,1))
mesh.update()
mesh.calc_loop_triangles()
tri=np.array([t.vertices[:] for t in mesh.loop_triangles],dtype=np.int32)
main_tri=tri[tri.max(axis=1)<body_end]
tree=BVHTree.FromPolygons(new[:body_end].tolist(),main_tri.tolist(),all_triangles=True)
cross=[(i,j) for i,j in tree.overlap(tree) if i<j and not set(main_tri[i]).intersection(main_tri[j])]
assert not cross,("Cloth crosses itself",cross[:8])
geo=spec["assets"][cloth.name]
assert len(tri)==geo["triangles"]
relative=new-np.asarray(geo["pivot"])
geo["bounds"]=[relative.min(0).tolist(),relative.max(0).tolist()]
np.savez_compressed(OUT/"part_00160.npz",pointsUE=new,faces=tri,indices=np.zeros(len(tri),dtype=np.int16),slots=np.array(geo["slots"]))


def section_sizes(points,z):
    triangles=points[main_tri]
    samples=[]
    for a,b in ((0,1),(1,2),(2,0)):
        p,q=triangles[:,a],triangles[:,b]
        hit=(p[:,2]<z)!=(q[:,2]<z)
        p,q=p[hit],q[hit]
        samples.append(p+(q-p)*((z-p[:,2])/(q[:,2]-p[:,2]))[:,None])
    extrema=np.ptp(np.concatenate(samples),axis=0)
    return {"widthCm":round(float(extrema[0]),2),"depthCm":round(float(extrema[1]),2)}


# Reuse the bed clearance only after proving every triangle affected is above
# the entire stock blanket and the triangles below it have identical vertices.
manifest=json.loads((LAB/"SourceData/import-manifest.json").read_bytes())["parts"]
bed_top=next(r for r in manifest if r["id"]=="part_01296")["boundsMax"][2]
changed_faces=tri[changed[tri].any(axis=1)]
assert float(new[changed_faces][:,:,2].min())>bed_top
archived=np.load(SOURCE/"part_00160.npz")
bed_faces=tri[new[tri][:,:,2].min(axis=1)<=bed_top]
old_tri=archived["faces"]
old_bed_faces=old_tri[old[old_tri][:,:,2].min(axis=1)<=bed_top]
assert np.array_equal(bed_faces,old_bed_faces)
fit=json.loads((SOURCE/"fit.json").read_bytes())
fit={k:fit[k] for k in ("bedTriangleIntersections","leastSampledVerticalClearanceCm","beltCentreUE")}
fit.update(reusedBedClearanceFrom="mid-tie",unsewnBodySelfIntersections=len(cross),
           changedVerticalRangeCm=[round(float(a(new[changed,2])),3) for a in (min,max)],
           sections={str(z):{"before":section_sizes(old,z),"after":section_sizes(new,z)}
                     for z in (221,202,194,184,175,167,160)})
(OUT/"geometry.json").write_text(json.dumps(spec,indent=2),encoding="utf8")
(OUT/"fit.json").write_text(json.dumps(fit,indent=2),encoding="utf8")
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/"K01-BunkCurtain-A.blend"))
origin=np.asarray(geo["pivot"])*(1,-1,1)
for v in mesh.vertices:
    v.co=(np.asarray(v.co)-origin)/100
bpy.ops.object.select_all(action="DESELECT")
cloth.select_set(True)
bpy.context.view_layer.objects.active=cloth
bpy.ops.export_scene.fbx(filepath=str(FBX/(Path(geo["asset"]).name+".fbx")),use_selection=True,
                         object_types={"MESH"},axis_forward="-Y",axis_up="Z",apply_unit_scale=True,
                         apply_scale_options="FBX_SCALE_UNITS",mesh_smooth_type="OFF",bake_anim=False)
print("UPPER",fit["changedVerticalRangeCm"],fit["sections"])
