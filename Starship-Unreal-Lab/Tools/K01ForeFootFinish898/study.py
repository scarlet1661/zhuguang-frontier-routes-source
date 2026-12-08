"""K-01 fore foot: finish the visible lock cartridge, fork faces and linkage pin retainers."""
from pathlib import Path
import sys
import math
import json

import bpy
import bmesh
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01ForeFootLock897 import study as lock
a=lock.a
base=lock.base
OUT=base.LAB/'Automation/Evidence'/HERE.name
TAU=math.tau


def solid(name,verts,faces,mats,indices,group,smooth=None):
    ob=base.mesh(name,verts,faces,mats[0],group)
    for mat in mats[1:]:ob.data.materials.append(mat)
    bm=bmesh.new();bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(ob.data);bm.free()
    ob.data.polygons.foreach_set('material_index',np.asarray(indices,dtype=np.int32))
    if smooth is not None:ob.data.polygons.foreach_set('use_smooth',np.asarray(smooth,dtype=bool))
    return ob


def brushed(name,color,metal,rough,grain=0.0):
    mat=base.material(name,color,metal,rough)
    if not grain:return mat
    nt=mat.node_tree;shader=nt.nodes.get('Principled BSDF')
    tex=nt.nodes.new('ShaderNodeTexCoord')
    noise=nt.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=1350
    noise.inputs['Detail'].default_value=2
    nt.links.new(tex.outputs['Object'],noise.inputs['Vector'])
    ramp=nt.nodes.new('ShaderNodeMapRange')
    ramp.inputs['To Min'].default_value=rough-.065;ramp.inputs['To Max'].default_value=rough+.065
    nt.links.new(noise.outputs['Fac'],ramp.inputs['Value']);nt.links.new(ramp.outputs['Result'],shader.inputs['Roughness'])
    bump=nt.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=grain
    bump.inputs['Distance'].default_value=.000075
    nt.links.new(noise.outputs['Fac'],bump.inputs['Height']);nt.links.new(bump.outputs['Normal'],shader.inputs['Normal'])
    return mat


def radial(name,cx,cz,profile,materials,group):
    # Profile entries describe a machined cross-section. Hexes use radial
    # intersection with true flats; the socket bottom is modeled below its lip.
    n=72
    angles=TAU*np.arange(n)/n
    verts=[];faces=[];indices=[];smooth=[]
    for y,r,hexagon,mi in profile:
        rr=r*np.cos(math.pi/6)/np.cos((angles+math.pi/6)%(math.pi/3)-math.pi/6) if hexagon else np.full(n,r)
        verts.extend(np.column_stack([cx+rr*np.cos(angles),np.full(n,y),cz+rr*np.sin(angles)]))
    for i,(y,r,h,mi) in enumerate(profile[:-1]):
        for j in range(n):faces.append([i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j])
        indices.extend([mi]*n);smooth.extend([not h and not profile[i+1][2] and abs(profile[i+1][0]-y)>.015]*n)
    for i,mi in [(0,0),(len(profile)-1,profile[-1][-1])]:
        faces.append(list(range(i*n,(i+1)*n)));indices.append(mi);smooth.append(False)
    return solid(name,verts,faces,materials,indices,group,smooth)


