"""Local R13 rework: a drawn working shoulder, folded nose and fitted underside bearings."""
from bisect import bisect_right
import math

import bmesh
import bpy
from mathutils import Vector


def eased(t):
    t=max(0.,min(1.,t))
    return t*t*(3.-2.*t)


def interpolate(x,table):
    for (a,u),(b,v) in zip(table,table[1:]):
        if x<=b:
            return u+(v-u)*max(0.,x-a)/(b-a)
    return table[-1][1]


def solid_update(mesh):
    mesh.update()
    mesh.set_sharp_from_angle(angle=math.radians(42.))


def sheet_color(obj):
    mesh=obj.data
    material=bpy.data.materials['Instrument bridge | blue graphite powder coat']
    if material.name not in mesh.materials.keys():
        mesh.materials.append(material)
    index=mesh.materials.find(material.name)
    for face in mesh.polygons:
        if face.material_index==0:
            face.material_index=index


def slope_and_fold(obj):
    """Re-form the entire sheet perpendicular to the free edge, keeping both face skins."""
    mesh=obj.data
    n=38
    assert len(mesh.vertices)%n==0
    # Developed section of the returned lip, measured from the old trim line.
    # The vertical leg fits on the outer face of the original rear cheek.
    curve=[(0.,.03,-4.85),(.16,.04,-3.75),(.43,.07,-2.68),
           (.85,.19,-1.76),(1.55,.58,-.94),(3.55,2.63,-.17),(5.55,5.55,0.)]
    xs=[(a,b) for a,b,c in curve]
    zs=[(a,c) for a,b,c in curve]
    meshverts=mesh.vertices
    for k in range(0,len(meshverts),n):
        x=meshverts[k].co.x
        lo=665.45
        d=max(0.,x-lo)
        a=abs(meshverts[k].co.y)
        b=abs(meshverts[k+16].co.y)
        # Blend the shallow draw into an uncut margin at all four bearings.
        die=eased((d-4.8)/7.3)*eased((737.7-x)/7.0)
        for j in range(n):
            v=meshverts[k+j]
            f=(abs(v.co.y)-a)/(b-a)
            draw=eased((f-.066)/.115)*eased((.933-f)/.122)
            v.co.z-=1.46*draw*die
            if d<=5.55:
                nx=interpolate(d,xs)
                nz=interpolate(d,zs)
                # The lower skin follows the neutral axis of the rolled edge,
                # so a real, closed sheet gauge remains around the vertical leg.
                underside=(1. if 19<=j<=35 else .60 if j in (18,36) else .16 if j in (17,37) else 0.)
                tip=1-eased((d-.43)/3.2)
                v.co.x=lo+nx+.60*underside*tip
                v.co.z+=nz+.46*underside*tip
    sheet_color(obj)
    # Keep the paint UVs in the original sheet's developed coordinates.
    solid_update(mesh)


def give_front_a_return(obj):
    # The former white fore triangle appeared to continue the ivory upright.
    # A subdued folded wing end separates the glass moulding from the console.
    sheet_color(obj)
    solid_update(obj.data)


def height(obj,x,y,from_below):
    origin=Vector((x,y,8 if from_below else 179))
    ok,p,_,_=obj.ray_cast(origin,Vector((0,0,1 if from_below else -1)))
    if not ok:
        raise ValueError(f'{obj.name} has no seat for {(round(x,3),round(y,3))}')
    return p.z


def ylimits(obj,x):
    v=obj.data.vertices
    # Rows on the top skin of the panel have real non-parallel edges.
    rows=[(v[i].co.x,abs(v[i].co.y),abs(v[i+16].co.y)) for i in range(0,len(v),38)]
    pos=max(0,min(len(rows)-2,bisect_right([r[0] for r in rows],x)-1))
    a,b=rows[pos:pos+2]
    w=max(0.,min(1.,(x-a[0])/(b[0]-a[0])))
    return a[1]+w*(b[1]-a[1]),a[2]+w*(b[2]-a[2])


