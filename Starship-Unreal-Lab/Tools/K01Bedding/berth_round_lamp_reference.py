"""K-01 C shade: broad formed face, continuous canted cut and front rolled rim."""
from math import asin, cos, sin, pi, radians, sqrt, degrees, atan2
from pathlib import Path
import json
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
import berth_reading_lamp_c as lamp
import sliding_fronts as geo

OUT=lamp.OUT/"reference-fit"
SCENE="K01-Berth-Reference-Fit.blend"
R=9.07
ANGLE=radians(18)
SLOPE=.56
WX,WZ,LZ=4.64,1.48,-5.27
PRIVATE="/Game/Wayfarer/K01BerthLampReference/MI_K01_Lamp_"
BINDINGS={"part_00158":{lamp.HOOD:PRIVATE+"Graphite",lamp.METAL:PRIVATE+"WarmRecess"},
          "part_00159":{lamp.OPAL:PRIVATE+"Opal"},"part_01314":{lamp.METAL:PRIVATE+"SatinRim"}}


def point(x,d,z):
    return lamp.point(x*cos(ANGLE)-z*sin(ANGLE),d,x*sin(ANGLE)+z*cos(ANGLE))


def crown(x,z):
    # A shallow camber across most of the face. The small corner roll and
    # steep outer sidewall carry the depth of the fitting.
    q=(x*x+z*z)/(R*R)
    return 4.52+1.61*(1-q*q)+.39*(1-q)


def crease(x):
    return -1.50-2.52*(x/R)**2


def underside(x,z):
    s=crease(x)
    return crown(x,s)+SLOPE*(z-s)


def face_depth(x,z):
    s=crease(x)
    h=.12
    if z<=s-h:
        return underside(x,z)
    if z>=s+h:
        return crown(x,z)
    # Small constant tool radius across the single fold, not an added lip.
    t=(z-s+h)/(2*h)
    d0,d1=underside(x,s-h),crown(x,s+h)
    q=(x*x+(s+h)**2)/(R*R)
    slope1=-(3.22*q+.39)*2*(s+h)/(R*R)
    return ((2*t**3-3*t*t+1)*d0+(t**3-2*t*t+t)*2*h*SLOPE+
            (-2*t**3+3*t*t)*d1+(t**3-t*t)*2*h*slope1)


def ring(radius, depth,n=72):
    out=[]
    for i in range(n):
        a=i*2*pi/n
        x,z=R*cos(a),R*sin(a)
        d=depth(x,z) if callable(depth) else depth
        out.append(point(radius*cos(a),d,radius*sin(a)))
    return out


