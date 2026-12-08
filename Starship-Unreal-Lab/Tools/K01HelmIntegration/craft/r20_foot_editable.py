"""Bind the shipping heel-slide roughness to the same hull-space domains in the editable cabin."""
import hashlib
import json
from pathlib import Path


def bind(record_dict):
    import bpy

    source = Path(bpy.context.scene['k01_source_root']) / 'engine/textures/footwell-surfaces.json'
    domains = {m['material']: m['domainHullCm'] for m in json.loads(source.read_bytes())['materials']}
    receipts = {}
    for side in (-1, 1):
        name = f'K01 pedals | worn heel slide {side}'
        spec = record_dict[name]['maps']['ORM']
        path = Path(spec['file'])
        if hashlib.sha256(path.read_bytes()).hexdigest() != spec['sha256']:
            raise ValueError(f'Heel mask differs from its selected source: {path}')
        material = bpy.data.materials[name]
        tree = material.node_tree
        shader = next(n for n in tree.nodes if n.type == 'BSDF_PRINCIPLED')

        def other_inputs():
            return [(s.identifier, [(link.from_node.name, link.from_socket.identifier) for link in s.links])
                    for s in shader.inputs if s.name != 'Roughness']

        before = other_inputs()
        frame = tree.nodes.get('R20 heel roughness')
        if frame:
            raise ValueError(f'Heel mask already bound in editable source: {name}')
        frame = tree.nodes.new('NodeFrame')
        frame.name = 'R20 heel roughness'
        frame.label = 'Heel slide  /  longitudinal brushed steel roughness'
        frame.location = (shader.location.x - 1160, shader.location.y - 440)

        def node(kind, x, label):
            n = tree.nodes.new(kind)
            n.parent = frame
            n.location = (x, 0)
            n.label = label
            return n

        xmin, xmax, ymin, ymax, _ = domains[name]
        # The exported native V is (ymax-Y)/width, counting pixel rows down.
        # Blender images use V upwards and therefore sample (Y-ymin)/width.
        pos = node('ShaderNodeNewGeometry', 0, 'Authored hull position, cm')
        offset = node('ShaderNodeVectorMath', 180, 'Heel plate origin')
        offset.operation = 'SUBTRACT'
        offset.inputs[1].default_value = (xmin, ymin, 0)
        tree.links.new(pos.outputs['Position'], offset.inputs[0])
        norm = node('ShaderNodeVectorMath', 360, 'Authored rest-pose UV')
        norm.operation = 'MULTIPLY'
        norm.inputs[1].default_value = (1 / (xmax - xmin), 1 / (ymax - ymin), 0)
        tree.links.new(offset.outputs[0], norm.inputs[0])
        tex = node('ShaderNodeTexImage', 540, spec['after'])
        img = bpy.data.images.get(spec['after'])
        if img is None:
            img = bpy.data.images.load(str(path), check_existing=False)
            img.name = spec['after']
            img.colorspace_settings.name = 'Non-Color'
            img.pack()
        if not img.packed_file or img.colorspace_settings.name != 'Non-Color':
            raise ValueError(f'Heel mask is not packed as linear data: {name}')
        packed_sha = hashlib.sha256(img.packed_file.data).hexdigest()
        if packed_sha != spec['sha256']:
            raise ValueError(f'Embedded mask failed byte verification: {name}')
        tex.image = img
        tex.interpolation = 'Linear'
        tex.extension = 'REPEAT'
        tree.links.new(norm.outputs[0], tex.inputs['Vector'])
        split = node('ShaderNodeSeparateColor', 820, 'G = surface roughness')
        split.mode = 'RGB'
        tree.links.new(tex.outputs['Color'], split.inputs[0])
        tree.links.new(split.outputs['Green'], shader.inputs['Roughness'])
        link = shader.inputs['Roughness'].links[0]
        if link.from_node != split or link.from_socket.name != 'Green' or before != other_inputs():
            raise ValueError(f'Unexpected Principled graph change: {name}')
        receipts[name] = {'instance': record_dict[name]['instance'], 'channel': 'G', 'packedSHA256': packed_sha,
                          'domainHullCm': [xmin, xmax, ymin, ymax], 'colorSpace': img.colorspace_settings.name,
                          'otherShaderInputsUnchanged': True}
    return receipts
