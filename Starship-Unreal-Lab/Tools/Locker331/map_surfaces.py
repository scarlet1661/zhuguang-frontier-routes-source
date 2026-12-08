"""Read the actual ship's render and pawn-blocking triangles around the proposed locker."""
import gzip
import json
import os
from pathlib import Path
import unreal as ue

out = Path(os.environ['WF_LOCKER331_OUT'])
level = '/Game/Wayfarer/Maps/WayfarerPlay'
assert ue.get_editor_subsystem(ue.LevelEditorSubsystem).load_level(level)
low, high = (-1140, -75, -42), (-695, 297, 195)

def xyz(v):
    return (v.x,v.y,v.z)

def near(lo, hi):
    return all(a<=b and c<=d for a,b,c,d in zip(lo,high,low,hi))

pieces = []
for actor in ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors():
    if not str(actor.get_folder_path()).startswith('Kestrel/'):
        continue
    for c in actor.get_components_by_class(ue.StaticMeshComponent):
        m=c.static_mesh
        if not m:
            continue
        blocks=actor.get_actor_enable_collision() and c.get_collision_enabled()!=ue.CollisionEnabled.NO_COLLISION and c.get_collision_response_to_channel(ue.CollisionChannel.ECC_PAWN)==ue.CollisionResponseType.ECR_BLOCK
        visible=c.is_visible() and not c.get_editor_property('hidden_in_game') and not actor.get_editor_property('hidden')
        if not blocks and not visible:
            continue
        center,ext,_=ue.SystemLibrary.get_component_bounds(c)
        if not near(xyz(center-ext),xyz(center+ext)):
            continue
        xf=c.get_world_transform()
        tris=[]
        for s in range(m.get_num_sections(0)):
            vs,idx,_,_,_=ue.ProceduralMeshLibrary.get_section_from_static_mesh(m,0,s)
            pts=[xyz(xf.transform_location(v)) for v in vs]
            for i in range(0,len(idx),3):
                tri=[pts[j] for j in idx[i:i+3]]
                if near(list(map(min,zip(*tri))),list(map(max,zip(*tri)))):
                    tris.append(tri)
        if tris:
            pieces.append(dict(name=actor.get_actor_label(),blocks=blocks,visible=visible,tris=tris))
assert any('part_01608' in p['name'] for p in pieces) and any('contact_0131' in p['name'] and p['blocks'] for p in pieces)
with gzip.open(out/'map-tris.json.gz','wt',encoding='utf8') as f:
    json.dump(pieces,f,separators=(',',':'))