def cartridge():
    # One continuous upper casting from the fork to the rear cap. A lower
    # barrel starts only where the inspection opening ends. The same indexed
    # section is shared by both sides of the barrel.
    xs,zz=lock.X,lock.Z
    # y, half-width, half-height, crown offset, rounded-square exponent,
    # lower extent of the viewing arch in degrees, bore radius.
    stations=[
        (199.85,5.45,5.1,.38,2.45,-6,3.72),(200.5,5.72,5.40,.45,2.6,-7,3.82),
        (201.6,5.55,5.49,.55,2.6,2,3.90),(203.3,5.05,5.31,.59,2.55,21,4.02),
        (206.2,4.90,5.15,.58,2.43,38,4.05),(210.5,4.84,5.08,.58,2.4,45,4.09),
        (214.4,4.87,5.03,.57,2.40,48,4.10),(217.5,5.00,4.98,.53,2.52,49,4.04),
        (219.8,5.22,5.03,.49,2.7,46,3.94),(221.3,5.43,5.05,.48,2.86,39,3.84),
        (222.6,5.55,5.13,.46,2.92,28,3.69),(224.,5.56,5.12,.45,3.1,10,3.60),
        (225.2,5.40,5.01,.44,3.25,-11,3.58),(226.3,5.23,4.90,.43,3.35,-38,3.58),
        (227.2,5.16,4.82,.43,3.36,-65,3.58),(227.55,5.14,4.80,.43,3.36,-81,3.58),
        (227.61,5.135,4.795,.43,3.36,-90,3.58),(228.6,5.10,4.75,.42,3.38,-90,3.58),
        (237.,4.85,4.55,.37,3.32,-90,3.58),(239.5,4.72,4.50,.30,3.08,-90,3.58),
        (241.0,4.49,4.36,.19,2.7,-90,3.58),(242.03,4.22,4.18,.07,2.26,-90,3.58),
        (242.65,4.11,4.12,0,2.05,-90,3.58)]
    n=72
    vertices=[];index={};faces=[];mats=[];sm=[]
    def vertex(p):
        key=tuple(np.round(p,6))
        if key not in index:index[key]=len(vertices);vertices.append(p)
        return index[key]
    def face(ids,m=0,s=True):
        faces.append(ids);mats.append(m);sm.append(s)
    def strip(r0,r1,m=0,s=True):
        for j in range(len(r0)-1):face([r0[j],r0[j+1],r1[j+1],r1[j]],m,s)
    rings=[]
    for y,rx,rz,off,powr,alpha,ri in stations:
        alpha=math.radians(alpha)
        ang=np.linspace(alpha,math.pi-alpha,n+1)
        co=np.cos(ang);si=np.sin(ang)
        rr=(abs(co/rx)**powr+abs(si/rz)**powr)**(-1/powr)
        outer=[vertex((xs+r*c,y,zz+off+r*z)) for r,c,z in zip(rr,co,si)]
        inner=[vertex((xs+ri*c,y,zz+ri*z)) for c,z in zip(co,si)]
        rings.append((outer,inner))
    for (oa,ia),(ob,ib) in zip(rings,rings[1:]):
        strip(oa,ob);strip(ia,ib,1)
        if oa[0]!=oa[-1]:
            for j in (0,n):face([oa[j],ob[j],ib[j],ia[j]],2,True)
    for i in (0,-1):strip(rings[i][0],rings[i][1],1,False)
    ob=solid('Windowed actuator casting',vertices,faces,[enamel,oxide,cutmetal],mats,a.F,sm)
    for sign in (-1,1):
        mill=a.box('Service flat mill',(xs+sign*6.27,233.8,zz+.45),(4,10.5,3.9),enamel,[],.52)
        for mod in list(mill.modifiers):
            bpy.context.view_layer.objects.active=mill
            bpy.ops.object.modifier_apply(modifier=mod.name)
        a.cut(ob,mill)
    a.bevel(ob,.16)
    return ob


def curved_tube(name,points,r,mat,group):
    # Make a mesh so all elbows participate in the same sweep checks as the casting.
    pts=np.asarray(points);normals=np.gradient(pts,axis=0);normals/=np.linalg.norm(normals,axis=1)[:,None]
    seed=np.array([1.,0,0]);ang=np.arange(20)*TAU/20;verts=[]
    for p,d in zip(pts,normals):
        u=np.cross(d,seed);u/=np.linalg.norm(u);v=np.cross(d,u)
        verts.extend(p+r*(np.cos(ang)[:,None]*u+np.sin(ang)[:,None]*v))
    f=[[20*i+j,20*i+(j+1)%20,20*(i+1)+(j+1)%20,20*(i+1)+j] for i in range(len(pts)-1) for j in range(20)]
    f+=[list(range(20)),list(range(len(verts)-20,len(verts)))]
    return solid(name,verts,f,[mat],[0]*len(f),group,[True]*(len(f)-2)+[False,False])


