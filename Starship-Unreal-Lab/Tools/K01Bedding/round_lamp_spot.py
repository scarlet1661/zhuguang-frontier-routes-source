"""Convert the one isolated berth lamp using a native ceiling-spot archetype from the same map."""
import struct


# Layouts from UE 5.8 FZenPackageSummary/FExportMapEntry and FObjectExport.
ZEN_ENTRY = struct.Struct('<QQIIQQQQQIB3x')
COOK_ENTRY = struct.Struct('<7iQQ13i')


def zen_exports(header):
    start, end = struct.unpack_from('<II', header, 32)
    return list(ZEN_ENTRY.iter_unpack(header[start:end]))


def light_pair(rows, data, actor_label):
    actor, = (i for i, r in enumerate(rows) if actor_label + b'\0' in data[r[0]:r[0] + r[1]])
    component, = (i for i, r in enumerate(rows) if r[4] == actor)
    return actor, component


def convert(cooked_header, zen_header, source_data, old_location, new_location):
    rows = zen_exports(zen_header)
    actor, component = light_pair(rows, source_data, b'light_part_01315__HabitatOmniLight_1335')
    donor_actor, donor_comp = light_pair(rows, source_data, b'light_part_00931__HabitatSpotLight_0958')
    before = rows[component]
    donor = rows[donor_comp]
    old_component = source_data[before[0]:before[0]+before[1]]
    assert len(old_component) == 59 and old_component[26:50] == struct.pack('<3d', *old_location)

    # Same native SpotLightComponent serialization used by all five K-01 overhead spots.
    spot = bytearray(source_data[donor[0]:donor[0]+donor[1]])
    assert len(spot) == 88 and spot[:10] == bytes.fromhex('000607022d0415041303')
    old_inner, old_outer = struct.unpack_from('<2f', spot, 10)
    old_reach, old_intensity = struct.unpack_from('<2f', spot, 19)
    assert abs(old_inner-10.90104) < .001 and old_outer == 65 and old_reach == 600
    assert abs(old_intensity - 791.7) < .001 and spot[18] == 0
    donor_location = struct.unpack_from('<3d', spot, 31)
    assert abs(donor_location[0]-300)<.001 and abs(donor_location[2]-231)<.001
    assert abs(struct.unpack_from('<3d', spot, 55)[0]+90)<.001
    direction = (0., -.13917310096, -.99026806874)
    params = dict(type='Spot', originalActor='light_part_01315', archetype='light_part_00931',
                  actorExport=actor, componentExport=component, sourceActorExport=donor_actor, sourceComponentExport=donor_comp,
                  shipAxis=direction, pitchYawRoll=[-82, -90, 0], innerHalfAngle=50, outerHalfAngle=78,
                  importedIntensity=13.8, sceneIntensityCd=.0552, radiusCm=65,
                  srgbColor=[255,214,166], castShadows=True)
    struct.pack_into('<2f', spot, 10, 50, 78)
    struct.pack_into('<2f', spot, 19, 65, params['importedIntensity'])
    spot[27:31] = bytes([166,214,255,255])  # FColor in native BGRA order.
    struct.pack_into('<3d', spot, 31, *new_location)
    struct.pack_into('<3d', spot, 55, *params['pitchYawRoll'])
    delta = len(spot) - before[1]
    data = source_data[:before[0]] + spot + source_data[before[0]+before[1]:]

    # Keep the original actors, labels, tags and references. Replace only their engine classes and CDOs.
    size_offset = struct.pack('<QQ', before[1], len(cooked_header)+before[0])
    assert cooked_header.count(size_offset) == 1
    table = cooked_header.index(size_offset) - component*COOK_ENTRY.size - 28
    cooked_rows = [list(COOK_ENTRY.unpack_from(cooked_header, table+i*COOK_ENTRY.size)) for i in range(len(rows))]
    dep_count = max(r[-5]+sum(r[-4:]) for r in cooked_rows)
    deps = len(cooked_header) - 4*dep_count
    assert struct.pack('<ii', dep_count, deps) in cooked_header[:4096]
    new_header = bytearray(cooked_header)
    for target, origin in ((actor,donor_actor),(component,donor_comp)):
        r, other = cooked_rows[target], cooked_rows[origin]
        assert r[-4:] == other[-4:]
        old_deps, donor_deps = (list(struct.unpack_from('<'+'i'*sum(q[-4:]), cooked_header, deps+4*q[-5])) for q in (r,other))
        for idx, (a,b) in enumerate(zip(old_deps,donor_deps,strict=True)):
            if a >= 0:
                continue  # Owning level / original light actor / original component.
            assert b < 0
            struct.pack_into('<i',new_header,deps+4*(r[-5]+idx),b)
        r[0],r[2] = other[0],other[2]
    boundary = len(cooked_header)+before[0]
    for i,(row,zen) in enumerate(zip(cooked_rows,rows,strict=True)):
        assert (row[7],row[8]) == (zen[1],len(cooked_header)+zen[0])
        if i == component:
            row[7] += delta
        elif row[8] > boundary:
            row[8] += delta
        COOK_ENTRY.pack_into(new_header,table+i*COOK_ENTRY.size,*row)
    bulk = struct.pack('<q',len(cooked_header)+len(source_data)-4)
    assert cooked_header[:4096].count(bulk)==1
    struct.pack_into('<q',new_header,cooked_header.index(bulk),len(cooked_header)+len(data)-4)
    return new_header, data, params


def verify(before_header, before_data, after_header, after_data, params):
    before, after = zen_exports(before_header), zen_exports(after_header)
    pair = [params['actorExport'],params['componentExport']]
    donors = [params['sourceActorExport'],params['sourceComponentExport']]
    assert list(light_pair(after,after_data,b'light_part_01315__HabitatOmniLight_1335')) == pair
    for i,(a,b) in enumerate(zip(before,after,strict=True)):
        left = before_data[a[0]:a[0]+a[1]]
        right = after_data[b[0]:b[0]+b[1]]
        if i != pair[1]:
            assert left == right, i
        expected = list(a[2:])
        if i in pair:
            donor = before[donors[pair.index(i)]]
            expected[3], expected[5] = donor[5], donor[7]
        assert tuple(expected) == b[2:], i
    return len(before)-1