def form_cheek(obj,shoulder,side):
    # Old return followed the local pressure rib even above the opaque panel.
    # Re-form the upper edge along the sheet, giving the lip a bearing at each Y.
    vs=obj.data.vertices
    assert len(vs)==11*18
    a,b=ylimits(shoulder,666.24)
    fractions=(0.,.045,.12,.3,.51,.72,.88,.97,1.)
    for row in range(11):
        for j in range(18):
            v=vs[row*18+j]
            f=fractions[j if j<9 else 17-j]
            # Carry the wall skin forward into the roll with a small rebate
            # behind its lower edge; keep the original installed bottom foot.
            top_height=height(shoulder,668.35,side*(a+.23+(b-a-.46)*f),True)
            z=v.co.z
            t=eased((z-(top_height-30.))/23.)
            if t==0: continue
            dest_y=side*(a+.32+(b-a-.64)*f)
            dest_x=666.15+.06*math.sin(f*math.pi)+(1.02 if j>=9 else 0.)
            v.co.x+=(dest_x-v.co.x)*t
            # Below the top rebate the outboard heel must keep following the
            # real pressure shell as it flares out over the original liner.
            edge_turn=eased((z-(top_height-6.))/4.)
            v.co.y+=(dest_y-v.co.y)*edge_turn
            if row>=8:
                # Use the underside at the actual upper-web point. The nose
                # curls steeply, so a Z taken farther inboard penetrates it.
                inner,outer=ylimits(shoulder,v.co.x)
                v.co.y=side*max(inner+.15,min(outer-.15,abs(v.co.y)))
                underside=height(shoulder,v.co.x,v.co.y,True)
                contact=.025 if j in (1,7,10,16) else -.14
                v.co.z=min(z,underside+contact-(10-row)*.42)
    solid_update(obj.data)


def bearing(obj,panel,side,center,half):
    # The old supports sampled the sheet at their centre only. At X778 the
    # leading flange pierced both upper skins. Each flange and its web now
    # follow the exact lower-fibre Z at their own X and Y.
    profile=((-1.,0.),(-1.,-.29),(-.81,-.42),(-.60,-.45),(-.37,-.79),(-.30,-2.1),
             (.30,-2.1),(.37,-.79),(.60,-.45),(.81,-.42),(1.,-.29),(1.,0.),
             (.64,0.),(.3,0.),(0.,0.),(-.3,0.),(-.64,0.))
    n=len(profile)
    rows=[]
    for step in range(61):
        f=step/60.
        row=[]
        for frac,zoffset in profile:
            x=center+frac*half
            a,b=ylimits(panel,x)
            y=side*(a+.44+(b-a-.88)*f)
            base=height(panel,x,y,True)
            # Spring contact lands at both ends. The span lies a fraction
            # below the sheet, including the pressed centre.
            gap=-.030+.275*eased(min(f,1-f)/.095)
            row.append((x,y,base-gap+zoffset))
        rows.append(row)
    faces=[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j)
           for i in range(len(rows)-1) for j in range(n)]
    faces.extend([tuple(reversed(range(n))),tuple(range((len(rows)-1)*n,len(rows)*n))])
    mesh=bpy.data.meshes.new(obj.name+' | drawn to lower skin')
    mesh.from_pydata([v for row in rows for v in row],[],faces)
    for m in obj.data.materials: mesh.materials.append(m)
    for p in mesh.polygons:
        p.material_index=2
        p.use_smooth=False
    bm=bmesh.new();bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(mesh);bm.free()
    mesh.update()
    layer=mesh.uv_layers.new(name='UVMap')
    for p in mesh.polygons:
        u,v=((1,2),(0,2),(0,1))[max(range(3),key=lambda i:abs(p.normal[i]))]
        for li in p.loop_indices:
            co=mesh.vertices[mesh.loops[li].vertex_index].co
            layer.data[li].uv=(co[u]/22.,co[v]/22.)
    solid_update(mesh)
    obj.data=mesh


def apply():
    changed=[]
    for side,tag in ((-1,'Starboard'),(1,'Port')):
        def part(s):return bpy.data.objects[tag+' | '+s]
        aft=part('aft equipment shoulder')
        if 'k01_r14_folded' in aft:
            raise ValueError('R14 side has already been refitted')
        middle=part('pillar service tray')
        front=part('forward sill shoulder')
        cheek=part('rolled aft end cheek and lower return')
        slope_and_fold(aft)
        give_front_a_return(front)
        bpy.context.view_layer.update()
        form_cheek(cheek,aft,side)
        out=[aft,front,cheek]
        for center,half,panel in ((669,2.9,aft),(778,2.65,middle),(883,2.45,front)):
            ob=part('under-tray bearing channel '+str(center))
            bearing(ob,panel,side,center,half)
            out.append(ob)
        aft['k01_r14_folded']=True
        changed.extend(o.name for o in out)
    bpy.context.view_layer.update()
    return changed