def service_line():
    x=lock.X+.4;y=233.8;z=-92.03;bend=1.45
    # The short rigid tube starts at the cylinder port and terminates in the
    # stationary fork, with a formed elbow instead of a sharp diagonal junction.
    pts=[(x,y,-95.0),(x,y,z-bend)]
    pts.extend((x,y-bend+bend*math.cos(t),z-bend+bend*math.sin(t)) for t in np.linspace(0,math.pi/2,13)[1:])
    pts.extend([(x,205.5,z),(x,200.7,z)])
    line=curved_tube('Bent pilot pipe',pts,.53,hardline,a.F)
    fittings=[]
    for name,p,q in [('Body compression nut',(x,y,-95.62),(x,y,-94.22)),
                     ('Head compression nut',(x,199.80,z),(x,202.75,z))]:
        ob=a.pin(name,p,q,1.52,cutmetal,a.F,6);a.bevel(ob,.15);fittings.append(ob)
    for name,p,q in [('Body ferrule',(x,y,-94.30),(x,y,-93.82)),
                     ('Head ferrule',(x,202.7,z),(x,203.36,z))]:
        ob=a.pin(name,p,q,.91,bronze,a.F);a.bevel(ob,.12)
    return line,fittings


def finish_link_eyes():
    heads=[ob for group in [a.F,a.P] for ob in group if ob.name.startswith('Captive pin head')]
    for head in heads:
        group=a.F if head in a.F else a.P
        tr=base.tri_world(head)
        lo,hi=lock.bounds(tr);x,y,z=(lo+hi)/2
        y=round(float(hi[1]-7.05),2)
        group.remove(head);base.dispose([head])
        # A thin machined rim catches the light around the oxide-treated pin;
        # the hex socket has a real floor beyond the end of the original pin.
        profile=[(y+6.21,4.02,False,0),(y+6.34,4.23,False,1),(y+6.52,4.23,False,1),
                 (y+6.68,4.02,False,0),(y+6.68,3.75,False,0),(y+7.21,3.58,False,0),
                 (y+7.51,3.26,False,0),(y+7.51,1.62,True,1),(y+7.27,1.43,True,2),
                 (y+6.90,1.43,True,2)]
        radial('Machined captive pivot cap',x,z,profile,[oxide,cutmetal,socket],group)


def ear_relief(ear,y,outward):
    # Taper the shallow recess as the ear narrows toward the root. Both
    # cheeks keep all of the original material nearest the pin bore.
    path=[(466.4,-80.7),(468.2,-81.4),(471.8,-86.6),(475.2,-94.0),
          (474.7,-95.1),(472.1,-94.65),(469.4,-89.3),(467.5,-84.7)]
    face=y+outward*1.7
    tool=a.channel('Fork milling tool',path,face+outward*.10,1.16,socket,[])
    for mod in list(ear.modifiers):
        bpy.context.view_layer.objects.active=ear;bpy.ops.object.modifier_apply(modifier=mod.name)
    a.cut(ear,tool);a.bevel(ear,.21)
    ear.data.materials[0]=enamel


def replace_surfaces(ears):
    global enamel,oxide,cutmetal,socket,hardline,bronze
    enamel=brushed('Sage / fine-grain baked enamel',(.245,.284,.248),.47,.34,.14)
    oxide=brushed('Graphite / nitrided steel',(.099,.124,.130),.69,.32,.08)
    cutmetal=brushed('Machined shoulder / satin steel',(.39,.43,.42),.78,.34,.045)
    socket=brushed('Recess / oiled steel',(.038,.048,.048),.59,.40)
    hardline=brushed('Drawn tube / warm stainless',(.38,.345,.275),.80,.32,.04)
    bronze=brushed('Fitting / dark bronze',(.39,.25,.105),.70,.36)
    before={ob for group in a.GROUPS.values() for ob in group}
    remove=['Release cylinder','Cylinder blind cap','Cradle end ring','Actuator cradle return','Moving indicator collar']
    for group in [a.F,a.GROUPS['slide bolt']]:
        for ob in list(group):
            if any(ob.name.split('.')[0]==k for k in remove):
                lock.NEW.pop(ob,None);group.remove(ob);base.dispose([ob])
    housing=cartridge()
    lock.tube('Sealed inner cylinder liner',222.7,242.64,3.59,3.21,oxide,a.F)
    # The cap screws into the body behind a narrow recessed seal. One hex
    # drive is accessible at the outboard end.
    cap=[(242.60,4.00,False,1),(242.75,4.08,False,0),(242.99,4.08,False,0),
         (243.06,3.90,False,2),(243.34,3.9,False,2),(243.47,4.02,False,1),
         (243.77,4.02,False,1),(244.16,3.66,False,0),(244.17,2.85,False,0),
         (244.27,2.72,True,1),(244.50,2.56,True,1),(244.50,1.46,True,1),
         (244.30,1.26,True,2),(243.64,1.26,True,2)]
    radial('Service cap / recessed hex',lock.X,lock.Z,cap,[oxide,cutmetal,socket],a.F)
    amber=brushed('Indicator / ochre anodised collar',(.60,.325,.053),.55,.32)
    travel=[(204.3,2.92,False,1),(204.55,3.30,False,0),(205.87,3.30,False,0),
            (206.13,3.08,False,1),(206.20,2.74,False,0)]
    ring=radial('Moving indicator collar',lock.X,lock.Z,travel,[amber,bronze],a.GROUPS['slide bolt'])
    for ob,y,sign in zip(ears,(lock.GUIDE_INNER,lock.GUIDE_OUTER),(-1,1)):
        ear_relief(ob,y,sign)
    line,fittings=service_line()
    finish_link_eyes()
    for role,group in a.GROUPS.items():
        for ob in group:
            if ob not in before or ob in ears:lock.NEW[ob]=role
    return housing,ring,line,fittings


