"""Develop the upholstery and dress panels on K-01's actual cabin cross sections.

Hull coordinates, centimetres. Requires the unmodified project mesh manifest.
"""
import math
import importlib
import sys
from pathlib import Path
import json

import bpy
import numpy as np
from mathutils import Vector


GROUP = "Cabin | lining, side services and window header"


def build(scene):
    group = bpy.data.collections.new(GROUP)
    scene.collection.children.link(group)
    db = bpy.data

    def mat(name, rgb, roughness, metal=0.0, grain=0.0):
        m = db.materials.new(name)
        m.diffuse_color = (*rgb, 1)
        m.use_nodes = True
        tree = m.node_tree
        p = next(node for node in tree.nodes if node.type=="BSDF_PRINCIPLED")
        p.name = "Surface"
        p.inputs["Base Color"].default_value = (*rgb, 1)
        p.inputs["Roughness"].default_value = roughness
        p.inputs["Metallic"].default_value = metal
        if grain:
            noise = tree.nodes.new("ShaderNodeTexNoise")
            coords = tree.nodes.new("ShaderNodeNewGeometry")
            tree.links.new(coords.outputs["Position"], noise.inputs["Vector"])
            noise.inputs["Scale"].default_value = grain
            noise.inputs["Detail"].default_value = 2
            bump = tree.nodes.new("ShaderNodeBump")
            bump.inputs["Strength"].default_value = .20
            bump.inputs["Distance"].default_value = .018
            tree.links.new(noise.outputs["Fac"], bump.inputs["Height"])
            tree.links.new(bump.outputs[0], p.inputs["Normal"])
        return m

    skin = mat("Cabin | warm grey glass-reinforced trim", (.176, .185, .168), .64, .07, 9.5)
    head = mat("Cabin | flax grey pin-grain headliner", (.227, .235, .209), .87, 0, 15)
    inset = mat("Cabin | dark olive service panel", (.099, .119, .109), .49, .30, 14)
    charcoal = mat("Cabin | compressed shadow seal", (.020, .028, .028), .68, .04, 19)
    metal = mat("Cabin | champagne anodised retainer", (.264, .248, .194), .36, .78, 30)
    trim = mat("Cabin | charcoal anodised rail", (.083, .101, .103), .38, .71, 17)
    lens = mat("Cabin | warm diffusing glass", (.72, .72, .57), .38, .06)
    lp = lens.node_tree.nodes["Surface"]
    lp.inputs["Emission Color"].default_value = (1, .85, .62, 1)
    lp.inputs["Emission Strength"].default_value = 2.5

    def mesh(name, vertices, faces, m):
        geometry = db.meshes.new(name)
        geometry.from_pydata(vertices, [], faces)
        geometry.update()
        geometry.materials.append(m)
        obj = db.objects.new(name, geometry)
        group.objects.link(obj)
        return obj

    def section(name, rings, m, cap=True, smooth=False):
        n = len(rings[0])
        faces = [(j*n+i, j*n+(i+1)%n, (j+1)*n+(i+1)%n, (j+1)*n+i)
                 for j in range(len(rings)-1) for i in range(n)]
        if cap:
            faces.extend([tuple(reversed(range(n))), tuple(range((len(rings)-1)*n, len(rings)*n))])
        ob = mesh(name, [v for ring in rings for v in ring], faces, m)
        if smooth:
            for f in ob.data.polygons[:(len(rings)-1)*n]:
                f.use_smooth = True
        return ob

    def roundrect(cx, cy, w, h, r):
        out = []
        for sx, sy, start in ((1,1,0), (-1,1,90), (-1,-1,180), (1,-1,270)):
            for angle in np.linspace(start, start+90, 9):
                a = math.radians(angle)
                out.append((cx+sx*(w*.5-r)+r*math.cos(a), cy+sy*(h*.5-r)+r*math.sin(a)))
        return out

    def tablet(name, place, cx, cy, w, h, r, levels, m, cap=True):
        return section(name, [[place(u,v,d) for u,v in roundrect(cx,cy,w-2*i,h-2*i,max(.12,r-i))]
                              for i,d in levels], m, cap)

    def lathe(name, place, cx, cy, profile, m, n=40):
        return section(name, [[place(cx+r*math.cos(i*math.tau/n), cy+r*math.sin(i*math.tau/n), d)
                              for i in range(n)] for r,d in profile], m, cap=False, smooth=True)

    def rivet(place, u, v):
        lathe("Captive quarter turn | retaining flange",place,u,v,
              [(0,0),(.56,0),(.58,.06),(.47,.13),(.31,.13),(0,.11)], metal,24)
        tablet("Captive quarter turn | slotted drive",place,u,v,.64,.13,.065,[(0,.135),(0,.14)],charcoal)

    def tube(name, points, radius, material):
        curve=db.curves.new(name,"CURVE")
        curve.dimensions="3D"
        curve.resolution_u=4
        curve.bevel_depth=radius
        curve.bevel_resolution=3
        curve.use_fill_caps=True
        line=curve.splines.new("POLY")
        line.points.add(len(points)-1)
        for cp,xyz in zip(line.points,points):
            cp.co=(*xyz,1)
        curve.materials.append(material)
        ob=db.objects.new(name,curve)
        group.objects.link(ob)
        return ob

    # Stock visual meshes recover the original cabin volume. Keep the native
    # window openings and the forward edge of the dorsal header exactly as built.
    lab=Path(__file__).resolve().parents[2]
    io_path=str(Path(bpy.utils.resource_path("LOCAL"))/"scripts/addons_core/io_scene_fbx")
    if io_path not in sys.path:
        sys.path.insert(0,io_path)
    import fbx2json
    ids = {"part_00122":skin,"part_00124":skin,"part_00126":charcoal,
           "part_02241":skin,"part_02242":skin,"part_02243":charcoal,"part_02244":skin,
           **{f"part_{i:05}":head for i in range(2276,2282)}}
    ids.update({"part_02245":skin,"part_00997":skin,"part_01019":skin,
                "part_01075":inset,"part_01078":skin,"part_01079":trim,
                "part_01081":inset,"part_01084":skin,"part_01085":trim,
                "part_00726":charcoal,"part_02240":trim,
                **{f"part_{i:05}":trim for i in (729,730,731,734)},
                **{f"part_{i:05}":inset for i in (1003,1009,1012,1015,1025,1031,1034,1037,1044)},
                "part_02456":charcoal})
    studio=scene.objects.get("Studio floor at cockpit deck")
    if studio:
        db.objects.remove(studio,do_unlink=True)
    manifest=json.loads((lab/"SourceData/import-manifest.json").read_bytes())
    rows={r["id"]:r for r in manifest["parts"] if r["id"] in ids}
    if set(rows)!=set(ids):
        raise ValueError("Missing K-01 cabin source parts")
    for filename in sorted({row["fbx"] for row in rows.values()}):
        importlib.reload(fbx2json)
        tree,_=fbx2json.parse(str(lab/"SourceData/FBX"/filename),use_namedtuple=True)
        objects=next(e for e in tree.elems if e.id==b"Objects")
        for geom in objects.elems:
            if geom.id!=b"Geometry":
                continue
            ident=geom.props[1].split(b"\0")[0].decode()
            if ident not in rows:
                continue
            row=rows[ident]
            vertices=np.array(next(e for e in geom.elems if e.id==b"Vertices").props[0]).reshape(-1,3)
            vertices=vertices*100+np.array(row["origin"])*(1,-1,1)
            # Runtime binding door n01100. The FBX is at the common pivot;
            # each shutter centre sits at half of the 90 cm stroke at rest.
            if "/FlightPressureDoor/" in row["sourcePath"]:
                vertices[:,1]+=45 if "/Node_1101/" in row["sourcePath"] else -45
            idx=np.array(next(e for e in geom.elems if e.id==b"PolygonVertexIndex").props[0])
            faces=np.where(idx<0,-1-idx,idx).reshape(-1,3)
            if ident in ("part_02241","part_02242"):
                # The first 17 triangles were the entire twisted scarf surface.
                # The remaining triangles are the stock forward clamp, untouched.
                faces=faces[17:]
            if ident=="part_02244":
                continue
            if ident in ("part_00122","part_00124"):
                # Replace only the inside straight band. The pockets below are
                # open in this skin and have actual recessed floors and bevels.
                points=vertices[faces]
                remove=(np.ptp(points[:,:,1],axis=1)<.02)&(abs(abs(points[:,0,1])-221.25)<.15)
                if remove.sum()!=2:
                    raise ValueError((ident,"unexpected sidewall topology",int(remove.sum())))
                faces=faces[~remove]
            ob=mesh("Hull lining | "+row["name"],vertices.tolist(),faces.tolist(),ids[ident])
            ob["source_part"]=ident

    # The reviewed cockpit frame and guide track are cumulative native sources.
    # Their authored scene is metres, with the same Blender handedness as here.
    evidence=lab/"Automation/Evidence"
    frame=evidence/"CockpitShoulder735r1/K01_CockpitShoulder.blend"
    track=evidence/"CockpitTrack736r1/K01_CockpitGuideTrack.blend"
    for source,parts in ((frame,(1041,1000,1006,1022,1028,732,733)),(track,(739,))):
        with bpy.data.libraries.load(str(source)) as (lib,dst):
            dst.objects=[n for n in lib.objects if any(n.endswith(f"part_{num:05}") for num in parts)]
        if len(dst.objects)!=len(parts):
            raise ValueError(("Missing refined pressure door part",source,parts))
        for obj in dst.objects:
            group.objects.link(obj)
            obj["source_part"]=obj.name[-10:]
            obj.location*=100
            obj.scale*=100
            for slot in obj.material_slots:
                slot.material={"mat_0005":skin,"mat_0034":charcoal,"mat_0080":trim,
                               "mat_0230":charcoal,"mat_0003":metal,"mat_0009":trim}.get(slot.name,trim)
            obj.name="Entry frame and tread | "+obj.name

    # Sweep from the transverse cabin sections into the quarter-light jamb.
    # Every aft and forward edge is an original hull edge. Easing the transverse
    # displacement at the aft end makes the patch tangent to the straight cabin
    # wall rather than introducing a second sharp bend beside the pane.
    def scarf(a,b,t):
        d=t*t*(2-t)
        return (a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*d, a[2]+(b[2]-a[2])*d)

    def sheet(name, aft, fore, m, divisions=14, flip=False):
        vertices=[];faces=[]
        for j in range(19):
            for i in range(divisions+1):
                v=i/divisions
                vertices.append(scarf(aft(v),fore(v),j/18))
        row=divisions+1
        for j in range(18):
            for i in range(divisions):
                n=j*row+i
                face=(n,n+1,n+row+1,n+row)
                faces.append(face[::-1] if flip else face)
        ob=mesh(name,vertices,faces,m)
        for p in ob.data.polygons:p.use_smooth=True
        return ob

    def rail(a,b):
        a=np.array(a);b=np.array(b)
        return lambda v:a+(b-a)*v

    # A single connected crown shares normals through its two longitudinal
    # changes of direction and leaves the true projecting pane outline intact.
    def upper_aft(v):
        y=332*v-166
        x=747 if abs(y)<=110 else 747-(abs(y)-110)*.75
        return (x,y,242.55)
    sheet("Canopy return | continuous crown pressing",upper_aft,
          lambda v:(790,387.6*v-193.8,255),skin,divisions=84)

    for side in (-1,1):
        left=side>0
        # One surface per intentional body crease, no triangulated diagonals
        # between the members. The narrow shelf intentionally contracts to a
        # point in the original profile and is sewn to its neighbours.
        back=[(755,230,-1.2),(755,226.45,73.93),(755,225,104.50),(755,207.5,104.50),
              (755,207.5,111),(755,221.2,127),(740,221.2,187),(713,199,219),(705,166,242.55)]
        front=[(790,230,-1.2),(790,282.59,73.93),(790,287.17,104.50),(790,287.17,104.50),
               (790,288.15,111),(790,290.55,127),(790,299.55,187),(790,241.39,225.87),
               (790,193.8,255)]
        mirror=lambda row:(row[0],side*row[1],row[2])
        for i in range(len(back)-1):
            a,b=map(mirror,back[i:i+2]);c,d=map(mirror,front[i:i+2])
            sheet("Quarter light return | formed inner cheek",rail(a,b),rail(c,d),skin,flip=left)
        def wall(x,z,d=0):
            return (x,side*(221.25-d),z)
        # Aperture in the continuous vertical web, from z127 to z187.
        # The fore corner follows the native skewed butt line of the return.
        x0,x1 = (642,710) if left else (652,704)
        z0,z1 = (138,172) if left else (146,168)
        verts=[];faces=[]
        def web(a,b,c,d):
            i=len(verts);verts.extend(wall(*p) for p in (a,b,c,d));faces.append((i,i+1,i+2,i+3))
        xf=lambda z:755-(z-127)*.25
        for a,b in ((127,z0),(z1,187)):
            web((460,a),(xf(a),a),(xf(b),b),(460,b))
        web((460,z0),(x0,z0),(x0,z1),(460,z1))
        web((x1,z0),(xf(z0),z0),(xf(z1),z1),(x1,z1))
        mesh("Sidewall | pierced continuous inner web",verts,faces,skin)
        cx=(x0+x1)*.5; cz=(z0+z1)*.5; w=x1-x0; h=z1-z0
        # Outer rect fills all four corners of the rectangular aperture;
        # the next radiused loops turn bodily out into the service cavity.
        tablet("Sidewall service | rolled pressed aperture",wall,cx,cz,w+.10,h+.10,.13,
               [(0,0),(.56,.03),(.95,-.32),(1.54,-1.38),(1.88,-1.58)],skin,False)
        tablet("Sidewall service | recessed base",wall,cx,cz,w-3.6,h-3.6,.55,
               [(0,-2.4),(0,-1.72)],charcoal)
        if left:
            tablet("Port access | flush formed door",wall,cx,cz,w-4.35,h-4.35,1.48,
                   [(.40,-1.59),(0,-1.36),(0,-.56),(.40,-.30)],inset)
            def door(u,v,d):return wall(u,v,d-.30)
            for x in (cx-25,cx+25):
                rivet(door,x,cz+8)
            # Broad shallow pull-fold, rolled round at both ends.
            tablet("Port access | drawn finger pocket",door,cx,cz-6,17.3,4.15,1.8,
                   [(0,.01),(.3,.12),(.68,.14),(1,.06)],charcoal)
            tube("Port access | brushed pull edge",[door(cx-6.6,cz-4.55,.31),door(cx+6.6,cz-4.55,.31)],.21,metal)
            for x in (cx-19,cx+19):
                tube("Port access | hinge knuckle",[door(x-2.1,cz-13.7,-.17),door(x+2.1,cz-13.7,-.17)],.39,trim)
        else:
            def ventplate(u,v,d): return wall(u,v,d-.88)
            tablet("Starboard | gasper panel",wall,cx,cz,w-4.20,h-4.20,.95,
                   [(.3,-1.54),(0,-1.4),(0,-1.05),(.25,-.88)],inset)
            for x in (cx-11.8,cx+11.8):
                lathe("Cabin air | retaining bezel",ventplate,x,cz,
                      [(6.25,0),(6.35,.24),(6.25,.46),(5.85,.74),(4.5,.68),(4.24,-.04)],trim)
                lathe("Cabin air | aimable gasper",ventplate,x,cz,[(4.72,.24),(4.46,.74),(3.73,1.19),
                      (2.81,1.45),(2.21,1.47),(1.81,1.22),(1.57,.49),(1.34,.04)],metal)
                lathe("Cabin air | dark throat",ventplate,x,cz,[(1.54,.46),(1.37,.12),(0,.1)],charcoal)
            for x in (cx-20.3,cx+20.3):
                rivet(ventplate,x,cz)

        # Actual left/right elbow on the parent trim, picked from the FBX
        # section. Developed channels turn across the whole rake without
        # cut ends or bright chamfer slivers at the shoulder.
        for station in (586.6,635.5):
            contour=[(208.0,108.2),(219.6,125.0),(221.0,127.0),(221.0,186.6),
                     (220.4,188.0),(198.6,218.6),(163.5,242.2)]
            secs=[]
            for y,z in contour:
                n=Vector((0,-side,0)) if z<188 else Vector((0,-side,-.93)).normalized()
                origin=Vector((station,side*y,z))
                secs.append([origin+Vector((u,0,0))+n*d for u,d in
                             ((-1.80,-.42),(-1.77,.11),(-1.28,.48),(-.88,.57),
                              (-.63,.19),(.65,.19),(.9,.57),(1.32,.48),(1.76,.12),(1.8,-.42))])
            section("Fuselage trim | double-lipped expansion joint",secs,trim)
            for z in (134,176):
                rivet(wall,station,z)

        # Each overhead practical mounts to the same original headliner underside.
        # A small canted diffuser lights the open console; its bezel is recessed.
        def roof(x,y,d):return (x,side*y,242.50-d)
        for centre in (621,701):
            tablet("Headliner | compressed edge gasket",roof,centre,134,46.4,6.45,2.3,
                   [(.29,-.02),(0,.10),(0,.34)],charcoal)
            tablet("Headliner | luminaire carrier",roof,centre,134,45.4,5.80,2.10,
                   [(.3,.26),(0,.40),(.12,.72),(.45,.81)],trim)
            tablet("Headliner | frosted lens",roof,centre,134,37.5,3.11,1.26,
                   [(0,.77),(.27,1.04),(.60,1.13)],lens)
            for k in range(-16,17,2):
                tube("Lens | diffuser fluting",[roof(centre+k,132.98,1.10),
                      roof(centre+k,135.02,1.10)],.046,metal)
            for x in (centre-20.6,centre+20.6):
                rivet(lambda a,b,d:roof(a,b,.77+d),x,134)
            light=db.lights.new("Liner | reading practical", "AREA")
            light.shape="RECTANGLE";light.size=36;light.size_y=3.2
            light.energy=5800;light.color=(1,.87,.69)
            ob=db.objects.new(light.name,light);group.objects.link(ob)
            ob.location=roof(centre,134,1.4)
            target=Vector((centre+58,side*92,130))
            ob.rotation_euler=(target-ob.location).to_track_quat("-Z","Y").to_euler()

        # Drop lead remains on the solid corner web, and clips straddle the
        # rubber/jacket at a fixed radius rather than disappearing inside it.
        norm=Vector((0,-side,-22.25/32)).normalized()
        tangent=Vector((0,-side*22.25/32,1)).normalized()
        def feed(x,z,d):
            return Vector((x,side*(221.25-(z-187)*22.25/32),z))+norm*d
        points=[feed(543.6,205.8,-.10),feed(544.2,205.8,.22),feed(545.8,205.8,.49)]
        points.extend(feed(x,205.8,.52) for x in (548,572,608,658,682))
        points.extend([feed(691,205.6,.52),feed(694.6,204.7,.52),feed(696.2,203.4,.47),
                       feed(696.8,202.8,.17),feed(696.9,202.7,-.16)])
        tube("Sidewall | lamp conduit",points,.50,charcoal)
        # Cable ends pass through turned saddles with compressed rubber boots.
        # The outgoing lead bends onto the trim over three jacket diameters.
        for end_x,end_z,sign in ((544.2,205.8,1),(696.2,203.4,-1)):
            base=feed(end_x,end_z,0)
            def clamp(u,v,d):
                return base+Vector((u,0,0))+tangent*v+norm*d
            tablet("Cable feedthrough | flanged saddle",clamp,0,0,5.2,3.8,1.25,
                   [(0,-.12),(0,.12),(.22,.26)],trim)
            for v in (-1.35,1.35):
                lathe("Cable feedthrough | riveted foot",clamp,0,v,
                      [(.24,.25),(.24,.30),(.17,.37),(0,.38)],metal,20)
            def boot_point(x,r,angle):
                # Moulded front skirt nests over the jacket.
                return clamp(sign*x,math.cos(angle)*r,.50+math.sin(angle)*r)
            section("Cable feedthrough | tapered flexible boot",
                    [[boot_point(x,r,i*math.tau/32) for i in range(32)]
                     for x,r in ((-1.50,.58),(-.90,.92),(0,1.04),(.68,.93),(1.02,.84),
                                 (1.40,.82),(1.75,.70),(2.14,.65),(2.62,.54))],charcoal,False,True)
        for x in (552.5,607.3,681.7):
            # Outer half of the clip stays round; feet flatten to the wall.
            p=feed(x,205.8,.52)
            hoop=[p+tangent*1.14-norm*.54]
            hoop.extend(p+tangent*(.60*math.cos(a))+norm*(.60*math.sin(a))
                        for a in np.linspace(-1.04,math.pi+1.04,23))
            hoop.append(p-tangent*1.14-norm*.54)
            section("Sidewall | P clip formed over conduit",
                    [[v+Vector((u,0,0))+norm*w for u,w in ((-.58,0),(.58,0),(.58,.12),(-.58,.12))] for v in hoop],metal)
        # Side-window clamping rail rests on the opaque factory jamb; preserving
        # its inboard edge is essential at the pilot's low grazing angle.
        curve=[(790.3,side*194.2,254.65),(790.3,side*227.3,234.46),
               (790.3,side*270.3,208.14),(790.3,side*299.6,190.22)]
        tube("Quarter light | outer clamp bead",curve,.64,trim)

    bpy.context.view_layer.update()
    return group
