"""Bind the four cooked-preview map sets into the editable surface graphs, without changing mesh UVs."""
import hashlib
import json
from pathlib import Path

import bpy

LAB=Path(__file__).resolve().parents[3]
PLAN=LAB/'Automation/Evidence/K01HelmIntegration/craft-r19/author-finishes/whole-cabin-surfaces.json'
NAMES={'K01 upholstery | headrest central panel and cheeks','K01 upholstery | reinforced slate bias panel',
       'Field | pore-finished service console -1','Field | pore-finished service console 1'}


def bind_preview(plan_path=PLAN):
    plan=json.loads(Path(plan_path).read_bytes())
    if set(plan)!=NAMES:
        raise ValueError(('unexpected R19 finishes',set(plan)))
    report={}
    for name,record in plan.items():
        mat=bpy.data.materials[name]
        nodes=mat.node_tree.nodes
        links=mat.node_tree.links
        f=nodes.get('R19 actual packed surface')
        if f is not None:
            raise ValueError('R19 surface already bound: '+name)
        f=nodes.new('NodeFrame');f.name='R19 actual packed surface';f.label='R19  /  native texture sources'
        shader=next(n for n in nodes if n.type=='BSDF_PRINCIPLED')
        f.location=(shader.location.x-1400,shader.location.y-850)
        def node(kind,x,y,label):
            n=nodes.new(kind);n.parent=f;n.location=(x,y);n.label=label
            return n
        def math(op,a,b,x,y):
            n=node('ShaderNodeMath',x,y,op.lower());n.operation=op
            for i,src in enumerate((a,b)):
                if isinstance(src,(int,float)):n.inputs[i].default_value=src
                else: links.new(src,n.inputs[i])
            return n.outputs[0]
        def choice(flag,yes,no,x,y):
            a=math('MULTIPLY',flag,yes,x,y)
            inv=math('SUBTRACT',1,flag,x,y-120)
            b=math('MULTIPLY',inv,no,x+140,y-120)
            return math('ADD',a,b,x+280,y)
        cloth=name.startswith('K01 upholstery')
        if cloth:
            uv=node('ShaderNodeUVMap',0,40,'Original cut UV in 5.1 cm units')
            uv.uv_map='Tailored cover cm'
            scale=node('ShaderNodeVectorMath',180,40,'11.3 cm full repeat');scale.operation='SCALE'
            scale.inputs[3].default_value=5.1/11.3;links.new(uv.outputs['UV'],scale.inputs[0])
            coords=scale.outputs[0]
        else:
            # exporter: select dominant triangle plane in ship-space centimetres,
            # TEXCOORD_1 = planar / 8. M_Cabin_Coat then multiplies by 0.5.
            # Blender image V runs up while native masks originate at the top.
            g=node('ShaderNodeNewGeometry',0,40,'Hull centimetres in the authored rest pose')
            pos=node('ShaderNodeSeparateXYZ',160,120,'Ship position');links.new(g.outputs['Position'],pos.inputs[0])
            norm=node('ShaderNodeVectorMath',160,-40,'Dominant face normal');norm.operation='ABSOLUTE'
            links.new(g.outputs['True Normal'],norm.inputs[0])
            n=node('ShaderNodeSeparateXYZ',340,-40,'Axes');links.new(norm.outputs[0],n.inputs[0])
            # numpy.argmax resolves ties in favour of X then Y.
            is_x=math('SUBTRACT',1,math('LESS_THAN',n.outputs[0],math('MAXIMUM',n.outputs[1],n.outputs[2],495,-120),642,-120),782,-120)
            is_z=math('GREATER_THAN',n.outputs[2],math('MAXIMUM',n.outputs[0],n.outputs[1],495,-260),642,-260)
            u=choice(is_x,pos.outputs[1],pos.outputs[0],965,215)
            v=choice(is_z,pos.outputs[1],pos.outputs[2],965,-120)
            join=node('ShaderNodeCombineXYZ',1390,100,'UE UV1 / 2 including image-origin conversion')
            links.new(math('MULTIPLY',u,1/16,1260,215),join.inputs[0])
            links.new(math('MULTIPLY',v,-1/16,1260,-115),join.inputs[1])
            coords=join.outputs[0]
        offset=435 if cloth else 1600
        maps={}
        for i,key in enumerate(('BaseColor','ORM','Normal')):
            meta=record['maps'][key];p=Path(meta['file'])
            if hashlib.sha256(p.read_bytes()).hexdigest()!=meta['sha256']:
                raise ValueError('Map differs from R19 recipe: '+str(p))
            image=bpy.data.images.get(meta['after'])
            if image is None:
                image=bpy.data.images.load(str(p),check_existing=False)
                image.name=meta['after']
                image.colorspace_settings.name='sRGB' if key=='BaseColor' else 'Non-Color'
                image.pack()
                image['sourceFileSHA256']=meta['sha256']
            if not image.packed_file or image.get('sourceFileSHA256')!=meta['sha256']:
                raise ValueError('Packed image mismatch: '+meta['after'])
            tex=node('ShaderNodeTexImage',offset,255-i*240,key+'  /  '+meta['after'])
            tex.image=image;tex.extension='REPEAT';tex.interpolation='Linear'
            links.new(coords,tex.inputs['Vector']);maps[key]=tex.outputs['Color']
        color=maps['BaseColor']
        channels=node('ShaderNodeSeparateColor',offset+260,25,'R AO, G roughness, B metallic')
        links.new(maps['ORM'],channels.inputs[0]);rough=channels.outputs[1]
        if cloth:
            for index,(attribute,tint) in enumerate((('Compressed nap',(.81,.87,.90,1)),('Cheek return',(.70,.73,.77,1)))):
                if index and 'central panel' not in name:continue
                attr=node('ShaderNodeAttribute',offset+265,460+index*170,attribute);attr.attribute_name=attribute
                mix=node('ShaderNodeMixRGB',offset+485+index*150,330,'Local compression and cheek dye')
                mix.blend_type='MULTIPLY';mix.inputs[2].default_value=tint
                links.new(attr.outputs['Fac'],mix.inputs[0]);links.new(color,mix.inputs[1]);color=mix.outputs[0]
                if not index:rough=math('SUBTRACT',rough,math('MULTIPLY',attr.outputs['Fac'],.115,offset+410,-30),offset+600,-30)
        links.new(color,shader.inputs['Base Color']);links.new(rough,shader.inputs['Roughness'])
        links.new(channels.outputs[2],shader.inputs['Metallic'])
        # The shipped textures encode DirectX tangent-space green. Blender's
        # tangent normal convention inverts that one component.
        split=node('ShaderNodeSeparateXYZ',offset+265,-212,'DirectX normal')
        links.new(maps['Normal'],split.inputs[0])
        joined=node('ShaderNodeCombineXYZ',offset+535,-210,'Blender normal')
        links.new(split.outputs[0],joined.inputs[0]);links.new(split.outputs[2],joined.inputs[2])
        links.new(math('SUBTRACT',1,split.outputs[1],offset+385,-300),joined.inputs[1])
        normal=node('ShaderNodeNormalMap',offset+685,-210,'Tangent surface')
        if cloth: normal.uv_map='Tailored cover cm'
        links.new(joined.outputs[0],normal.inputs['Color']);links.new(normal.outputs['Normal'],shader.inputs['Normal'])
        report[name]={'instance':record['instance'],'maps':{k:m['sha256'] for k,m in record['maps'].items()},
                      'mapping':'existing cut UV times 5.1 / 11.3' if cloth else 'dominant hull face plane in cm divided by 16',
                      'packed':True}
    return report
