"""Coat the pressed bases around the cable-service lids to match the next pressed tray."""


def apply():
    import bpy

    old='K01 quadrant | graphite blue cast enamel'
    target='Field | deep-drawn grey route pocket'
    changed=[]
    for end in ('Port','Starboard'):
        obj=bpy.data.objects[end+' | aft equipment shoulder']
        far=bpy.data.objects[end+' | pillar service tray']
        if far.data.materials.find(target)<0:
            raise ValueError(f'R20 neighbouring tray finish missing on {far.name}')
        mesh=obj.data
        before=mesh.materials.find(old)
        faces=[f for f in mesh.polygons if f.material_index==before]
        if not faces:
            raise ValueError(f'Existing enamel field missing on {obj.name}')
        after=mesh.materials.find(target)
        if after<0:
            mesh.materials.append(bpy.data.materials[target]);after=len(mesh.materials)-1
        for face in faces:
            face.material_index=after
        mesh.update()
        changed.append(obj.name)
    return changed
