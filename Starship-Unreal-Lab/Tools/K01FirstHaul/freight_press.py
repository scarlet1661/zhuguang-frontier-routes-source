"""K01 reusable packing system, independent insulated 1 U / machinery 4 U.
All stations are in centimetres relative to a live case pallet node. The freight
placards and restraint band lines stay registered on their original datums.
Can be run with normal Python for geometry checks without opening Blender.
"""
import math,sys,json
from pathlib import Path

# tile indices in freight_finish
PORCELAIN,LINEN,CHROME,TITANIUM,GRAPHITE,RUBBER,GRIP,ORANGE,PALE,SPRUCE,PEA,FOIL,MARK,CLEAT,THREAD,VOID=range(16)

def geometry(big=False):
    B=55.75 if big else 27.
    height=103.5 if big else 50.
    rim=height-(10.6 if big else 8.4)
    paint,foot,lip=(SPRUCE,PEA,FOIL) if big else (LINEN,PALE,PORCELAIN)
    V=[];F=[];M=[];ID=[];parts=[]
    def face(keys,tile):
        F.append(tuple(keys));M.append(tile);ID.append(len(parts))
    def loft(title,axis,u,v,w,h,r,steps,div=1):
        # Positive depth is always outboard, so the two latch pairs mirror.
        # Each ring is fully welded. Fillets are real cut sections.
        s=1. if axis>0 else -1.
        def project(x,y,d):
            if abs(axis)==3:return x*s,y,d*s
            if abs(axis)==2:return -s*x,d*s,y
            return d*s,x*s,y
        def record(d,trim):
            radius=max(.035,min(r-trim,w/2-trim-.02,h/2-trim-.02))
            a=w/2-trim-radius;b=h/2-trim-radius
            assert min(a,b)>.001 and r>0,(title,w,h,r,trim)
            row=[]
            for k,(p,q) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
                for j in range(div+1):
                    phi=(k+j/div)*math.pi*.5
                    x=u+p*a+math.cos(phi)*radius;y=v+q*b+math.sin(phi)*radius
                    row.append(len(V));V.append(project(x,y,d))
            return row
        start=len(V)
        old=None
        for d,off,tile in steps:
            row=record(d,off)
            if old is None:face(reversed(row),tile)
            else:
                for j in range(len(row)):face([old[j-1],old[j],row[j],row[j-1]],tile)
            old=row
        face(old,tile)
        parts.append([title,start,len(V)])
    def bead(id,axis,u,v,w,h,inset,up,tile,r=.4,round=.14,div=1):
        deep=min(round,(up-inset)*.7,min(w,h)*.32)
        assert deep>0,(id,inset,up)
        loft(id,axis,u,v,w,h,r,[(inset,0.,tile),(up-deep,0.,tile),(up,deep,tile)],div)
    def pin(ax,x,z,d,s=.88):
        bead('captive washer',ax,x,z,1.28*s,1.28*s,d-.09,d+.07,TITANIUM,.54*s,.055,2)
        bead('recessed head',ax,x,z,.76*s,.76*s,d+.045,d+.125,CHROME,.30*s,.05,1)
        bead('key seat',ax,x,z,.43*s,.43*s,d+.094,d+.139,GRAPHITE,.18*s,.019)
    # A foam-lined carrier inside, pressure skin spanning the two end collars.
    loft('lower tub',3,0,0,47.8,2*B-2.25,2.36,[
        (1.22,1.,GRAPHITE),(3.15,.28,foot),(5.72,.28,foot),(6.08,0.,paint),
        (rim-2.,0.,paint),(rim-.6,.25,foot)],3)
    loft('stacking shoe',3,0,0,50.,2*B,3.24,[
        (0.,.45,RUBBER),(.55,0.,RUBBER),(1.56,0.,GRAPHITE),
        (1.66,.35,GRAPHITE),(2.,.35,VOID),(2.15,0.,TITANIUM),(3.76,0.,foot),(4.43,.73,foot)],3)
    loft('compressible bead',3,0,0,49.5,2*B-.5,2.89,[
        (rim-1.35,.22,foot),(rim-1.03,0.,lip),(rim-.48,0.,lip),
        (rim-.39,.36,GRAPHITE),(rim+.48,.36,RUBBER),(rim+.57,0.,TITANIUM),(rim+.95,0.,CHROME)],3)
    loft('pressure cap',3,0,0,49.7,2*B-.3,3.15,[
        (rim+.91,.07,lip),(rim+1.1,0.,foot),(height-3.9,0.,lip),
        (height-3.51,.38,lip),(height-3.19,.38,foot),
        (height-1.42,.98,lip),(height-1.12,1.45,lip)],3)
    # A shallow negative panel between two skids, safe for an interlayer mat.
    bead('recess seal',3,0,0,21.,2*B-9.6,height-1.15,height-.97,GRAPHITE,1.22)
    bead('inspection plug',3,0,0,20.35,2*B-10.25,height-1.,height-.68,foot,1.23,.20,2)
    for k in (-1,1):
        bead('moulded lid return',3,16*k,0,8.75,2*B-2.88,height-1.86,height,lip,1.43,.48,2)
        bead('lid index',3,0,k*(B-9.77),15.,3.,height-.69,height-.5,TITANIUM,.63)
        bead('lid loop',3,0,k*(B-9.77),10.,1.32,height-.57,height-.29,GRIP,.54,.11,2)
    # The spare and consumable cases share the pallet mounting. Both the
    # foam shoe and the upper crush lips are flush inside the sling envelope.
    for sign in (-1,1):
        ax=2*sign
        Z=51.858 if big else 25.375
        bead('shipping window',ax,0,Z,27.75,10.94,B-1.34,B-.145,GRAPHITE,.88,.23)
        bead('label land',ax,0,Z,26.53,9.47,B-.26,B,TITANIUM,.36,.10)
        Zgrip=height-(25.1 if big else 15.67)
        bead('escape bevel',ax,0,Zgrip,19.5,6.65,B-1.54,B-.88,foot,1.55,.35,2)
        bead('finger return',ax,0,Zgrip,17.85,5.54,B-.94,B-.82,VOID,1.56,.065,3)
        for g in (-1,1):
            bead('handle saddle',ax,g*7.58,Zgrip+.16,2.69,4.83,B-1.23,B-.05,TITANIUM,.88,.18)
            bead('handle standoff',ax,g*7.56,Zgrip+.41,1.65,2.25,B-.21,B,CHROME,.35,.1)
        bead('retractable grip',ax,0,Zgrip+.39,14.39,2.06,B-.24,B-.035,GRIP,.49,.16,2)
        bead('end relief plate',ax,0,11.6,23.2,10.88,B-1.4,B-.29,foot,1.76,.4,2)
        for m in (-1,0,1):
            bead('raised impact spline',ax,6.28*m,11.53,3.81,8.58,B-.4,B-.04,paint,.89,.31)
        if big:
            for g in (-1,1):
                bead('motor waist',ax,0,Z+g*9.75,35.21,3.82,B-1.17,B-.24,foot,.8,.38)
            bead('steel recessed frame',ax,0,29.,26.21,18.1,B-1.32,B-.36,foot,1.9,.41)
            for k in (-1,0,1):
                bead('motor armour',ax,7.*k,29.,4.63,15.3,B-.46,B-.02,paint,1.45,.38)
        for g in (-1,1):
            # Dedicated restraint lands for x=+/-16 cm. Not over the central label.
            bead('tie land',ax,g*17.68,(rim+2.72)*.5,5.48,rim-4.50,B-1.47,B-.14,foot,.95,.38)
            bead('wearing strip',ax,g*17.65,(rim+2.72)*.5,3.95,rim-7.9,B-.16,B-.035,lip,.69,.095)
            bead('cap bridge',ax,g*16.,height-4.,7.2,5.32,B-.88,B,foot,.68,.27)
        for d in (-1,1):
            # Lever shrouds cross lid gasket, but stay clear of the top graphic.
            at=10.36*d
            bead('latch bowl',ax,at,rim+1.02,4.72,7.,B-1.34,B-.155,GRAPHITE,.64,.17)
            bead('over-centre clasp',ax,at,rim+.66,3.03,4.96,B-.27,B-.065,CHROME,.31,.15)
            bead('lever tab',ax,at,rim+.4,2.05,2.43,B-.13,B,ORANGE,.2,.1)
        end=sign
        Z=height*.5
        bead('end packet carrier',end,0,Z,33.,23.54,23.3,24.6,foot,1.83,.35,2)
        bead('end gasket',end,0,Z,31.95,21.69,24.47,24.93,GRAPHITE,1.05,.2,2)
        bead('chart land',end,0,Z,30.48,20.43,24.82,25.,TITANIUM,.39,.08)
        for t in (-1,1):
            loc=t*(B-5.14)
            bead('end post',end,loc,(rim+2.35)*.5,5.39,rim-4.13,23.15,24.98,foot,1.18,.45,2)
            bead('grommet',end,loc,(rim+2.35)*.5,2.56,rim-9.3,24.7,25.,GRIP,.96,.18,2)
            bead('lid end label',end,t*7.5,height-5.86,11.,1.4,24.64,24.94,ORANGE if t<0 else GRAPHITE,.32,.065)
            pin(end,loc,height-5.,24.83,.85)
        if big:
            for g in (-1,1):
                for j in range(3):
                    loc=(22.8+j*10.91)*g
                    bead('end impact rib',end,loc,(rim+2.35)*.5,6.42,rim-7.4,23.81,24.9,foot,1.7,.54)
                    for k in (-1,1):pin(end,loc,(rim+2.4)*.5+k*(rim*.5-7.1),24.853,.60)
                zm=24 if g<0 else 76
                bead('pressure relief',end,0,zm,31.,22.,23.6,24.37,foot,2.91,.57,2)
                for j in (-1,0,1):
                    bead('waist press',end,0,zm+5.8*j,28.,3.7,24.22,24.8,paint,1.08,.47)
        else:
            bead('fork shield',end,0,8.47,32.,4.93,23.47,24.57,foot,.93,.29)
            for t in (-1,1):
                pin(end,t*13,8.5,24.51)
                bead('blind insertion',end,t*6.62,8.5,9.62,2.06,24.47,24.71,GRIP,.46,.14)
    return V,F,M,parts,ID