def housing():
    p=geo.Part("part_00158")
    # Cross sections include the true junctions of the cut with the outside
    # of the disk instead of letting a rectangle stop short of the rim.
    left,right=0.,R
    for _ in range(42):
        x=(left+right)*.5
        if x*x+crease(x)**2<R**2: left=x
        else: right=x
    chord=(left+right)*.5
    xs=sorted({round(s*cos(pi*i/n),8) for s,n in ((R,32),(WX,24))
               for i in range(n+1)}|{round(-chord,8),round(chord,8)})
    cache={}
    def vertex(x,d,z):
        key=tuple(round(c,6) for c in (x,d,z))
        if key not in cache:
            cache[key]=len(p.v)
            p.v.append(point(x,d,z))
        return cache[key]
    def face(ids,mat):
        ids=list(dict.fromkeys(ids))
        if len(ids)>2: p.face(ids,mat)
    def bridge(a,b,mat):
        for i in range(len(a)):
            j=(i+1)%len(a)
            face([a[i],a[j],b[j],b[i]],mat)
    strips=[]
    for x in xs:
        lim=sqrt(max(0,R*R-x*x))
        if lim<.00001:
            strips.append([vertex(x,face_depth(x,0),0)]*14)
            continue
        low=lambda z: float(np.clip(z,-lim,lim))
        wz=WZ*sqrt(max(0,1-(x/WX)**2))
        a,b=low(LZ-wz),low(LZ+wz)
        seam=low(crease(x))
        k0,k1=low(crease(x)-.12),low(crease(x)+.12)
        a=min(a,k0)
        b=min(b,k0)
        zs=[-lim,(-lim+a)*.5,a,b,(b+k0)*.5,k0,seam,k1]
        # Angular spacing resolves the convex shoulder at the circle's top.
        zs.extend(lim*sin(t) for t in np.linspace(asin(np.clip(k1/lim,-1,1)),pi/2,7)[1:])
        strips.append([vertex(x,face_depth(x,z),z) for z in zs])
    for i,(a,b) in enumerate(zip(strips,strips[1:])):
        for j in range(13):
            if j==2 and abs((xs[i]+xs[i+1])*.5)<WX:
                continue
            mat=lamp.METAL if j<6 else lamp.HOOD
            face([a[j],b[j],b[j+1],a[j+1]],mat)
    perimeter=[row[0] for row in strips]+[row[-1] for row in reversed(strips[1:-1])]
    coord=[(xs[i],-sqrt(max(0,R*R-xs[i]**2))) for i in range(len(xs))]
    coord+=[(xs[i],sqrt(max(0,R*R-xs[i]**2))) for i in reversed(range(1,len(xs)-1))]
    old=perimeter
    # Smooth continuous transition from the broad front to the much smaller
    # wall plate. Even the rim's low side follows the same exterior contour.
    for radius,t in ((9.14,.023),(9.19,.067),(9.205,.14),(9.17,.25),
                     (9.06,.41),(8.80,.61),(8.25,.78),(7.50,.94),(7.17,1.0)):
        new=[vertex(x*radius/R,(1-t)*face_depth(x,z)+t*.74,z*radius/R) for x,z in coord]
        bridge(old,new,lamp.HOOD)
        old=new
    back=vertex(0,.74,0)
    for i,n in enumerate(old): face([n,old[(i+1)%len(old)],back],lamp.HOOD)
    inside=[i for i,x in enumerate(xs) if abs(x)<=WX]
    edge=[strips[i][2] for i in inside]+[strips[i][3] for i in reversed(inside[1:-1])]
    coords=[(xs[i],-WZ*sqrt(max(0,1-(xs[i]/WX)**2))) for i in inside]
    coords+=[(xs[i],WZ*sqrt(max(0,1-(xs[i]/WX)**2))) for i in reversed(inside[1:-1])]
    old=edge
    for scale,depth in ((.992,-.035),(.979,-.12),(.958,-.35),(.936,-.53)):
        new=[vertex(x*scale,underside(x*scale,LZ+z*scale)+depth,LZ+z*scale) for x,z in coords]
        bridge(old,new,lamp.METAL)
        old=new
    bottom=vertex(0,underside(0,LZ)-.53,LZ)
    for i,n in enumerate(old): face([n,old[(i+1)%len(old)],bottom],lamp.METAL)
    return p.object(),chord


def glass():
    lens=geo.Part("part_00159")
    loops=[]
    for scale,offset in ((.928,-.515),(.948,-.45),(.949,-.406),(.94,-.359),
                         (.85,-.292),(.65,-.236),(.34,-.199),(.13,-.19)):
        pts=[]
        for i in range(48):
            a=i*2*pi/48
            x=WX*scale*cos(a)
            z=LZ+WZ*scale*sin(a)
            pts.append(point(x,underside(x,z)+offset,z))
        loops.append(pts)
    lens.loft(loops,lamp.OPAL,False,True)
    return lens.object()


def metal():
    part=geo.Part("part_01314")
    # Rolled satin bead across the whole FRONT perimeter, with a true front
    # width of 0.46 cm. It rolls onto the side instead of sitting at the root.
    band=((8.789,.025),(8.808,.069),(8.852,.096),(9.029,.120),(9.122,.115),
          (9.195,.081),(9.238,.016),(9.249,-.063),(9.226,-.15),
          (9.181,-.19),(9.141,-.17),(9.108,-.078),(8.798,-.048))
    def roll(x,z,r,d):
        return face_depth(x*min(1,r/R),z*min(1,r/R))+d
    part.loft([ring(r,lambda x,z,r=r,d=d: roll(x,z,r,d)) for r,d in band],lamp.METAL)
    part.loft([ring(r,d) for r,d in ((6.52,-.05),(7.03,-.05),(7.16,.075),
              (7.19,.19),(7.17,.29),(7.08,.42),(7.07,.61),(7.17,.73),(7.17,.78),(6.52,.78))],lamp.METAL)
    return part.object()


