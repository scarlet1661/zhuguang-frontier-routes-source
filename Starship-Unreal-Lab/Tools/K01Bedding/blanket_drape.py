"""A continuous, turned-back wool blanket shaped around the K-01 berth."""
from collections import Counter
from hashlib import sha256
import json
from math import cos, exp, pi, sin, sqrt
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
import model as bed
from blanket_weave import BASE, OUT, FOLDER, MATERIAL, TEXTURE, TILE_CM, TAILORED
from blanket_finish import cut_row, panel_uv
from build_mattress_deck import world_mesh


def bell(x,centre,width):
    return exp(-((x-centre)/width)**2)


def top_relief(x,t):
    # A pull at the aisle shoulder sends two tapering bias folds into the cloth.
    # The large half on the wall side settles on the mattress between those folds.
    return (6.15*bell(x,198.+41.*(1-t)+8.*(1-t)**2,7.6+2.*t)*bell(t,.78,.38)
            +3.45*bell(x,213.+64.*(1-t)-14.*(1-t)**2,8.3)*bell(t,.81,.31)
            +3.60*bell(x,267.-27.*t+8.*t*t,13.5)*bell(t,.30,.29)
            +1.75*bell(x,291.+19.*t,7.8)*bell(t,.59,.35)
            +.78*bell(x,181.+18.*t,4.4)*bell(t,.57,.25)
            +.36*bell(x,293.,16.)*bell(t,.20,.32))


