"""Refit the four R24 plenum faces around the original sill and clear the calibration glyph.

Call build() after r24_controls.build(). All dimensions below are Blender ship cm.
No save, export or render; the assembly owner selects either existing visor.
"""
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import center_carrier

MODULE = "R7 | Glare shield and demist"
PREFIX = "R23 instrument | "
SILL = "Sill | turned underside."
CHEEK = "K01 selector | instrument cluster curved end casting"


def edit(name):
    return {"object":name, "module":MODULE, "action":"edit"}


def sill_rectangle(name):
    obj = bpy.data.objects[name]
    # The retained front fold is a single developed sheet with a straight
    # lower edge. Either end may come first on the two sides of the ship.
    verts = [obj.matrix_world @ v.co for v in obj.data.vertices]
    if len(verts) != 4:
        raise ValueError(("Unrecognised sill return",name))
    ends = sorted(verts,key=lambda p:p.y)
    top = [max(ends[:2],key=lambda p:p.z),max(ends[2:],key=lambda p:p.z)]
    if any(abs(a.y-b.y)>.002 for a,b in (ends[:2],ends[2:])):
        raise ValueError(("Unsupported non-transverse edge",name))
    return top


def sample_sill(lines,y):
    for a,b in lines:
        if a.y-.0001 <= y <= b.y+.0001:
            return a.lerp(b,(y-a.y)/(b.y-a.y))
    raise ValueError(("No original sill over apron",y))


def apron(side, label, number, lines, outer):
    obj = bpy.data.objects[PREFIX+f"{label} formed plenum apron {number}"]
    mesh = obj.data
    if len(mesh.vertices)!=49*20:
        raise ValueError(("Unexpected formed apron",obj.name))
    old = [[v.co.copy() for v in mesh.vertices[i*20:i*20+20]] for i in range(49)]
    near,far = side*old[0][0].y,side*old[-1][0].y
    if (number=="2" and far >= 100) or (outer and near <= 106):
        raise ValueError("Fit the plenum cleat reveal with r24_controls first")
    # At the tapered outboard tip the saddle rises to the actual sill and
    # there is no longer enough depth for the two flanges and a front pressing.
    # Stop before that pinch, on the original continuous cable-saddle land.
    end = min(far,117.45) if outer else far
    for i in range(49):
        u = i/48
        sy = near+(end-near)*u
        k = (sy-near)/(far-near)*48
        j = min(47,max(0,math.floor(k)))
        prev = [a.lerp(b,k-j) for a,b in zip(old[j],old[j+1])]
        y = side*sy
        sill = sample_sill(lines,y)
        low = prev[1]
        # Preserve the exact old shelf landing (top, rear and lower return).
        top, flange, underside = prev[10:13]
        if top.z < sill.z+.39 or low.x > sill.x-.90 or top.z < low.z+5:
            raise ValueError(("Insufficient room at measured landings",obj.name,y))
        # A raised shoulder at both ends stiffens the thin pressing. The
        # longitudinal concavity stays IN FRONT of the original hanging skirt.
        nose = sill.x-.84
        depth = top.z-low.z
        crown = math.sin(math.pi*u)**1.2
        def face(t, recess):
            x = low.x+(nose-low.x)*t
            return Vector((min(nose,x+recess),y,low.z+depth*t))
        lower = [face(.08,-.13),face(.18,-.14),face(.27,.03),
                 face(.38,.09+.51*crown),face(.64,.13+.85*crown),
                 face(.77,.16+.48*crown),face(.88,.12)]
        def cap(dx,dz):
            return Vector((nose+dx,y,top.z+dz))
        # The horizontal reverse flange crosses the old skirt ONLY above its
        # top edge. The rear face of the upright is still forward of the skirt.
        rows = [prev[0],low,*lower,cap(0,-.34),cap(.18,-.015),flange,underside,
                cap(.40,-.25),cap(.30,-.64),lower[5]+Vector((.27,0,0)),
                lower[4]+Vector((.27,0,0)),lower[3]+Vector((.30,0,0)),
                lower[2]+Vector((.30,0,0)),lower[1]+Vector((.31,0,0))]
        if len(rows)!=20:
            raise ValueError("Apron station count changed")
        for v,p in zip(mesh.vertices[i*20:i*20+20],rows):
            v.co = p
    mesh.update()
    return edit(obj.name)


class HandleForms:
    """Re-form the existing two foot stampings and grip, retaining faces/materials/edge modifiers."""
    def __init__(self):
        self.created = []

    def loft(self,name,rings,materials,*args,**kwargs):
        name = PREFIX+name
        if name in self.created:
            name += ".001"
        self.created.append(name)
        obj = bpy.data.objects[name]
        mesh = obj.data
        points = [p for ring in rings for p in ring]
        if (len(mesh.vertices)!=len(points) or
                [m.name for m in mesh.materials] != list(materials)):
            raise ValueError(("Unexpected R23 handle topology/finish",name))
        mesh.vertices.foreach_set("co",[c for p in points for c in p])
        mesh.update()
        return obj


def build():
    changes = []
    for sign,label,indices in ((1,"port",(30,32,34)),(-1,"starboard",(8,10,12))):
        lines = [sill_rectangle(SILL+f"{k:03d}") for k in indices]
        for number,outer in (("2",False),("3" if sign==1 else "1",True)):
            changes.append(apron(sign,label,number,lines,outer))
    # Move the lower root away from the 100% calibration indices AND sun.
    # Recompute both four-sided lands and the curved forging's tangents on
    # their actual casting rather than translating the three finished parts.
    forms = HandleForms()
    grip = bpy.data.objects[PREFIX+"flight forged pull with keyed overmould"]
    grip.data.attributes.remove(grip.data.attributes["contact"])
    # Keep the high shoe below the existing rubber cheek seal; moving it up
    # as far as 132.4 cm would bite the bottom edge of that seal.
    center_carrier.cheek_handle(forms,bpy.data.objects[CHEEK],116.4,130.7,"flight")
    changes.extend(edit(n) for n in forms.created)
    bpy.context.view_layer.update()
    return changes
