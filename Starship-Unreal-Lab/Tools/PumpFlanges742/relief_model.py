"""B2 correction: plane bearing lands and broad open milled shoulders, in ship cm."""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from model import Bands, GASKET, METAL, OUT as FIRST, export


OUT = FIRST / "relief-radius"
HALF = math.pi / 6


def positive(x, half_width):
    # Straight milling planes either side of one short, tangent blend.
    if x <= -half_width:
        return 0.
    if x >= half_width:
        return x
    return (x + half_width)**2 / (4 * half_width)


def offset(angle):
    return abs((angle + HALF) % (2 * HALF) - HALF)


def land_width(radius):
    return 1.76 + .18 * (radius - 7.7)


def wall_span(r):
    return 1.32 + .205 * (r - 7.7)


def face_t(y, z):
    r = math.hypot(y, z)
    a = offset(math.atan2(z, y))
    across = r * math.sin(a)
    # This projection makes the floor one plane across its width. A conical
    # floor, or smoothing across the whole bolt seat, gives a moving light spot.
    along = r * math.cos(HALF - a)
    floor = .60 * positive(along - 5.38, .20) - .49 * positive(along - 7.02, .29)
    q=across-land_width(r)
    if floor<1.e-7 or q<=0:
        return 3.
    # Circular tool section tangent to the floor. At the mouth there is a short
    # edge break. The long inside radius is visible in silhouette as well as in
    # shading, and occupies only the turn, leaving an uninterrupted flat floor.
    span=wall_span(r)
    gap=max(0.,span-positive(q-.04,.04))
    radius=(span*span + floor*floor)/(2*floor)
    above_floor=gap*gap/(radius+math.sqrt(max(0.,radius*radius-gap*gap)))
    return 3-floor+above_floor


def outer(angle):
    # The forward edge pulls in only 2.7 mm. The round barrel at the seal
    # carries past the parting line, as it does in the B2 detail drawing.
    return 10 - .27 * math.sin(3*offset(angle))**4


def unit(point):
    return Vector(point).normalized()


def face_normal(sign, r, a):
    y, z = r * math.cos(a), r * math.sin(a)
    e = .001
    dy = (face_t(y+e,z) - face_t(y-e,z)) / (2*e)
    dz = (face_t(y,z+e) - face_t(y,z-e)) / (2*e)
    return unit((sign, dy, -dz))  # Blender Y is opposite ship Y


def outer_normal(a):
    dr = (outer(a+.0001)-outer(a-.0001))/.0002/outer(a)
    return unit((0, -math.cos(a)-dr*math.sin(a), math.sin(a)-dr*math.cos(a)))


def half_angles(r, lod):
    edge = land_width(r)
    top = r * .5
    reach=wall_span(r)+.04
    cuts = [
        [0, edge*.55, edge, edge+.04, edge+.10, edge+.23*reach, edge+.46*reach,
         edge+.70*reach, edge+reach, (edge+reach+top)/2, top],
        [0, edge, edge+.14, edge+.45*reach, edge+reach, top],
        [0, edge, edge+.40*reach, top],
    ][lod]
    assert all(b>a for a,b in zip(cuts,cuts[1:])), (r,cuts)
    return [math.asin(v/r) for v in cuts]


def angles(r, lod):
    half = half_angles(r,lod)
    sector = half[:-1] + [2*HALF-a for a in reversed(half[1:])]
    return [2*HALF*i+a for i in range(6) for a in sector]


