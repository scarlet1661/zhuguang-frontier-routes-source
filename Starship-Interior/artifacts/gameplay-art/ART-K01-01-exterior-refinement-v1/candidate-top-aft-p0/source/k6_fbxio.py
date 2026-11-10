# ART-K01-01 starboard fore hull (Claude, MAIN416): raw-preserving binary FBX 7400 reader / writer, no Blender.
# MAIN416 allows no geometry change at all, so the candidate is NOT a re-export: the base file is parsed into a node tree that keeps every property
# as its original encoded bytes (compressed arrays stay compressed), only the wanted properties are replaced, and the tree is written back with the
# node end offsets recomputed. A tree written without an edit is byte-identical to the file it was read from (checked by k6_build on the base).
# Node record (versions below 7500): uint32 end offset, uint32 property count, uint32 property bytes, uint8 name length, name, properties,
# nested records, and - when the record has a nested list - a 13 byte null record. The file ends with a null record and the footer.
import struct, zlib
import numpy as np

MAGIC = b'Kaydara FBX Binary  \x00\x1a\x00'
FOOT_MAGIC = b'\xf8\x5a\x8c\x6a\xde\xf5\xd9\x7e\xec\xe9\x0c\xe3\x75\x8f\x29\x0b'
SCALAR = {'Y': '<h', 'C': '<?', 'I': '<i', 'F': '<f', 'D': '<d', 'L': '<q'}
ARRAY = {'f': '<f4', 'd': '<f8', 'l': '<i8', 'i': '<i4', 'b': '?'}


class Node:
    __slots__ = ('name', 'props', 'kids', 'sentinel')

    def __init__(self, name, props, kids, sentinel):
        self.name, self.props, self.kids, self.sentinel = name, props, kids, sentinel

    def find(self, name): return [k for k in self.kids if k.name == name]

    def one(self, name):
        k = self.find(name); assert len(k) == 1, (self.name, name, len(k)); return k[0]


def _prop_len(b, o):
    t = chr(b[o])
    if t in SCALAR: return 1 + struct.calcsize(SCALAR[t])
    if t in ARRAY: return 13 + struct.unpack_from('<I', b, o + 9)[0]
    if t in 'SR': return 5 + struct.unpack_from('<I', b, o + 1)[0]
    raise ValueError('FBX property type %r at %d' % (t, o))


def read(path):
    """-> {'version', 'top': [Node], 'footId': 16 bytes, 'bytes': the file}"""
    b = open(path, 'rb').read(); assert b[:23] == MAGIC, path
    ver = struct.unpack_from('<I', b, 23)[0]; assert ver < 7500, ('only the 32 bit record layout is handled', ver)

    def node(o):
        end, nprop, plen = struct.unpack_from('<III', b, o)
        if end == 0: return None, o + 13
        nl = b[o + 12]; name = b[o + 13:o + 13 + nl]; o += 13 + nl; props = []; p0 = o
        for _ in range(nprop): n = _prop_len(b, o); props.append(b[o:o + n]); o += n
        assert o - p0 == plen, (name, o - p0, plen)
        kids = []; sentinel = False
        while o < end:
            k, o = node(o)
            if k is None: sentinel = True; break
            kids.append(k)
        assert o == end, (name, o, end)
        return Node(name.decode('ascii'), props, kids, sentinel), end
    top = []; o = 27
    while True:
        k, o = node(o)
        if k is None: break
        top.append(k)
    foot = b[o:]; fid = foot[:16]; doc = {'version': ver, 'top': top, 'footId': fid, 'bytes': b}
    assert foot == _footer(o, ver, fid), 'footer layout is not the one this writer produces'
    return doc


def _footer(offset, ver, fid):
    o = offset + 20; pad = ((o + 15) & ~15) - o
    if pad == 0: pad = 16
    return fid + b'\x00' * 4 + b'\x00' * pad + struct.pack('<I', ver) + b'\x00' * 120 + FOOT_MAGIC


def write_bytes(doc):
    def node(n, o):
        nm = n.name.encode('ascii'); pb = b''.join(n.props); body = o + 13 + len(nm) + len(pb); out = []; c = body
        for k in n.kids: kb = node(k, c); out.append(kb); c += len(kb)
        if n.sentinel: out.append(b'\x00' * 13); c += 13
        return struct.pack('<III', c, len(n.props), len(pb)) + bytes([len(nm)]) + nm + pb + b''.join(out)
    parts = [MAGIC + struct.pack('<I', doc['version'])]; o = 27
    for n in doc['top']: nb = node(n, o); parts.append(nb); o += len(nb)
    parts.append(b'\x00' * 13); o += 13
    parts.append(_footer(o, doc['version'], doc['footId'])); return b''.join(parts)


# ---------------------------------------------------------------- property values
def value(raw):
    t = chr(raw[0])
    if t in SCALAR: return struct.unpack_from(SCALAR[t], raw, 1)[0]
    if t in ARRAY:
        n, enc, ln = struct.unpack_from('<III', raw, 1); data = raw[13:13 + ln]
        if enc == 1: data = zlib.decompress(data)
        return np.frombuffer(data, dtype=ARRAY[t], count=n).copy()
    return raw[5:]


def scalar(t, v): return t.encode('ascii') + struct.pack(SCALAR[t], v)


def string(v, t='S'): return t.encode('ascii') + struct.pack('<I', len(v)) + v


def array(t, a):
    a = np.ascontiguousarray(a, dtype=ARRAY[t]); data = a.tobytes(); enc = 0
    if len(data) > 128: data = zlib.compress(data, 1); enc = 1                            # the layout Blender's exporter writes
    return t.encode('ascii') + struct.pack('<III', a.size, enc, len(data)) + data


def clone(n): return Node(n.name, list(n.props), [clone(k) for k in n.kids], n.sentinel)


def walk(nodes, path=''):
    """every node with a path of names and sibling indices, e.g. Objects[4]/Geometry[0]/LayerElementUV[1]/UV[0]"""
    seen = {}
    for n in nodes:
        i = seen.get(n.name, 0); seen[n.name] = i + 1; p = '%s%s[%d]' % (path, n.name, i); yield p, n
        yield from walk(n.kids, p + '/')
