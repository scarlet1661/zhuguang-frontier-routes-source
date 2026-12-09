"""Locate contacts of the retooled front fittings with R23 neighbours before exporting."""
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import r24_cabin as cabin
import r24_controls as controls
import r24_glass as glass


def box(o):
    corners=[o.matrix_world@Vector(p) for p in o.bound_box]
    return [[f(p[i] for p in corners) for i in range(3)] for f in (min,max)]


def nearby(a,b):
    return all(a[0][i]<=b[1][i]+.02 and b[0][i]<=a[1][i]+.02 for i in range(3))


def contacts(names,active):
    graph=bpy.context.evaluated_depsgraph_get()
    bounds={o.name:box(o.evaluated_get(graph)) for o in active}
    cache={}
    def mesh(o):
        if o.name not in cache:
            cache[o.name]=controls.tree(o)
        return cache[o.name]
    result={}
    for name in names:
        o=bpy.data.objects[name]
        result[name]={}
        for other in active:
            if other!=o and nearby(bounds[name],bounds[other.name]):
                pairs=mesh(o).overlap(mesh(other))
                if pairs:
                    result[name][other.name]=len(pairs)
    return result


def main():
    base=cabin.read_json(cabin.R23/"geometry-check-A.json")
    table=cabin.read_json(cabin.preview.EVIDENCE/"K01HelmIntegration/native-r22/source-map.json")
    allowed={r["object"] for r in table["objects"]}
    allowed.update(r["object"] for r in base["changes"] if r["action"]=="add")
    plan=cabin.read_json(cabin.preview.EVIDENCE/"K01HelmIntegration/native-r22/shipping-flightdeck.json")
    retained=set(o.name for o in bpy.context.scene.objects if o.name.startswith("part_"))-set(plan["retire"])
    def active():
        return [o for o in bpy.context.scene.objects if o.name in allowed|retained and o.type in ("MESH","CURVE","FONT")
                and not o.hide_render and not all(c.hide_render for c in o.users_collection)]
    core=["stick",*[r+" | one-piece formed glare hood" for r in ("mfd-1-systems","mfd-2-nav")],
          *[o.name for o in bpy.data.objects if "formed plenum apron" in o.name or "locking connector backshell" in o.name]]
    original=contacts(core,active())
    controls.build()
    from r24_binnacle_refit import build as fit_junctions
    fit_junctions()
    rails=[r["object"] for r in glass.build()]
    allowed.update(rails)
    bpy.context.view_layer.update()
    revised=contacts(core+rails,active())
    new={n:{k:v for k,v in targets.items() if k not in original.get(n,{})}
         for n,targets in revised.items()}
    cabin.save_json(cabin.OUT/"front-contact-screen.json",
                    dict(sourceSHA256=cabin.OLD_SHA,before=original,after=revised,newPairs=new))
    print("NEW_CONTACTS", {n:d for n,d in new.items() if d})
    if any(new.values()):
        raise ValueError("Front fittings introduced a new contact; inspect before merging")


if __name__=="__main__":
    main()
