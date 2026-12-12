"""Build real rebated plungers on the measured light and repeater planes (cm)."""
from pathlib import Path
from math import pi,cos,sin
import bpy,bmesh,sys,math
from mathutils import Vector,Matrix
sys.path.insert(0,str(Path(__file__).parent))
from hab1072 import load,measure,save
src,meta,rows=load()
assert meta['modelSHA256']=='619b893ef31656a1112d47aead66fd7e8c23dc89b0d7d4ebaeef89c0c9996d4b'
out=Path(sys.argv[-1])
assert out.name.startswith(src.parent.name)
buttons=[]
def make(name,m,profile,group,dx=0.,dz=0.,open_loop=False):
    # Each station is width, height, plan radius, distance outward from the machine panel.
    # The annular lip returns back to the wall. It is open behind the moving cap.
    key=prefix+name
    raw=bpy.data.meshes.new(key+' fitted')
    bm=bmesh.new()
    uv=bm.loops.layers.uv.new('Finish')
    rims=[]
    for w,h,r,y in profile:
        assert r>0 and min(w,h)>2*r-.0001
        vs=[]
        for j in range(4):
            cx=(w/2-r)*(1 if j in (0,3) else -1)
            cz=(h/2-r)*(1 if j in (0,1) else -1)
            for k in range(9):
                a=(j+k/8)*pi/2
                q=center+up*(dz+cz+r*sin(a))+n*y+Vector((dx+cx+r*cos(a),0,0))
                vs.append(bm.verts.new((q.x,-q.y,q.z)))
        rims.append(vs)
    for ra,rb in zip(rims,rims[1:]+(rims[:1] if open_loop else [])):
        for i in range(len(ra)):
            f=bm.faces.new((ra[i-1],ra[i],rb[i],rb[i-1]))
            f.smooth=True
    if not open_loop:
        for ring in (rims[0],rims[-1]):bm.faces.new(ring)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    if bm.calc_volume(signed=True)<0:bmesh.ops.reverse_faces(bm,faces=list(bm.faces))
    bm.normal_update()
    for f in bm.faces:
        for l in f.loops:
            x,y,z=l.vert.co
            if m=='Touch1045':
                l[uv].uv=(.77+(x-211+(-y-282 if abs(f.normal.x)>.65 else 0))/60,
                          .1+(z-102+(-y-282 if abs(f.normal.z)>.65 else 0))/8)
            else:
                u,v=((x,z) if abs(f.normal.y)>.57 else ((y,z) if abs(f.normal.x)>.57 else (x,y)))
                l[uv].uv=(u/12,v/12)
    bm.to_mesh(raw)
    bm.free()
    if key in rows:
        ob=bpy.data.objects[key]
        old=ob.data
        ob.data=raw
        ob.matrix_world=Matrix.Identity(4)
        if not old.users:bpy.data.meshes.remove(old)
    else:
        ob=bpy.data.objects.new(key,raw)
        base=bpy.data.objects[prefix+'rocker']
        base.users_collection[0].objects.link(ob)
        rows[key]=dict(rows[prefix+'rocker'])
    raw.materials.append(bpy.data.materials[m])
    r=rows[key]
    r.update(object=key,zone=group,fixing='bushed plunger' if group==mov else 'moulded surround',instanceOf=None,
             purpose='push key and legend' if group==mov else 'clearance and elastomer dust lip')
    measure(ob,r)
    return key
# Repeater, minus / page / plus. The two bedside dimmers follow their original engraved icons.
for i in range(5):
    bed=i>2
    j=i-3 if bed else i
    prefix='H18 | Reading lamp | ' if bed else 'H05 | Repeater lower rail | '
    suffix='.%03d'%j if j else ''
    mov=['RouteMinus','RoutePage','RoutePlus','BerthMinus','BerthPlus'][i]
    parent='Reading lamp' if bed else 'Repeater lower rail'
    if bed:
        center=Vector((110.42+j*6.46,-297.15,105.4))
        n=Vector((0,1,0));up=Vector((0,0,1))
        w,h,r,top,travel=5.43,4.31,.95,.714,.145
    else:
        rot=Matrix.Rotation(-.12,3,'X')
        # Viewed towards starboard, increasing X is to the reader's left.
        position=2-j if out.name.endswith('74B') else j
        center=Vector((242,286.6604227,125.0055868))+rot@Vector((-28.2+position*3.65,-1.15,-21.45))
        n=rot@Vector((0,-1,0));up=rot@Vector((0,0,1))
        w,h,r,top,travel=2.68,2.115,.315,1.017,.118
    def rim(diff,height):
        return (w+diff*2,h+diff*2,r+diff,height)
    # External edge limited by the original trim. Clear aperture is 0.55 mm per side.
    neck=.194 if bed else .232
    raised=.329 if bed else .534
    boot=make('button boot'+suffix,'mat_0027',[
        rim(neck-.01,.001),rim(neck,.018),rim(neck,.084),rim(neck-.044,.116),
        rim(neck-.054,raised-.059),rim(.109,raised-.016),rim(.083,raised),
        rim(.062,raised-.004),rim(.055,raised-.024),rim(.055,.001)],parent,open_loop=True)
    base=travel+.022
    cap=make('rocker'+suffix,'Satin1033' if bed else 'Touch1045',[
        rim(-.114,base),rim(-.04,base+.031),rim(-.02,base+.076),rim(-.01,raised-.03),
        rim(0,raised+.022),rim(0,top-.102),rim(-.013,top-.055),rim(-.051,top-.017),
        rim(-.113,top+.005),rim(-.174,top+.002),rim(-.22,top-.017),
        rim(-.26,top-.023)],mov)
    keys=[cap]
    def mark(name,x,z,width,height):
        a=top-.023
        bevel=.005
        ink='mat_0230' if bed else ('amber' if j==1 else 'mat_0238')
        radius=min(width,height)*.42
        keys.append(make(name,ink,[(width,height,radius,a),(width,height,radius,a+.008),
                                    (width-bevel,height-bevel,radius-.003,a+.011)],mov,x,z))
    if bed or j!=1:
        size,stroke=(1.79,.228) if bed else (.94,.119)
        mark(('engraving' if bed else 'indicator')+suffix,0,0,size,stroke)
        if (bed and j==1) or (not bed and j==2):
            for k in [-1,1]:
                mark('up' if k==1 else 'plus lower',0,k*(size+stroke)/4,stroke,(size-stroke)/2-.004)
    else:
        for k in [-1,0,1]:
            mark('indicator.001' if not k else ('page lower' if k<0 else 'page upper'),-.085 if k<0 else 0,.272*k,.704 if k<0 else .874,.113)
    face=center+n*(top-.023)
    buttons.append(dict(mount=parent,name=mov,centreCm=list(face),normal=list(n),up=list(up),
                        depthCm=travel,guide=boot,moves=keys))
meta['plungers']=buttons
save(src,meta,rows,out,'K01-HAB-keys'+out.name[-3:]+'.blend')
