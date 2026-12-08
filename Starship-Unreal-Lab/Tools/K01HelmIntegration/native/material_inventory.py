import bpy, json, sys
from pathlib import Path
rows={}
for m in bpy.data.materials:
    if not m.node_tree:continue
    nodes=m.node_tree.nodes
    ps=next((n for n in nodes if n.type=='BSDF_PRINCIPLED'),None)
    rows[m.name]={'types':list(dict.fromkeys(n.type for n in nodes)),
      'images':[n.image.name for n in nodes if n.type=='TEX_IMAGE' and n.image],
      'color':list(ps.inputs['Base Color'].default_value) if ps else list(m.diffuse_color),
      'roughness':ps.inputs['Roughness'].default_value if ps else None,
      'links':[(edge.from_node.type,edge.to_socket.name) for edge in m.node_tree.links if edge.to_node==ps]}
Path(sys.argv[-1]).write_text(json.dumps(rows,ensure_ascii=False),encoding='utf8')
