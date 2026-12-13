"""Forming dies for K01 cargo-room inserts. Millimetre clearance is under the covers,
outside the shared C01/C02 rail contact planes; heights & vertices here are cm."""
import math,sys
from pathlib import Path
SHELL,FIELD,INOX,TIN,RUB,BUSH,PAD,ALARM,TREAD,SKID,CLAMP,ROUND,NUMBER,TRAY,STEP,LAMP=range(16)
class Die:
    def __init__(self):
        self.V=[];self.F=[];self.M=[];self.ID=[];self.pieces=[]
    def draw(self,plane,x,y,span,h,r,seq,bends=1):
        def pos(a,b,d):
            if plane==3:return x+a,y+b,d
            return x+(a if plane==2 else -a),-plane*d/2.,y+b
        def face(f,t):
            self.F.append(tuple(f));self.M.append(t);self.ID.append(len(self.pieces))
        first=len(self.V)
        last=None
        for d,st,pigment in seq:
            row=[]
            radius=min(max(.019,r-st),span*.5-st-.008,h*.5-st-.008)
            u,v=span*.5-st-radius,h*.5-st-radius
            assert min(radius,u,v)>.001,(x,y,span,h,r,seq)
            for k,(i,j)in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
                for m in range(bends+1):
                    a=math.pi*.5*(k+m/bends)
                    row.append(len(self.V))
                    self.V.append(pos(i*u+radius*math.cos(a),j*v+radius*math.sin(a),d))
            if not last:face(reversed(row),pigment)
            else:
                for j in range(len(row)):
                    face((last[j-1],last[j],row[j],row[j-1]),pigment)
            last=row
        face(last,pigment)
        self.pieces.append((first,len(self.V)))
    def returnlip(self,plane,x,y,w,h,r,a,b,material,depth=.23,div=1):
        d=min(depth,abs(b-a)*.66,w*.2,h*.21)
        self.draw(plane,x,y,w,h,r,[(a,0,material),(b-d if b>a else b+d,0,material),(b,d,material)],div)
    def screw(self,plane,x,y,start,scale=1.):
        for k,(p,r,H)in enumerate(((BUSH,1.54,.085),(INOX,1.18,.07),(RUB,.52,.052))):
            self.returnlip(plane,x,y,r*scale,r*scale,.49*r*scale,start-.045,start+H,p,.041,1 if k else 2)
            start+=H
def floor(c):
    # Existing yellow perimeter 76.75; floor at 1.65 to 1.72, tread at 2.12;
    # existing four-corner service hatch and catch plates stay at their datums.
    panels=[(-680.,-634.5),(-585.5,-480.36),(-479.64,-374.5),(-325.5,-248.5)]
    for j,(a,b) in enumerate(panels):
        x=.5*(a+b);w=b-a
        c.draw(3,x,0,w,151.,3.22,[(1.57,0,RUB),(1.96,0,TIN),(2.14,.46,SKID),(2.19,2.53,TIN),(2.065,3.11,RUB),(2.06,3.69,TREAD)],2)
        for s in (-1,1):
            for l in (-1,1):
                c.screw(3,x+s*(w/2-6),l*66.,2.057,1.5)
                c.screw(3,x+s*(w/2-6),l*13.,2.057,1.)
            c.returnlip(3,x,s*52.5,w-18,3.65,.7,2.028,2.175,TIN,.072,2)
            c.returnlip(3,x,s*52.5,w-21,1.85,.46,2.14,2.212,SKID,.065,2)
            # Recessed lift eyes, flush heel tabs to either side.
            c.returnlip(3,x,s*29.21,11.,3.21,1.,2.01,2.15,RUB,.075,2)
            c.returnlip(3,x,s*29.21,8.96,1.55,.34,2.09,2.272,INOX,.07)
        for l in (-1,1):c.screw(3,x,68.*l,2.051,1.12)
    for x in (-350.,-610.):
        for s in (-1,1):
            c.draw(3,x,s*57.5,48.,35.,2.,[(1.59,0,RUB),(2.12,0,SKID),(2.2,.38,TIN),(2.16,1.,STEP)],2)
        # Keyhole and a return along each removable inspection panel, between the stock screws.
        c.draw(3,x,0.,47.4,77.4,2.6,[(2.88,0,SKID),(3.04,0,TIN),(3.13,.53,SKID),(3.11,5.,SKID),(3.15,6.32,TIN),(3.18,7.2,TRAY)],2)
        for s in (-1,1):
            c.returnlip(3,x,s*21.,6.3,15.3,1.32,3.07,3.31,SKID,.19)
            c.returnlip(3,x,s*21.,4.66,13.4,1.,3.26,3.395,RUB,.072)
            c.returnlip(3,x+1.,s*21.,1.86,11.18,.55,3.36,3.58,INOX,.12,2)
    for s in (-1,1):
        # Straight channel is recessed behind the outboard rub-strip. The wheel
        # forks travel above 23 cm, this pan stops at 22.26 and inside the lip.
        p=-2*s
        for x in (-312.,-416.,-520.,-624.):
            c.draw(p,x,13.,100.,15.6,1.56,[(-137.2,0,RUB),(-136.,0,SKID),(-135.41,.89,TIN),(-135.37,1.6,TIN),(-135.89,2.63,SKID),(-135.9,3.,RUB)],2)
            for i in (-1,1):
                c.returnlip(p,x+42.*i,13.,5.1,8.6,.8,-135.96,-135.3,SKID)
                c.screw(p,x+42*i,13.,-135.35,1.51)
            c.returnlip(p,x,13.,69.,3.,.67,-135.98,-135.65,TRAY)
            for q in (-1,1):c.returnlip(p,x+q*31.,13.,4.,2.02,.49,-135.72,-135.55,ALARM)