class Body:
    def __init__(self, sign, lod):
        self.sign, self.lod = sign, lod
        self.geom = Bands(sign)
        self.rings, self.normals, self.surfaces = [], [], []
        self.axial = Vector((sign,0,0))

    def ring(self, sampling_radius, make_vertex, tag, material=METAL):
        indices = []
        for a in angles(sampling_radius,self.lod):
            r,t,normal = make_vertex(a)
            indices.append(len(self.geom.points))
            self.geom.points.append((self.sign*t/100,-r*math.cos(a)/100,r*math.sin(a)/100))
            self.normals.append(normal)
            self.surfaces.append(tag)
        self.rings.append((indices,material))

    def build(self, name):
        axis = self.axial
        # Pipe-side cylinder, parting line and bore use the original axial stops.
        rear = [
            (-3,4.95,-90,"bore-start"), (-3,9.90,-90,"back"),
            (-2.97,9.97,-45,"rear-bevel"), (-2.90,10,0,"barrel"),
            (-.34,10,0,"barrel"), (-.26,9.96,48,"lip"), (-.23,9.88,90,"lip"),
            (-.23,9.40,90,"gasket-start"), (.15,9.40,-90,"gasket-end"),
        ]
        for t,r,deg,tag in rear:
            if self.lod and deg in (-45,48):
                continue
            def profile(a, r=r,t=t,deg=deg):
                radial = Vector((0,-math.cos(a),math.sin(a)))
                angle = math.radians(deg)
                return r,t,unit(radial*math.cos(angle)+axis*math.sin(angle))
            self.ring(9.88,profile,tag,GASKET if tag=="gasket-start" else METAL)
        for t,amount,deg in [(.15,.09,-90),(.18,.03,-45),(.24,0,0)]:
            if self.lod and deg==-45:
                continue
            def front_foot(a,t=t,amount=amount,deg=deg):
                k=math.radians(deg)
                radial=Vector((0,-math.cos(a),math.sin(a)))
                return 10-amount,t,unit(radial*math.cos(k)+axis*math.sin(k))
            self.ring(9.88,front_foot,"front-base")
        self.ring(9.88,lambda a:(10.,.45,unit((0,-math.cos(a),math.sin(a)))),"front-base")
        if self.lod==0:
            self.ring(9.88,lambda a:(10.-.27*(10.-outer(a)),.80,
                      unit(outer_normal(a)+axis*.48*(10.-outer(a)))),"open-shoulder")
        # Outside edge is axially straight right up to a real 0.9 mm edge break.
        # The face and the barrel have their own normals, joined only by this bevel.
        for inset,back,turn in [(0,.09,0),(.026,.026,.5),(.09,0,1)]:
            if self.lod and turn==.5:
                continue
            def edge(a,inset=inset,back=back,turn=turn):
                r=outer(a)-inset
                t=face_t(r*math.cos(a),r*math.sin(a))-back
                side=unit(outer_normal(a)+axis*.52*(10.-outer(a)))
                return r,t,unit((1-turn)*side+turn*face_normal(self.sign,r,a))
            self.ring(9.88,edge,"machined-edge")
        radii=([9.27,8.45,7.7,7.33,7.02,6.75,6.29,5.78,5.56,5.38,5.15,5.04],
               [9.22,8.14,7.52,7.05,6.65,5.82,5.43,5.04],
               [8.42,7.05,5.60,5.04])[self.lod]
        for r in radii:
            self.ring(r,lambda a,r=r:(r,face_t(r*math.cos(a),r*math.sin(a)),
                                      face_normal(self.sign,r,a)),"face")
        self.ring(5.04,lambda a:(4.95,2.91,unit(axis+Vector((0,math.cos(a),-math.sin(a))))),"bore-end")
        for i,(ring,material) in enumerate(self.rings):
            self.geom.strip(ring,self.rings[(i+1)%len(self.rings)][0],material,True)
        obj=self.geom.mesh(name,[METAL,GASKET])
        mesh=obj.data
        normals=[None]*len(mesh.loops)
        for face in mesh.polygons:
            tags={self.surfaces[i] for i in face.vertices}
            bore=tags=={"bore-start","bore-end"}
            face.use_smooth=True
            for j in face.loop_indices:
                i=mesh.loops[j].vertex_index
                p=mesh.vertices[i].co
                assert (p-Vector(self.geom.points[i])).length < 1.e-6
                if bore or face.material_index==1:
                    n=unit((0,p.y,p.z))
                    normals[j]=-n if bore else n
                else:
                    normals[j]=self.normals[i]
        mesh.normals_split_custom_set(normals)
        mesh.update()
        return obj


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    (OUT/"fbx").mkdir(exist_ok=True,parents=True)
    first=json.loads((FIRST/"geometry.json").read_bytes())
    parts={}
    for key,old in first["parts"].items():
        if old["kind"]!="flange":
            continue
        row=dict(old,lods=[])
        for lod in range(3):
            name=old["group"]+"-relief-LOD"+str(lod)
            obj=Body(old["sign"],lod).build(name)
            row["lods"].append(export(obj,OUT/"fbx"/(name+".fbx")))
            if lod:
                bpy.data.objects.remove(obj,do_unlink=True)
            else:
                x,y,z=old["originCm"]
                obj.location=((x+860)/100,-(y+185)/100,(z-136)/100)
        parts[key]=row
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/"C02-B2-machined-flanges.blend"),compress=True)
    (OUT/"geometry.json").write_text(json.dumps(dict(design="B2 revised open shoulders",
        parts=parts,fastenersFrom="../native-ready.json",rearRadiusCm=10,
        forwardValleyRadiusCm=9.73,outerEdgeBreakCm=.09),indent=2)+"\n",encoding="utf-8")


if __name__=="__main__":
    main()
