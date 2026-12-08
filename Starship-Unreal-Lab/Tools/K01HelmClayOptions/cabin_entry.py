"""Press the cockpit faces of the existing sliding leaves, in the closed native pose."""
import math
import bpy
import bmesh

def build(scene):
    mats=bpy.data.materials
    paint=mats["Cabin | warm grey glass-reinforced trim"]
    lip=mats["Cabin | champagne anodised retainer"]
    well=mats["Cabin | charcoal anodised rail"]
    metal=mats["E2 | bead blasted alloy"]
    rubber=mats["Cabin | compressed shadow seal"]
    amber=mats["E2 | amber phenolic"]
    def extrusion(parent,name,rings,material):
        geo=bpy.data.meshes.new(name);n=len(rings[0])
        faces=[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i)
               for j in range(len(rings)-1) for i in range(n)]
        v=[p for row in rings for p in row]
        faces.extend([tuple(reversed(range(n))),tuple(range(len(v)-n,len(v)))])
        geo.from_pydata(v,[],faces);geo.materials.append(material);geo.update()
        child=bpy.data.objects.new(name,geo)
        parent.users_collection[0].objects.link(child);child.parent=parent
        child.matrix_parent_inverse=parent.matrix_world.inverted()

    for ident in ("part_01075","part_01081"):
        o=next(o for o in scene.objects if o.get("source_part")==ident)
        bm=bmesh.new();bm.from_mesh(o.data)
        bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.00001)
        fs=[f for f in bm.faces if f.calc_area()>3500 and min(v.co.x for v in f.verts)>437.98]
        assert len(fs)==2,(ident,[(f.index,f.calc_area()) for f in fs])
        corners={v for f in fs for v in f.verts}
        assert len(corners)==4
        ymin=min(v.co.y for v in corners);ymax=max(v.co.y for v in corners)
        zmin=min(v.co.z for v in corners);zmax=max(v.co.z for v in corners)
        depth=max(v.co.x for v in corners);mid=(ymin+ymax)/2;sign=1 if mid>0 else -1
        outer=[min(corners,key=lambda v:(v.co.y-y)**2+(v.co.z-z)**2) for y,z in
               ((ymin,zmin),(ymax,zmin),(ymax,zmax),(ymin,zmax))]
        shell_index=fs[0].material_index
        bmesh.ops.delete(bm,geom=fs,context="FACES_ONLY")
        indices={}
        for m in (paint,lip,well,metal,rubber,amber):
            index=o.data.materials.find(m.name)
            if index<0:o.data.materials.append(m);index=len(o.data.materials)-1
            indices[m]=index
        def face(verts,idx):
            f=bm.faces.new(verts);f.material_index=idx
        def octagon(x,y,z,w,h,c):
            l,r=y-w/2,y+w/2;b,t=z-h/2,z+h/2
            return [bm.verts.new((x,u,v)) for u,v in [(l+c,b),(r-c,b),(r,b+c),(r,t-c),
                      (r-c,t),(l+c,t),(l,t-c),(l,b+c)]]
        def connect(a,b,idx):
            for i in range(len(a)):
                j=(i+1)%len(a);face((a[i],a[j],b[j],b[i]),idx)
        def solid(loops,idx):
            for a,b in zip(loops,loops[1:]):connect(a,b,idx)
            face(loops[-1],idx);face(list(reversed(loops[0])),idx)
        def stud(y,z,x):
            def ring(xx,r):
                return [bm.verts.new((xx,y+r*math.cos(j*math.tau/24),z+r*math.sin(j*math.tau/24))) for j in range(24)]
            solid([ring(x,.49),ring(x+.055,.51),ring(x+.13,.43)],indices[metal])
            solid([octagon(x+.131,y,z,.55,.11,.04),octagon(x+.135,y,z,.55,.11,.04)],indices[rubber])
        a=octagon(depth,mid,139,72,160,6)
        for i in range(4):
            face((outer[i],outer[(i+1)%4],a[2*i+1],a[2*i]),shell_index)
            face((outer[i],a[2*i],a[(2*i-1)%8]),shell_index)
        for dx,w,h,c in ((-.06,71.2,159.2,5.7),(-.82,67.4,155.4,4.9),(-.91,66.4,154.4,4.5)):
            b=octagon(depth+dx,mid,139,w,h,c);connect(a,b,shell_index);a=b
        # The pull is part of the pressed skin. The lip is inside the door
        # envelope so the leaf can still slide into its original pocket.
        yc=sign*23.;zc=117.
        for dx,w,h,c,material in [(-.91,8.6,19.6,1.6,paint),(-1.02,8.2,19.2,1.5,paint),
                                    (-1.22,7.9,18.9,1.42,lip),(-2.06,6.5,17.5,1.,well),
                                    (-4.45,5.85,16.9,.9,well)]:
            b=octagon(depth+dx,yc,zc,w,h,c);connect(a,b,indices[material]);a=b
        face(a,indices[rubber])
        for dz in (-6.1,6.1):
            solid([octagon(depth-4.55,yc,zc+dz,3.3,2.1,.43),octagon(depth-1.69,yc,zc+dz,2.6,1.7,.42)],indices[well])
        solid([octagon(depth-2.45,yc,zc,2.62,13.8,.75),octagon(depth-1.2,yc,zc,2.62,13.8,.75),
               octagon(depth-1.08,yc,zc,2.25,13.55,.65)],indices[metal])
        # Two silk-screened opening arrows in the protected finger pocket.
        for dy in (-.43,.43):
            verts=[bm.verts.new((depth-.903, yc+dy+sign*off,zc+13.3+zz))
                   for off,zz in ((-1.04,-1.28),(.45,0),(-1.04,1.28),(-.57,1.28),(.92,0),(-.57,-1.28))]
            face(verts,indices[amber])
        # Brushed sacrificial scuff plate folds round the bottom corners.
        solid([octagon(depth-.045,mid,28,78,38.5,2.7),octagon(depth+.14,mid,28,78,38.5,2.7),
               octagon(depth+.22,mid,28,77.6,38.1,2.54)],indices[metal])
        for yy in (-33.7,33.7):
            for zz in (13.6,42.4):stud(mid+yy,zz,depth+.22)
        bm.normal_update();bm.to_mesh(o.data);bm.free();o.data.update()
        o["cockpit_face"]="pressed well, inset hand pull, replaceable lower scuff shield"
        if sign>0:
            # The original leaves are bevelled at the meeting line. One
            # flexible twin lip occupies that reveal and travels with its leaf.
            cross=[(436.80,-.17),(437.09,-.52),(437.73,-.57),(438.04,-.40),
                   (438.09,-.22),(437.98,-.06),(438.09,.08),(438.08,.42),
                   (437.88,.67),(437.26,.67),(436.8,.46)]
            extrusion(o,"Meeting stile | twin-lip compressible seal",
                      [[(x,y,z) for x,y in cross] for z in (1.68,246.18)],rubber)
    sill=next(o for o in scene.objects if o.get("source_part")=="part_01044")
    # A flush tread at the room floor level leads into a narrow shadow line
    # immediately in front of the moving leaf. Both ends enter the jambs.
    cross=[(438.32,1.43),(438.32,1.88),(438.85,2.01),(439.42,1.92),
           (439.7,1.72),(441.30,1.72),(441.73,2.00),(442.19,2.03),
           (442.72,1.96),(449.06,1.95),(449.55,1.86),(449.76,1.75),
           (450.12,1.86),(450.62,1.90),(452.75,1.76),(453.35,1.61),(453.35,1.43)]
    extrusion(sill,"Cockpit sill | rolled guide and flush approach",
              [[(x,y,z) for x,z in cross] for y in (-91,91)],metal)
    extrusion(sill,"Cockpit sill | guide-channel liner",
              [[(x,y,z) for x,z in ((439.71,1.72),(441.29,1.72),(441.26,1.75),(439.73,1.75))]
               for y in (-90.8,90.8)],rubber)
    for yy in (-79,-51,-23,23,51,79):
        ring=[[(446+r*math.cos(j*math.tau/24),yy+r*math.sin(j*math.tau/24),z)
               for j in range(24)] for r,z in ((.52,1.93),(.53,1.99),(.44,2.03))]
        extrusion(sill,"Cockpit sill | captive retaining stud",ring,well)
