"""Separate real surface finishes at centimetre scale, including localized polishing."""
import bpy
import numpy as np
from detail_measure import pieces, bounds, deck


def apply_finishes(ctx):
    material=ctx["material"]
    def finish(name,lo,hi,rough_pair,metal,grain,bump_depth,touch=None):
        m=material(name,hi,sum(rough_pair)/2,metal)
        nt=m.node_tree;N=nt.nodes.new;link=nt.links.new;p=nt.nodes["Surface"]
        pos=N("ShaderNodeNewGeometry").outputs["Position"]
        def noise(freq,detail):
            node=N("ShaderNodeTexNoise");link(pos,node.inputs["Vector"])
            node.inputs["Scale"].default_value=freq;node.inputs["Detail"].default_value=detail
            return node.outputs["Fac"]
        def ramp(lo,hi,feed):
            r=N("ShaderNodeValToRGB")
            for e,col,t in zip(r.color_ramp.elements,(lo,hi),(.19,.81)):
                e.position=t;e.color=(*col,1)
            link(feed,r.inputs[0]);return r.outputs[0]
        coat=noise(.125,4);fine=noise(grain,2)
        link(ramp(lo,hi,coat),p.inputs["Base Color"])
        reflect=ramp([rough_pair[0]]*3,[rough_pair[1]]*3,noise(.47,3))
        if touch:
            masks=[]
            for center,radii in touch:
                sub=N("ShaderNodeVectorMath");sub.operation="SUBTRACT"
                link(pos,sub.inputs[0]);sub.inputs[1].default_value=center
                div=N("ShaderNodeVectorMath");div.operation="DIVIDE"
                link(sub.outputs[0],div.inputs[0]);div.inputs[1].default_value=radii
                norm=N("ShaderNodeVectorMath");norm.operation="LENGTH";link(div.outputs[0],norm.inputs[0])
                remap=N("ShaderNodeMapRange");remap.interpolation_type="SMOOTHERSTEP"
                link(norm.outputs["Value"],remap.inputs["Value"])
                remap.inputs["From Min"].default_value=.24;remap.inputs["From Max"].default_value=1.13
                remap.inputs["To Min"].default_value=1;remap.inputs["To Max"].default_value=0
                masks.append(remap.outputs[0])
            mask=masks[0]
            for item in masks[1:]:
                n=N("ShaderNodeMath");n.operation="MAXIMUM";link(mask,n.inputs[0]);link(item,n.inputs[1]);mask=n.outputs[0]
            mix=N("ShaderNodeMixRGB");link(mask,mix.inputs[0]);link(reflect,mix.inputs[1]);mix.inputs[2].default_value=(.29,.29,.29,1)
            reflect=mix.outputs[0]
        link(reflect,p.inputs["Roughness"])
        bump=N("ShaderNodeBump");bump.inputs["Strength"].default_value=.23
        bump.inputs["Distance"].default_value=bump_depth;link(fine,bump.inputs["Height"]);link(bump.outputs[0],p.inputs["Normal"])
        return m
    def at(side,x,y,z):
        o,ax=deck(side);return o+np.array((x,y,z))@ax
    well_touch=[(at(-1,16,4,119),(11,9,3)),(at(1,9,8,121),(12,10,4)),
                (at(1,-14,22,121),(6,6,3))]
    paint=finish("Deck finish | grey-green baked enamel, service polish",
                 (.075,.102,.091),(.147,.174,.149),(.44,.66),.30,9,.028,well_touch)
    casting=finish("Support finish | warm bead-blast conversion coat",
                   (.175,.167,.137),(.264,.254,.212),(.32,.50),.63,13,.041)
    inner=finish("Avionics finish | cold charcoal hard anodise",(.036,.049,.058),(.067,.087,.096),
                 (.30,.47),.73,15,.019)
    cap=finish("Coaming finish | low sheen black stipple",(.019,.024,.024),(.056,.063,.061),
               (.64,.83),.06,5.7,.055)
    grip=finish("Control finish | overmould with polished contact zones",(.025,.031,.03),(.052,.061,.057),
                (.52,.72),.015,10,.030,[(at(-1,20,15,130),(11,8,7)),(at(1,3,5,119),(10,9,6))])
    for obj in ctx["scene"].objects:
        for slot in obj.material_slots:
            if not slot.material:continue
            if slot.material.name=="E2 | olive grey stove enamel":slot.material=paint
            elif slot.material.name=="E2 | moulded grip elastomer":slot.material=grip
            elif slot.material==ctx["carbon"]:slot.material=cap
            elif obj.name.startswith(("Aft LRU cover | folded service flange","Aft cover | cooling louvre")):
                slot.material=paint if "flange" in obj.name else inner
    rack=bpy.data.objects["Reference rack, pedal shaft and side stations"]
    # Apply new coating only to the relevant islands of the archived rack.
    # The original annunciator caps share those historical material names.
    for m in (paint,casting,inner):rack.data.materials.append(m)
    indices={m.name:rack.data.materials.find(m.name) for m in (paint,casting,inner)}
    for part in pieces(rack):
        side=-1 if part.xyz[:,1].mean()>0 else 1
        center,d=bounds(part,deck(side))
        target=None
        if part.mat=="panelGrey" and 95<d[2]<125:target=casting
        elif part.mat=="panelGrey" and (d[0]>65 or d[1]>100):target=paint
        elif part.mat=="panelDark" and d[0]>45 and d[1]>50:target=inner
        if target:
            for i in part.faces:rack.data.polygons[i].material_index=indices[target.name]
