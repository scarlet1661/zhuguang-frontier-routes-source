"""Convex one-piece K-01 reading lamp, authored in ship cm (private sample)."""
import json
from math import asin, cos, pi, sin, sqrt
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
import berth_reading_lamp_c as lamp
import sliding_fronts as geo

OUT=lamp.OUT/"convex-body"
R=9.21
WAIST=2.04
HEIGHT=5.65
WX,WZ,WINDOW_Z=3.6,1.05,-5.47
SLOPE=.98
WINDOW_D=5.78
LENS_CENTRE_INSET=.54
SCENE="K01-Berth-Convex-Reading-Lamp-C.blend"


def planar(z):
    return WINDOW_D+SLOPE*(z-WINDOW_Z)


def front(x,z):
    # A single oblate formed shell, softly trimmed by its own lower discharge
    # plane. The trim cannot create a second projecting brim.
    dome=WAIST+HEIGHT*sqrt(max(0,1-(x*x+z*z)/(R*R)))
    cut=planar(z)
    radius=.38
    join=max(0,radius-abs(dome-cut))
    return min(dome,cut)-join*join/(4*radius)


def optical(scale,d,n=64):
    out=[]
    for i in range(n):
        a=i*2*pi/n
        x=WX*scale*cos(a)
        z=WINDOW_Z+WZ*scale*sin(a)
        out.append(lamp.point(x,planar(z)+d,z))
    return out


def shade():
    body=geo.Part("part_00158")
    xs=sorted({round(radius*cos(pi*i/n),9) for radius,n in ((R,32),(WX,32))
                for i in range(n+1)})
    cache={}
    def v(x,d,z):
        key=tuple(round(a,6) for a in (x,d,z))
        if key not in cache:
            cache[key]=len(body.v)
            body.v.append(lamp.point(x,d,z))
        return cache[key]
    def face(loop):
        loop=list(dict.fromkeys(loop))
        if len(loop)>=3:
            body.face(loop,lamp.HOOD)
    def join(a,b):
        for i in range(len(a)):
            j=(i+1)%len(a)
            face([a[i],a[j],b[j],b[i]])
    # Across each section use equal angular increments around the ellipse.
    # The two reserved rows form the physical hole for the lower window.
    strips=[]
    for x in xs:
        h=sqrt(max(0,R*R-x*x))
        if h<.00001:
            strips.append([v(x,WAIST,0)]*20)
            continue
        w=WZ*sqrt(max(0,1-(x/WX)**2))
        bottom=asin(np.clip((WINDOW_Z-w)/h,-1,1))
        top=asin(np.clip((WINDOW_Z+w)/h,-1,1))
        theta=[*np.linspace(-pi/2,bottom,6),*np.linspace(top,pi/2,14)]
        strip=[]
        for a in theta:
            z=h*sin(a)
            strip.append(v(x,front(x,z),z))
        strips.append(strip)
    for i,(a,b) in enumerate(zip(strips,strips[1:])):
        for j in range(19):
            if j==5 and abs((xs[i]+xs[i+1])*.5)<WX:
                continue
            face([a[j],b[j],b[j+1],a[j+1]])
    boundary=[line[0] for line in strips]+[line[-1] for line in reversed(strips[1:-1])]
    ends=[(body.v[i][0]-lamp.CX,body.v[i][2]-lamp.CZ) for i in boundary]
    previous=boundary
    for radius,depth in ((9.20,1.96),(9.17,1.87),(9.09,1.75),(8.92,1.58),
                         (8.65,1.42),(8.20,1.23),(7.49,.99),(7.20,.83),(7.13,.71)):
        row=[v(x*radius/R,depth,z*radius/R) for x,z in ends]
        join(previous,row)
        previous=row
    back=v(0,.71,0)
    for i,a in enumerate(previous):
        face([a,previous[(i+1)%len(previous)],back])
    inside=[i for i,x in enumerate(xs) if abs(x)<=WX]
    aperture=[strips[i][5] for i in inside]+[strips[i][6] for i in reversed(inside[1:-1])]
    boundary=[(body.v[i][0]-lamp.CX,body.v[i][2]-lamp.CZ-WINDOW_Z) for i in aperture]
    previous=aperture
    for scale,d in ((.989,-.035),(.971,-.115),(.952,-.38),(.915,-.72)):
        row=[v(x*scale,planar(WINDOW_Z+z*scale)+d,WINDOW_Z+z*scale) for x,z in boundary]
        join(previous,row)
        previous=row
    centre=v(0,planar(WINDOW_Z)-.72,WINDOW_Z)
    for i,a in enumerate(previous):
        face([a,previous[(i+1)%len(previous)],centre])
    return body.object()