def make_cloth():
    form,tex,half=[],[],[]
    # Cross-rows follow fabric from the wall across the mattress, around the
    # rounded corner and down. Each longitudinal row goes hem -> U-turn -> foot.
    stations=[(t,0.) for t in np.linspace(0,1,52)]
    stations += [(1.,p) for p in np.r_[np.linspace(.027,.45,9),np.linspace(.50,1,11)]]
    for t,fall in stations:
        # One asymmetric turnback. The free corner lies lower than the pinched shoulder.
        fold,width,radius,end=cut_row(t,fall)
        runs=np.r_[-radius*pi-np.linspace(width,0,21),-radius*np.linspace(pi,0,13)[1:],
                   np.linspace(0,end-fold,77)[1:]]
        row,uv,weights=[],[],[]
        for run in runs:
            if run < -pi*radius+1.e-8:
                back=max(0.,-run-pi*radius)
                fraction=back/width
                x = fold+back
                # Rolled cloth opens at the crest, then settles down onto the main panel.
                lift=1.27+(2*radius-1.27)*exp(-(back/(6.3+2.6*t))**1.7)
                lift+=2.10*bell(t,.68,.16)*bed.ease(fraction/.75)
                lift+=.92*bell(t,.86,.095)*bell(fraction,.64,.28)
                lift+=.53*bell(t,.27,.17)*bed.ease(fraction/.8)
                lift+=1.40*bed.ease(fall)*bed.ease(fraction/.55)
                if TAILORED:
                    inward=(1.-t)*108.
                    # The near lip catches the rest of the throw as it drops
                    # over the mattress, giving the turnback two short pinch folds.
                    pull=(2.05*bell(inward,11.,13.)*bell(back,7.6+.32*inward,2.6)
                          +1.25*bell(inward,20.,15.)*bell(back,18.7+.17*inward,3.4)
                          +.86*bell(inward,66.,14.)*bell(back,5.2+.14*(66-inward),3.5))
                    lift+=pull*bed.ease(back/4.8)*(1.-.58*fall)
            elif run<0:
                angle=-run/radius
                x=fold-radius*sin(angle)
                lift=radius*(1-cos(angle))
            else:
                x=fold+run
                lift=0.

            # Follow the actual mattress corner radially: below the rolled top
            # the curved side grows both towards the aisle and towards the foot.
            foot=max(0.,x-310.)
            along_y=sqrt(15.8**2-foot**2)
            nx,ny=foot/15.8,along_y/15.8
            near=-204.1+along_y
            far=-480.-near
            across=far+(near-far)*t
            high=top_relief(x,t)
            if TAILORED:
                inward=108.*(1.-t)
                high+=(2.32*bell(inward,9.,13.)*bell(x,202.+.69*inward,3.3+.035*inward)
                       +1.75*bell(inward,10.,11.)*bell(x,220.5-.36*inward,3.35)
                       +1.38*bell(inward,29.,22.)*bell(x,240.+.34*inward,4.4)
                       +.95*bell(inward,66.,14.)*bell(x,265.-.27*inward,4.2))
            # Wool accumulates at the side under the pull, leaving the hem lower
            # on either side. Descent uses arc length even when the hem gathers.
            length=17.7+2.2*bell(x,188.,16.)-3.8*bell(x,209.,10.)+1.35*bell(x,233.,17.)
            length-=2.0*bell(x,279.,15.)-.70*sin((x-243.)/20.)
            over=length*fall
            bend=5.9
            angle=min(pi/2,over/bend)
            outward=bend*sin(angle)
            drop=bend*(1-cos(angle))+max(0.,over-bend*pi/2)
            # Continuity matters at the shoulder: at identical x/y the rim, flap
            # and body see the same support, even when the grain changes direction.
            carry=.89+.11*cos(angle)
            outward+=(lift+.78*high)*sin(angle)*carry
            outward+=bed.ease(fall)*(.28+2.35*bell(x,207.-6*fall,4.8)
                                     +1.55*bell(x,238.+5*fall,7.1)+.85*bell(x,292.-3*fall,4.4))
            y=across+ny*outward
            z=bed.sheet_z(x,across)+.49+high*(.44+.56*cos(angle))+lift*cos(angle)-drop
            # Welt is made by turning the cloth under once. It is fullest at its
            # edge, separated from the cloth face by a shallow seam trough.
            from_lip=run-runs[0]
            distance=min(from_lip,(1-fall)*length if fall else 90.,t*(near-far),runs[-1]-run)
            hem=.35+.20*bell(distance,0.,.82)-.115*bell(distance,1.07,.40)
            yarn_u=(fold+run+.63*sin(3.*t+x*.009)+.25*fall)/TILE_CM
            yarn_v=-(far+t*(near-far)+over+.55*sin(x*.045+3*t))/TILE_CM
            coords=panel_uv(run,runs,t,fall) if TAILORED else (yarn_u,yarn_v)
            row.append((x+nx*outward,y,z));uv.append(coords);weights.append(hem)
        form.append(row);tex.append(uv);half.append(weights)
    field=np.asarray(form)
    normals=np.cross(np.gradient(field,axis=1),np.gradient(field,axis=0))
    normals/=np.linalg.norm(normals,axis=2,keepdims=True)
    amount=np.asarray(half)
    cloth=bed.Surface(bed.BLANKET)
    rings=[]
    for side in (1,-1):
        points=field+side*amount[:,:,None]*normals
        grid=[[cloth.point(p,uv) for p,uv in zip(row,texrow)] for row,texrow in zip(points,tex)]
        cloth.grid(grid,underside=side<0)
        rings.append(bed.perimeter(grid))
    idx=[list(range(i*field.shape[1],(i+1)*field.shape[1])) for i in range(field.shape[0])]
    boundary=bed.perimeter(idx)
    outline=field.reshape(-1,3)[boundary]
    tangent=np.roll(outline,-1,axis=0)-np.roll(outline,1,axis=0)
    edge=np.cross(tangent,normals.reshape(-1,3)[boundary])
    edge/=np.linalg.norm(edge,axis=1,keepdims=True)
    rim=outline+edge*amount.ravel()[boundary,None]*.72
    rim_uv=np.array([cloth.tex[k] for k in rings[0]])
    if TAILORED:
        # Roll the panel coordinates over the physical edge, into the map padding.
        # A yarn at the lip stays aligned with the same yarn on the underside.
        uv_tangent=np.roll(rim_uv,-1,axis=0)-np.roll(rim_uv,1,axis=0)
        outside=np.column_stack((-uv_tangent[:,1],uv_tangent[:,0]))
        outside/=np.linalg.norm(outside,axis=1,keepdims=True)
        rim_uv+=outside*np.array((.0022,.0035))
    centre=[cloth.point(p,uv) for p,uv in zip(rim,rim_uv)]
    first_side=len(cloth.faces)
    for outer,inner in ((rings[0],centre),(centre,rings[1])):
        for i in range(len(outer)):
            j=(i+1)%len(outer)
            cloth.faces.append((outer[j],outer[i],inner[i],inner[j]))
    ob=cloth.object()
    if TAILORED:
        return ob
    # Give the rolled thickness its own arclength UV; projecting onto the face
    # would collapse it to a line at straight hems.
    arc=np.r_[0.,np.cumsum(np.linalg.norm(np.roll(rim,-1,axis=0)-rim,axis=1))]/TILE_CM
    for layer in ob.data.uv_layers:
        for strip in range(2):
            for i in range(len(centre)):
                face=ob.data.polygons[first_side+strip*len(centre)+i]
                v0,v1=.028+strip*.008,.036+strip*.008
                uvs=((arc[i+1],v0),(arc[i],v0),(arc[i],v1),(arc[i+1],v1))
                for li,uv in zip(face.loop_indices,reversed(uvs)):
                    layer.data[li].uv=uv
    return ob


def material_for_blend(ob):
    mat=ob.data.materials[0]
    mat.use_nodes=True
    nodes=mat.node_tree.nodes
    links=mat.node_tree.links
    shader=nodes.get("Principled BSDF")
    shader.inputs["Roughness"].default_value=.93
    shader.inputs["Specular IOR Level"].default_value=.18
    for kind in ("BC","N"):
        node=nodes.new("ShaderNodeTexImage")
        node.image=bpy.data.images.load(str(OUT/"textures"/(TEXTURE+kind+".png")))
        node.image.pack()
        if kind=="BC":
            links.new(node.outputs["Color"],shader.inputs["Base Color"])
        else:
            node.image.colorspace_settings.name="Non-Color"
            invert=nodes.new("ShaderNodeVectorMath")
            invert.operation="MULTIPLY_ADD"
            invert.inputs[1].default_value=(1.,-1.,1.)
            invert.inputs[2].default_value=(0.,1.,0.)
            links.new(node.outputs["Color"],invert.inputs[0])
            normal=nodes.new("ShaderNodeNormalMap")
            links.new(invert.outputs[0],normal.inputs["Color"])
            links.new(normal.outputs["Normal"],shader.inputs["Normal"])