def aisle_projection(p):
    eye=np.array([0.,15,160])
    f=np.array([210.,-249.,-62.])
    f/=np.linalg.norm(f)
    right=np.array([-f[1],f[0],0.])
    right/=np.linalg.norm(right)
    up=np.cross(f,right)
    v=np.asarray(p)-eye
    return np.array([np.dot(v,right),np.dot(v,up)])/np.dot(v,f)


def export():
    OUT.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    shell,chord=housing()
    objects=[shell,glass(),metal()]
    for ob in objects:
        lamp.normals(ob)
    assert [x.name for x in shell.data.materials]==[lamp.HOOD,lamp.METAL]
    opacity=lamp.OPAL
    for name,color,r,m in ((lamp.HOOD,(.034,.035,.034),.63,.08),
                           (lamp.METAL,(.27,.238,.184),.39,.66),
                           (opacity,(.9,.76,.55),.33,0.)):
        mat=geo.material(name)
        mat.diffuse_color=(*color,1)
        mat.roughness=r
        mat.metallic=m
    trees=[BVHTree.FromPolygons(*geo.geometry(o),all_triangles=True) for o in objects]
    centre=point(0,underside(0,LZ)-.19,LZ)
    normal=np.array([SLOPE*sin(ANGLE),1,-SLOPE*cos(ANGLE)])/sqrt(1+SLOPE*SLOPE)
    assert all(t.ray_cast(np.asarray(centre)+.012*normal,normal,2.60)[0] is None for t in trees)
    ends=[point(x,face_depth(x,crease(x)),crease(x)) for x in (-chord,chord)]
    shift=aisle_projection(ends[1])-aisle_projection(ends[0])
    slope=degrees(atan2(shift[1],shift[0]))
    assert 17.7<=slope<=18.3
    views={"pillow":(142,-232,105),"aisle":(0,15,160),"front":(154,-153,182.9)}
    sight={k:lamp.visible(objects[1],pt,trees) for k,pt in views.items()}
    # Separate preview finish for lower sector; original asset slot remains
    # mat_0002 in both components, as required by the native binding map.
    blend=OUT/SCENE
    bpy.ops.wm.save_as_mainfile(filepath=str(blend))
    faces={o.name:lamp.lock_export_triangles(o) for o in objects}
    geo.OUT=OUT
    assets=geo.export(objects)
    for part,row in assets.items():
        path=OUT/"fbx"/(Path(row["asset"]).name+".fbx")
        row["triangles"]=lamp.check_written_triangles(path,faces[part])
        row.update(sha256=geo.digest(path),bindings=BINDINGS[part])
    report=dict(design="C / reference fitted one-piece canted hood with front rolled rim",
                assets=assets,geometry=dict(centre=[lamp.CX,lamp.WALL,lamp.CZ],wallY=lamp.WALL,
                outerDiameterCm=18.498,centreProjectionCm=crown(0,0),fixingDiameterCm=14.38,
                crownProjectionAt75PercentRadiusCm=crown(.75*R,0),
                frontRimWidthCm=.460,aisleArcSlopeDegrees=slope,
                horizontalCreaseWidthCm=2*chord,lensDiameterCm=[2*WX*.949,2*WZ*.949],
                lensCentre=centre,lensNormal=normal.tolist(),sourceFreeAlongNormalCm=2.60,
                lensVisible=sight),blendSha256=geo.digest(blend),addCollision=False,desktopInstalled=False)
    (OUT/"geometry.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print("REFERENCE FIT",[(k,r["triangles"]) for k,r in assets.items()],report["geometry"])


def render():
    bpy.ops.wm.open_mainfile(filepath=str(OUT/SCENE))
    grey=OUT/"grey"
    grey.mkdir(exist_ok=True)
    s=bpy.context.scene
    for o in s.objects:
        for v in o.data.vertices:
            v.co=(v.co-Vector((lamp.CX,-lamp.WALL,lamp.CZ)))*.01
    # Render-only materials separate the two finishes sharing the source's
    # metal slot name. The game binds them per part exactly as BINDINGS does.
    sector=bpy.data.materials[lamp.METAL].copy()
    bpy.data.objects["part_00158"].data.materials[1]=sector
    for material,albedo,roughness,metallic in (
        (bpy.data.materials[lamp.HOOD],(.042,.044,.043),.58,.06),
        (sector,(.235,.215,.181),.52,.41),
        (bpy.data.materials[lamp.METAL],(.51,.48,.41),.28,.77),
        (bpy.data.materials[lamp.OPAL],(.89,.83,.69),.34,.0)):
        material.use_nodes=True
        shader=next(n for n in material.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
        shader.inputs["Base Color"].default_value=(*albedo,1)
        shader.inputs["Metallic"].default_value=metallic
        shader.inputs["Roughness"].default_value=roughness
        if material==bpy.data.materials[lamp.OPAL]:
            shader.inputs["Emission Color"].default_value=(.97,.86,.68,1.)
            shader.inputs["Emission Strength"].default_value=.75
    bpy.ops.mesh.primitive_cube_add(size=1,location=(0,.1253,0))
    wall=bpy.context.object
    wall.dimensions=(1.4,.25,1.4)
    wallmat=bpy.data.materials.new("Studio warm grey wall")
    wallmat.diffuse_color=(.215,.221,.212,1.)
    wall.data.materials.append(wallmat)
    def aim(ob,target):
        ob.rotation_euler=(Vector(target)-ob.location).to_track_quat("-Z","Y").to_euler()
    for nm,loc,power,width,height in (
        ("Key",(-.24,-.14,.36),4.9,.24,.31),("Fill",(.31,-.39,.13),2.2,.39,.37),
        ("Low",(.19,-.13,-.26),.9,.20,.26)):
        data=bpy.data.lights.new(nm,"AREA")
        data.energy=power
        data.shape="RECTANGLE"
        data.size=width
        data.size_y=height
        o=bpy.data.objects.new(nm,data)
        s.collection.objects.link(o)
        o.location=loc
        aim(o,(0,-.035,0))
    s.world=bpy.data.worlds.new("Grey fill")
    s.world.use_nodes=True
    bg=next(n for n in s.world.node_tree.nodes if n.type=="BACKGROUND")
    bg.inputs["Color"].default_value=(.47,.48,.46,1)
    bg.inputs["Strength"].default_value=.25
    cam=bpy.data.objects.new("Reference reading lamp",bpy.data.cameras.new("Lamp"))
    s.collection.objects.link(cam)
    s.camera=cam
    cam.data.type="ORTHO"
    cam.data.ortho_scale=.237
    cam.data.clip_start=.001
    cam.data.clip_end=5
    s.render.engine="CYCLES"
    s.cycles.device="CPU"
    s.cycles.samples=28
    s.cycles.use_denoising=True
    s.render.threads_mode="FIXED"
    s.render.threads=6
    s.render.resolution_x=600
    s.render.resolution_y=496
    s.render.resolution_percentage=100
    s.view_settings.view_transform="AgX"
    for name,dir in (("01-aisle",(-154,-323.72,-22.9)),("02-front-three-quarter",(-.57,-.83,.05)),
                     ("03-profile",(-1,0,.0)),("04-pillow",(-12,-76.72,-77.9))):
        target=Vector((0,-.032,0))
        cam.location=target+Vector(dir).normalized()*.65
        aim(cam,target)
        s.render.filepath=str(grey/(name+".png"))
        bpy.ops.render.render(write_still=True)


if __name__=="__main__":
    if "--clay" in sys.argv: render()
    else: export()