def report(big):
    from collections import Counter
    V,F,M,parts,ID=geometry(big)
    T=103.5 if big else 50.
    D=55.75 if big else 27.
    e=Counter()
    for f in F:
        e.update((f[j-1],f[j]) for j in range(len(f)))
    assert all(n==1 and e[(b,a)]==1 for (a,b),n in e.items())
    bounds=[min(v)for v in zip(*V)]+[max(v)for v in zip(*V)]
    goal=[-25.,-D,0.,25.,D,T]
    assert max(abs(p-q) for p,q in zip(bounds,goal))<1e-5,bounds
    for j in (1,-1):
        for ax,half,u,m,h in [(0,25.,15.,T*.5,10.),(1,D,13.,51.858 if big else 25.375,4.5)]:
            for p in V:
                if abs(p[1-ax])<=u and abs(p[2]-m)<=h:
                    assert p[ax]*j<half+.05
    return dict(parts=len(parts),triangles=sum(len(f)-2 for f in F),bounds=bounds,watertight=len(e)//2)

def export(target,big):
    import bpy,bmesh
    bpy.ops.wm.read_factory_settings(use_empty=True)
    name='SM_Insulated4' if big else 'SM_Insulated1'
    V,F,M,parts,ID=geometry(big)
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata([(x*.01,-y*.01,z*.01)for x,y,z in V],[],[list(reversed(face)) for face in F])
    assert not mesh.validate()
    mesh.materials.append(bpy.data.materials.new('M_Freight'))
    mesh.update()
    size=mesh.uv_layers.new(name='UVMap')
    # Each broad wall uses a continuous planar projection through its creases.
    # Chamfer planes use the dominant normal of their own projection. Small
    # fasteners share the same zinc grain at one physical scale.
    extents=[]
    for _,a,b in parts:
        extents.append([(min(q),max(q))for q in zip(*V[a:b])])
    for p,t,serial in zip(mesh.polygons,M,ID):
        n=max(range(3),key=lambda q:abs(p.normal[q]))
        u,v=((1,2),(0,2),(0,1))[n]
        lim=extents[serial]
        def scale(q,a):
            lo,hi=lim[a]
            return (q-(hi+lo)/2.)/max(hi-lo,24. if t!=GRIP else 6.)
        for k in p.loop_indices:
            pp=V[mesh.loops[k].vertex_index]
            x=scale(pp[u],u)
            y=scale(pp[v],v)
            size.data[k].uv=((t%4+.5+.910*x)*.25,1.-(t//4+.5-.910*y)*.25)
    bm=bmesh.new()
    bm.from_mesh(mesh)
    assert all(e.is_manifold and e.is_contiguous for e in bm.edges)
    bmesh.ops.triangulate(bm,faces=list(bm.faces),quad_method='SHORT_EDGE')
    bm.normal_update()
    assert bm.calc_volume(signed=True)>0
    bm.to_mesh(mesh);bm.free()
    mesh.update()
    obj=bpy.data.objects.new(name,mesh)
    bpy.context.collection.objects.link(obj)
    obj.select_set(True)
    bpy.context.view_layer.objects.active=obj
    bpy.ops.export_scene.fbx(filepath=str(target/(name+'.fbx')),use_selection=True,object_types={'MESH'},
        axis_forward='-Y',axis_up='Z',apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',
        bake_space_transform=False,mesh_smooth_type='OFF',bake_anim=False,use_tspace=True)
    assert sum(1 for p in mesh.polygons if p.area<1.e-12)==0
    print(name,report(big))

if __name__=='__main__':
    data=[report(k) for k in (False,True)]
    if '--' in sys.argv:
        target=Path(sys.argv[sys.argv.index('--')+1])
        assert target.is_absolute() and target.name=='pressure103'
        for k in (False,True):export(target,k)
    else:print(data)
