"""One unrolled traffic strip and one contact atlas, using centimetres in ship axes."""
import bpy,math
from collections import Counter

def assign(parts):
    stats=Counter()
    for row in parts:
        name=row['object']
        if name.startswith('H14 | Deck cassettes | tread insert'):
            key='Walk1045'
        elif name.startswith('H18 | Transit casings | soft grip'):
            key='Touch1045'
        elif name.startswith('H05 | Repeater lower rail | rocker'):
            key='Touch1045'
        else:continue
        ob=bpy.data.objects[name]
        if ob.data.users>1:ob.data=ob.data.copy()
        m=ob.data
        assert len(m.materials)==1
        uv=m.uv_layers.active or m.uv_layers.new(name='Contact fit')
        mid=[(a+b)/2 for a,b in zip(row['boundsMin'],row['boundsMax'])]
        material=bpy.data.materials.get(key) or bpy.data.materials.new(key)
        material.diffuse_color=(.055,.068,.075,1)
        m.materials[0]=material
        row.update(priorFinish=row['finish'],finish=key,uvLayer=uv.name)
        if key=='Walk1045':kind='walk'
        elif 'soft grip' in name:kind='grip'
        else:kind='rocker'
        stats[kind]+=1
        for f in m.polygons:
            coord=[]
            for j in f.loop_indices:
                x,ny,z=ob.matrix_world@m.vertices[m.loops[j].vertex_index].co
                y=-ny
                if kind=='walk':
                    # Keep UVs nondegenerate through the folded side and end faces.
                    u=(x+105+(z-2.1 if abs(f.normal.x)>.65 else 0))/456
                    v=(ny+76+(z-2.1 if abs(f.normal.y)>.65 else 0))/152
                elif kind=='rocker':
                    u=.77+(x-211)/60
                    v=.1+(z-102)/8
                    if abs(f.normal.x)>.65:u+=(y-282)/60
                    if abs(f.normal.z)>.65:v+=(y-282)/8
                else:
                    strip=2*int(mid[0]>0)+int(mid[1]>0)
                    t=math.atan2(y-mid[1],x-mid[0])/(2*math.pi)+.5
                    u=(strip+.055+.89*t)*.1875
                    v=(z-89)/32
                    if abs(f.normal.z)>.88:
                        u=(strip+.5+(x-mid[0])*.16)*.1875
                        v+=(y-mid[1])*.017
                coord.append([u,v])
            if kind=='grip' and abs(f.normal.z)<=.88 and max(t[0] for t in coord)-min(t[0] for t in coord)>.09:
                for t in coord:
                    if t[0]<(strip+.5)*.1875:t[0]+=.89*.1875
            for j,q in zip(f.loop_indices,coord):
                assert all(0<v<1 for v in q),(name,q)
                uv.data[j].uv=q
        m.update()
    assert stats==dict(walk=5,grip=4,rocker=3),stats
    return dict(stats)
