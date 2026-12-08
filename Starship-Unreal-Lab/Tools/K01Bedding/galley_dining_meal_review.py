"""Model-side visibility, leg clearance against stock brackets and neutral inspection photos."""
from pathlib import Path
import json
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
import galley_dining_meal_b as build
from berth_fold_clearance import raw_fbx, Scene

ROOT=build.OUTPUT.parent
SHOTS=ROOT/"grey"
STOCK_SCREEN="part_00192"
STOCK_NOTE="part_00194"


def inspect():
    SHOTS.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=str(build.OUTPUT/"K01-crew-desk-meal-B.blend"))
    scene=bpy.context.scene
    sys.path.insert(0,str(next(Path(bpy.app.binary_path).parent.glob("*/scripts/addons_core/io_scene_fbx/fbx2json.py")).parent))
    rows=build.geo.rows.copy()
    region={}
    for k,r in rows.items():
        if "boundsMin" not in r:
            continue
        if np.all(np.array(r["boundsMax"]) >= [75,20,0]) and np.all(np.array(r["boundsMin"]) <= [397,314,159]):
            region[k]=r
    meshes={}
    for batch in sorted({r["fbx"] for r in region.values()}):
        meshes.update(raw_fbx(build.geo.LAB/"SourceData/FBX"/batch,region))
    stock_count=len(meshes)
    components={}
    for o in scene.objects:
        if o.type=="MESH":
            v,f=build.geo.geometry(o)
            meshes[o.name]=(v,np.array(f))
            components[o.name]=o
    # Test two things that a tabletop AABB does not cover: from an aisle eye,
    # and from seated eye height, are the old interactive objects still visible?
    coll=Scene(meshes)
    hits={}
    for label,eye in (("aisle",[145,24,145]),("seated",[228,177,129])):
        e=np.array(eye,dtype=float)
        entry={}
        for n,target in ((STOCK_SCREEN,[242,286.9,125]),(STOCK_NOTE,[238,239,90.2]),
                         ("Stoneware-bowl-and-breakfast",[183.5,228,91.0]),
                         ("Enamel-mug-with-bent-handle",[201.8,237,94.5]),
                         ("Seat-pan-and-upholstery",[228,173.4,52.0])):
            direction=np.array(target)-e
            # Extend sightline past the feature's centre to avoid an expectation
            # about the exact depth of a panel tilted relative to the camera.
            first,dist,_=coll.cast(e, np.array(target)+direction/np.linalg.norm(direction)*6)
            entry[n]=[first,round(dist,2) if dist is not None else None]
        hits[label]=entry
        assert entry[STOCK_SCREEN][0]==STOCK_SCREEN,entry
        assert entry[STOCK_NOTE][0] in (STOCK_NOTE, "part_01367"),entry
        if label=="aisle":
            assert entry["Enamel-mug-with-bent-handle"][0]=="Enamel-mug-with-bent-handle",entry
            assert entry["Stoneware-bowl-and-breakfast"][0]=="Stoneware-bowl-and-breakfast",entry
    minv,maxv=np.array([206.,204.,53.9]),np.array([250.,241.,75.5])
    checks={}
    for name in ("part_01360","part_01361",STOCK_SCREEN,STOCK_NOTE):
        v,_=meshes[name]
        clear=max(np.max(minv-v.max(0)),np.max(v.min(0)-maxv))
        assert clear>0
        checks[name]=round(float(clear),2)
    # Surface-height checks against the actual two tessellated floor panels,
    # including the moved bag's lower ring, to catch a hovering holdall.
    floor=Scene({n:meshes[n] for n in ("part_00740","part_00741")})
    floors={}
    for name,xy in (("bag",[353,249]),("leftSeatFoot",[209.4,158.1]),("rightSeatFoot",[246.6,158.1])):
        first,d,p=floor.cast(np.array([*xy,10.]),np.array([*xy,-3.]))
        assert first=="part_00740" and abs(p[2]-1.65)<.004
        floors[name]={"mesh":first,"surfaceZCm":round(float(p[2]),3)}
    report=dict(sourceVisualsInArea=stock_count,firstHitByCamera=hits,kneeToOtherBoundsMinCm=checks,
                floorContact=floors, note="Model-space intersection, stock K01 visible geometry. Native pictures supersede this estimate.")
    (ROOT/"model-visibility.json").write_text(json.dumps(report,indent=2),encoding="utf8")
    # The monochrome renders show the delivered editable model plus original
    # clipboard and terminal so reviewers can see what has actually moved.
    show={STOCK_SCREEN,STOCK_NOTE,"part_00195","part_00196",*["part_"+str(v).zfill(5) for v in range(183,192)],
          "part_00193",*["part_"+str(v).zfill(5) for v in range(1365,1371)],"part_01360","part_01361"}
    for k in show:
        v,f=meshes[k]
        m=bpy.data.meshes.new(k)
        m.from_pydata((np.asarray(v)*build.geo.MIRROR).tolist(),[],[list(t) for t in f])
        m.materials.append(build.geo.material(rows[k]["slots"][0]))
        obj=bpy.data.objects.new(k,m)
        scene.collection.objects.link(obj)
    grey={"mat_0020":.34,"mat_0023":.48,"mat_0019":.37,"mat_0130":.59,"mat_0002":.33,
          "mat_0132":.11,"mat_0000":.095,"mat_0233":.17,"mat_0021":.20,"mat_0024":.17,
          "mat_0025":.71,"mat_0116":.32,"mat_0035":.22}
    for mat in bpy.data.materials:
        val=grey.get(mat.name,.36)
        mat.use_nodes=True
        tree=mat.node_tree
        tree.nodes.clear()
        out=tree.nodes.new("ShaderNodeOutputMaterial")
        shader=tree.nodes.new("ShaderNodeBsdfPrincipled")
        shader.inputs["Base Color"].default_value=(val,val,val,1)
        shader.inputs["Roughness"].default_value=.46 if mat.name=="mat_0130" else .66
        tree.links.new(shader.outputs[0],out.inputs[0])
    for obj in scene.objects:
        if obj.type=="MESH":
            obj.scale=(.01,.01,.01)
    world=bpy.data.worlds.new("Inspection studio")
    scene.world=world
    world.use_nodes=True
    bg=world.node_tree.nodes.get("Background") or world.node_tree.nodes.new("ShaderNodeBackground")
    bg.inputs[0].default_value=(.083,.098,.11,1)
    bg.inputs[1].default_value=.72
    if not bg.outputs[0].is_linked:
        world.node_tree.links.new(bg.outputs[0],world.node_tree.nodes.new("ShaderNodeOutputWorld").inputs[0])
    scene.render.engine="CYCLES"
    scene.cycles.samples=12
    scene.cycles.use_denoising=True
    scene.render.resolution_x,scene.render.resolution_y=864,580
    scene.render.resolution_percentage=100
    camdata=bpy.data.cameras.new("Review camera")
    camera=bpy.data.objects.new("Review camera",camdata)
    scene.collection.objects.link(camera)
    scene.camera=camera
    camdata.type="ORTHO"
    camdata.clip_start=.003
    def point(v):
        return Vector((v[0]/100.,-v[1]/100.,v[2]/100.))
    def aim(obj,origin,target):
        obj.location=point(origin)
        obj.rotation_euler=(point(target)-obj.location).to_track_quat("-Z","Y").to_euler()
    for i,position in enumerate(((85,-24,310),(410,205,227),(235,350,185))):
        data=bpy.data.lights.new("Review area"+str(i),"AREA")
        data.energy=(165,100,70)[i]
        data.shape="DISK"
        data.size=(2.3,2.,2.)[i]
        ob=bpy.data.objects.new("Review area"+str(i),data)
        scene.collection.objects.link(ob)
        aim(ob,position,(230,220,68))
    for filename,cam,to,span,hidden in (
        ("01-crew-desk-and-folded-stays",(106,-26,160),(260,228,75),3.55,set()),
        ("02-tray-and-log",(120,101,188),(210,238,90),1.13,{*build.BAG, "part_00195","part_00196"}),
        ("03-seat-pivots-and-footbar",(102,127,64),(228,190,39),1.65,{*build.BAG, "part_00195","part_00196",STOCK_SCREEN,STOCK_NOTE}),
    ):
        for obj in scene.objects:
            if obj.type=="MESH":
                obj.hide_render=obj.name in hidden
        aim(camera,cam,to)
        camdata.ortho_scale=span
        scene.render.filepath=str(SHOTS/(filename+".png"))
        bpy.ops.render.render(write_still=True)


if __name__=="__main__":
    inspect()