def check_pipe(housing,line,fittings,ear):
    tree=lambda ob:base.stock.tree(base.tri_world(ob))
    pairs=[(fittings[0],housing),(fittings[1],ear),(line,fittings[0]),(line,fittings[1])]
    # The solid tubes seat inside both compression nuts. For the two coaxial
    # interfaces, verify insertion on the axis, which is not a surface crossing.
    check={p.name+' / '+q.name:bool(tree(p).overlap(tree(q))) for p,q in pairs}
    _,top=lock.bounds(base.tri_world(fittings[0]))
    mn,_=lock.bounds(base.tri_world(line))
    _,nose=lock.bounds(base.tri_world(fittings[1]))
    assert top[2]-mn[2]>.55 and nose[1]-mn[1]>.55
    assert check[pairs[0][0].name+' / '+pairs[0][1].name] and check[pairs[1][0].name+' / '+pairs[1][1].name]
    return dict(bodyPipeSeatCm=round(float(top[2]-mn[2]),2),forkPipeSeatCm=round(float(nose[1]-mn[1]),2),
                housingAndForkSocketsAttached=True)


def render_view(name,aim,direction,width,cut=True):
    # Use the A2 camera recipe, with all output explicitly scoped to this study.
    lock.draw(name,aim,direction,width,cut)


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    lock.OUT=OUT
    raw=lock.prepare()
    near,liner,bolt,ears=lock.install_lock()
    bpy.context.view_layer.update()
    housing,ring,line,fittings=replace_surfaces(ears)
    bpy.context.view_layer.update()
    seats=check_pipe(housing,line,fittings,ears[1])
    geo={ob:base.tri_world(ob) for obs in a.GROUPS.values() for ob in obs}
    report=lock.validate(raw,geo,near,liner,bolt,ears)
    report.update(seats)
    (OUT/'checks.json').write_text(json.dumps(report,indent=2))
    assert not report['intersectingPairs'],report['intersectingPairs']
    assert report['firstFoldClearanceCm']>1.6 and report['engagedInnerEarWidthCm']>3.3
    if '--measure' in sys.argv:return
    lock.animate(lock.controllers())
    render_view('mounted',[451,180,-110],(.33,-1,.15),3.35,False)
    render_view('cut',[451,180,-110],(.79,-.78,.08),2.16)
    for frame,tag in [(1,'locked'),(11,'released')]:
        a.scene.frame_set(frame)
        render_view(tag,[472,208,-99],(.88,-.58,.08),1.03)
    a.scene.frame_set(1)
    render_view('end-face',[473,217,-99],(.43,-1,.075),.87)
    # Neutral clay views show which details are actually modeled.
    clay=base.material('Review clay',(.39,.39,.39),.12,.48)
    a.scene.view_layers[0].material_override=clay
    render_view('clay-quarter',[462,201,-109],(.92,-.62,.055),1.78)
    render_view('clay-end',[468,206,-109],(-.56,-1,.065),1.84)
    a.scene.view_layers[0].material_override=None
    a.scene.render.resolution_percentage=70
    for i in range(41):
        a.scene.frame_set(i+1)
        render_view(f'cycle-{i:02}',[449,187,-111],(.82,-.72,.06),2.25)
    a.scene.frame_set(1)
    a.scene.render.resolution_percentage=100
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'K01-A3-downlock-finish.blend'),compress=True)

if __name__=='__main__':main()