def optics():
    glass=geo.Part("part_00159")
    glass.loft([optical(s,d) for s,d in ((.905,-.715),(.922,-.68),(.926,-.65),
               (.917,-.62),(.84,-.59),(.63,-.561),(.33,-.547),(.12,-LENS_CENTRE_INSET))],
               lamp.OPAL,False,True)
    return glass.object()


def bezel():
    steel=geo.Part("part_01314")
    # Mount flange sits at the wall; the narrow rolled seam follows the waist.
    for section in (
        ((6.55,-.05),(7.07,-.05),(7.17,.10),(7.18,.27),(7.10,.36),
         (7.04,.44),(7.04,.65),(7.13,.69),(7.13,.77),(6.55,.77)),
        ((9.087,1.79),(9.144,1.80),(9.198,1.86),(9.229,1.95),(9.232,2.04),
         (9.216,2.11),(9.192,2.14),(9.166,2.13),(9.144,2.05),(9.086,1.94))):
        steel.loft([lamp.circle(r,d,72) for r,d in section],lamp.METAL)
    return steel.object()


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    objects=[shade(),optics(),bezel()]
    for ob in objects:
        lamp.normals(ob)
        assert len(ob.data.materials)==1
    for name,color,r,m in ((lamp.HOOD,(.069,.070,.068),.38,.13),
                           (lamp.METAL,(.32,.33,.32),.31,.78),
                           (lamp.OPAL,(.91,.82,.66),.3,0)):
        mat=geo.material(name)
        mat.diffuse_color=(*color,1)
        mat.roughness=r
        mat.metallic=m
    trees=[BVHTree.FromPolygons(*geo.geometry(ob),all_triangles=True) for ob in objects]
    centre=lamp.point(0,WINDOW_D-LENS_CENTRE_INSET,WINDOW_Z)
    normal=np.array([0.,1.,-SLOPE])/sqrt(1+SLOPE*SLOPE)
    sample=np.asarray(centre)+.012*normal
    assert all(t.ray_cast(sample,normal,2.60)[0] is None for t in trees),"emitter cove occludes its source"
    depth=front(0,0)
    shoulders={str(z):round(front(0,z),3) for z in (0,2,4,6)}
    assert depth>7.6 and min(shoulders.values())>6.31
    assert set(face.material_index for face in objects[0].data.polygons)=={0}
    ears={"pillow":(142,-232,105),"aisle":(0,15,160),"front":(154,-153,182.9)}
    sight={key:lamp.visible(objects[1],eye,trees) for key,eye in ears.items()}
    blend=OUT/SCENE
    bpy.ops.wm.save_as_mainfile(filepath=str(blend))
    faces={o.name:lamp.lock_export_triangles(o) for o in objects}
    geo.OUT=OUT
    assets=geo.export(objects)
    for part,row in assets.items():
        path=OUT/"fbx"/(Path(row["asset"]).name+".fbx")
        row["triangles"]=lamp.check_written_triangles(path,faces[part])
        row["sha256"]=geo.digest(path)
    report=dict(design="C / convex single formed hood, recessed down-facing window",
        assets=assets,geometry=dict(centre=[lamp.CX,lamp.WALL,lamp.CZ],outerDiameterCm=18.464,
        wallY=lamp.WALL,centreProjectionCm=depth,upperDomeSectionsCm=shoulders,
        fixingDiameterCm=14.36,lensCentre=centre,lensNormal=normal.tolist(),lensVisible=sight,
        sourceFreeAlongNormalCm=2.6,upperWallClearanceCm=round(192.93-lamp.CZ-9.232,3)),
        blendSha256=geo.digest(blend),addCollision=False,desktopInstalled=False)
    (OUT/"geometry.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print("CONVEX FBX READY",[(n,r["triangles"]) for n,r in assets.items()],centre,normal,sight)


def clay():
    bpy.ops.wm.open_mainfile(filepath=str(OUT/SCENE))
    grey=OUT/"grey"
    grey.mkdir(exist_ok=True)
    scene=bpy.context.scene
    for ob in scene.objects:
        for v in ob.data.vertices:
            v.co=(v.co-Vector((lamp.CX,-lamp.WALL,lamp.CZ)))*.01
    for name,color,metal,rough in ((lamp.HOOD,(.070,.077,.078),.18,.32),
                                   (lamp.METAL,(.31,.32,.32),.68,.29),
                                   (lamp.OPAL,(.7,.69,.65),0.,.4)):
        mat=bpy.data.materials[name]
        mat.use_nodes=True
        node=next(n for n in mat.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
        node.inputs["Base Color"].default_value=(*color,1.)
        node.inputs["Roughness"].default_value=rough
        node.inputs["Metallic"].default_value=metal
    bpy.ops.mesh.primitive_cube_add(size=1,location=(0,.1253,0))
    wall=bpy.context.object
    wall.dimensions=(1.4,.25,1.4)
    neutral=bpy.data.materials.new("Studio wall")
    neutral.diffuse_color=(.20,.215,.216,1)
    wall.data.materials.append(neutral)
    def aim(obj,target):
        obj.rotation_euler=(Vector(target)-obj.location).to_track_quat("-Z","Y").to_euler()
    for name,location,watts,width,height in (
        ("Soft window",(-.26,-.20,.37),6,.17,.35),
        ("Wide fill",(.29,-.40,.08),2.4,.40,.34),
        ("Base bounce",(.15,-.12,-.29),1.15,.16,.27)):
        light=bpy.data.lights.new(name,"AREA")
        light.energy=watts
        light.shape="RECTANGLE"
        light.size=width
        light.size_y=height
        obj=bpy.data.objects.new(name,light)
        scene.collection.objects.link(obj)
        obj.location=location
        aim(obj,(0,-.03,0))
    scene.world=bpy.data.worlds.new("Subtle neutral fill")
    scene.world.use_nodes=True
    bg=next(n for n in scene.world.node_tree.nodes if n.type=="BACKGROUND")
    bg.inputs["Color"].default_value=(.38,.41,.43,1.)
    bg.inputs["Strength"].default_value=.32
    cam=bpy.data.objects.new("Viewing angles",bpy.data.cameras.new("Viewing angles"))
    scene.collection.objects.link(cam)
    scene.camera=cam
    cam.data.type="ORTHO"
    cam.data.clip_start=.001
    cam.data.clip_end=4
    cam.data.ortho_scale=.236
    scene.render.engine="CYCLES"
    scene.cycles.device="CPU"
    scene.cycles.samples=24
    scene.cycles.use_denoising=True
    scene.render.threads_mode="FIXED"
    scene.render.threads=6
    scene.render.resolution_x=620
    scene.render.resolution_y=504
    scene.render.resolution_percentage=100
    scene.view_settings.view_transform="AgX"
    for name,vec in (("01-aisle",(-154,-323.72,-22.9)),
                     ("02-three-quarter",(-.9,-.35,.16)),
                     ("03-profile",(-1.,0.,0.)),
                     ("04-under",(-12,-76.72,-77.9))):
        target=Vector((0,-.038,0))
        cam.location=target+Vector(vec).normalized()*.65
        aim(cam,target)
        scene.render.filepath=str(grey/(name+".png"))
        bpy.ops.render.render(write_still=True)


if __name__=="__main__":
    if "--clay" in sys.argv: clay()
    else: main()