def build():
    prior=BASE/"pillow-b-finish"
    file=prior/"K01-Bunk-Pillow-B.blend"
    assert sha256(file.read_bytes()).hexdigest()==json.loads((prior/"geometry.json").read_bytes())["blendSha256"]
    bpy.ops.wm.open_mainfile(filepath=str(file))
    bpy.context.preferences.filepaths.save_version=0
    bpy.data.objects.remove(bpy.data.objects[bed.BLANKET],do_unlink=True)
    ob=make_cloth()
    material_for_blend(ob)
    points,faces,tree=world_mesh(ob)
    assert min(t.area for t in ob.data.loop_triangles)>1.e-8
    edges=Counter(tuple(sorted((a,b))) for f in faces for a,b in zip(f,f[1:]+f[:1]))
    assert set(edges.values())=={2}
    intersections=[(a,b) for a,b in tree.overlap(tree) if a<b and set(faces[a]).isdisjoint(faces[b])]
    assert not intersections,("fold intersects itself",len(intersections),points[faces[intersections[0][0]]])
    for name in (bed.PILLOW,bed.WELT,"part_00146"):
        assert not tree.overlap(world_mesh(bpy.data.objects[name])[2]),name
    curtain=np.load(bed.LAB/"Automation/Evidence/K01BunkCurtainStudy/strap-a/upper-fall/part_00160.npz")
    assert not tree.overlap(BVHTree.FromPolygons(curtain["pointsUE"].tolist(),curtain["faces"].tolist(),all_triangles=True))
    mattress=world_mesh(bpy.data.objects[bed.SHEET])[2]
    # Positive at the three sitting areas; a few millimetres are enough for the
    # underside to settle visually without entering the mattress or floating.
    contacts={}
    for x,y in ((248.,-258.),(290.,-232.),(183.,-246.)):
        sheet=mattress.ray_cast((x,y,100),(0,0,-1),45)[0]
        underside=tree.ray_cast((x,y,78.),(0,0,1),30)[0]
        assert sheet and underside,(x,y)
        contacts[f"{x:g},{y:g}"]=round(underside.z-sheet.z,3)
    assert min(contacts.values())<.6 and min(contacts.values())>=-.12,contacts
    stock=json.loads((BASE/"geometry.json").read_bytes())["assets"][bed.BLANKET]
    local=points-stock["pivot"]
    geometry={**stock,"triangles":len(faces),"bounds":[local.min(0).tolist(),local.max(0).tolist()],
              "bindings":{"mat_0128":FOLDER+"/"+MATERIAL}}
    drawers=max(bed.rows[k]["boundsMax"][2] for k in ("part_00148","part_00150","part_00149","part_00151"))
    clearance=float(points[:,2].min()-drawers)
    assert clearance>0,clearance
    hits=tree.overlap(mattress)
    # Identify the position and size of any overlap, rather than trusting the normal direction.
    if hits:
        implicated=np.unique([i for a,_ in hits for i in faces[a]])
        depths=[]
        for i in implicated:
            p=points[i]
            surface,normal,_,distance=mattress.find_nearest(tuple(p))
            if (np.asarray(p)-np.asarray(surface)).dot(np.asarray(normal))>0:
                depths.append(distance)
        max_penetration=max(depths,default=0.)
        assert max_penetration<.15,("mattress intrusion",round(max_penetration,3),len(hits))
    else:
        max_penetration=0.
    output=OUT/"K01-Bunk-Wool-Drape.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(output))
    data=dict(assets={bed.BLANKET:geometry},blendSha256=sha256(output.read_bytes()).hexdigest(),
              sourceBlendSha256=sha256(file.read_bytes()).hexdigest(),mattressContactCm=contacts,
              maxMattressIntrusionCm=round(max_penetration,4),hemAboveDrawerFrontsCm=round(clearance,3),
              selfIntersections=0,pillowIntersections=0,curtainIntersections=0,desktopInstalled=False)
    (OUT/"geometry.json").write_text(json.dumps(data,indent=2),encoding="utf8")
    folder=OUT/"fbx"
    folder.mkdir(exist_ok=True)
    pivot=np.asarray(stock["pivot"])*bed.MIRROR
    for vert in ob.data.vertices:
        vert.co=(np.asarray(vert.co)-pivot)/100.
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active=ob
    bpy.ops.export_scene.fbx(filepath=str(folder/(Path(stock["asset"]).name+".fbx")),use_selection=True,
                             object_types={"MESH"},axis_forward="-Y",axis_up="Z",apply_unit_scale=True,
                             apply_scale_options="FBX_SCALE_UNITS",mesh_smooth_type="OFF",bake_anim=False)
    print("K01 blanket",geometry["triangles"],contacts,"hem above drawers",clearance,flush=True)


if __name__=="__main__":
    build()