def frame(c):
    for s in (-1,1):
        p=2*s
        for x in (-320.,-480.,-640.):
            for n,z in enumerate((105.75,184.25)):
                # Replace the old solid insert, leaving the frame and the C01
                # compression stops in contact at Y 308.60. No change to access.
                c.draw(p,x,z,132.,77.5,2.93,[
                    (-312.25,.0,SKID),(-309.65,0,TIN),(-308.74,.88,TIN),(-308.6,1.26,FIELD)],2)
                if x==-480 and s<0 or x==-640 and s>0 and n:continue
                # The two portions between the fasteners and lashing strip are a folded return.
                for hand in (-1,1) if n==0 else (-1,):
                    if hand==-1 and n==0 and x==-640 and s<0:continue
                    zp=z+hand*17.
                    if n:zp=168.4
                    c.draw(p,x,zp,82.,16.4 if not n else 19.4,3.,[
                        (-308.68,.0,FIELD),(-307.89,.81,SHELL),(-307.73,1.25,FIELD),(-307.73,2.8,FIELD),
                        (-308.34,3.9,SKID),(-308.31,4.1,PAD if n else CLAMP)],3)
                    for q in (-1,1):
                        c.screw(p,x+q*35,zp,-308.31)
def fixture(c):
    # Centre x0; mounting side lies on the lower ledge of 02403/7/9/13.
    c.draw(2,0.,0.,91.,10.9,1.68,[(-.09,0,RUB),(.23,0,RUB),(.41,.36,TIN),(1.58,.36,SKID),(1.81,.82,SKID)],2)
    for s in (-1.,1.):
        c.returnlip(2,s*39,0,5.8,7.57,1.8,1.68,2.09,TIN)
        c.screw(2,s*39,0,2.083,1.5)
    c.draw(2,0.,.0,69.,5.89,1.3,[(1.67,.0,SKID),(2.,0,INOX),(2.2,.35,TIN),(2.15,.9,RUB),(2.36,1.45,LAMP)],2)
    for i in range(-2,3):
        c.returnlip(2,12*i,.0,.5,4.6,.16,2.23,2.44,TIN,.043)
def dies():
    a=Die();b=Die()
    floor(a);frame(a);fixture(b)
    return {'SM_FreightRoom':a,'SM_HatchBar':b}
def report(c):
    from collections import Counter
    edges=Counter((f[j-1],f[j]) for f in c.F for j in range(len(f)))
    assert all(n==1 and edges[v,u]==1 for (u,v),n in edges.items())
    return dict(pieces=len(c.pieces),triangles=sum(len(f)-2 for f in c.F),bounds=[min(p)for p in zip(*c.V)]+[max(p)for p in zip(*c.V)])
def export(target,name,c):
    import bpy,bmesh
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata([(x*.01,-y*.01,z*.01) for x,y,z in c.V],[],[f[::-1]for f in c.F])
    assert not mesh.validate()
    mesh.materials.append(bpy.data.materials.new('M_Dockwork'));mesh.update()
    uv=mesh.uv_layers.new(name='UVMap')
    ext=[[(min(q),max(q)) for q in zip(*c.V[i:j])] for i,j in c.pieces]
    for p,t,index in zip(mesh.polygons,c.M,c.ID):
        n=max(range(3),key=lambda i:abs(p.normal[i]))
        a,b=((1,2),(0,2),(0,1))[n]
        def scale(v,k):
            l,r=ext[index][k]
            return (v-.5*(l+r))/max(r-l,4.)
        offset=ext[index][0][0]
        for j in p.loop_indices:
            v=c.V[mesh.loops[j].vertex_index]
            x,y=scale(v[a],a),scale(v[b],b)
            if int(offset)%3:x=-x
            if int(offset)%2:y=-y
            uv.data[j].uv=((t%4+.5+.932*x)*.25,1.-(t//4+.5-.932*y)*.25)
    bm=bmesh.new();bm.from_mesh(mesh)
    bmesh.ops.triangulate(bm,faces=list(bm.faces),quad_method='SHORT_EDGE')
    bm.normal_update()
    assert bm.calc_volume(signed=True)>0. and min(f.calc_area() for f in bm.faces)>1.e-13
    bm.to_mesh(mesh);bm.free()
    mesh.update()
    obj=bpy.data.objects.new(name,mesh)
    bpy.context.collection.objects.link(obj)
    obj.select_set(True);bpy.context.view_layer.objects.active=obj
    bpy.ops.export_scene.fbx(filepath=str(target/(name+'.fbx')),use_selection=True,object_types={'MESH'},
        axis_forward='-Y',axis_up='Z',apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',
        bake_space_transform=False,mesh_smooth_type='OFF',bake_anim=False,use_tspace=True)

if __name__=='__main__':
    for n,c in dies().items():
        print(n,report(c))
        if '--' in sys.argv:
            target=Path(sys.argv[sys.argv.index('--')+1])
            assert target.is_absolute() and target.name.startswith('dockroom')
            export(target,n,c)
