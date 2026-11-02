# One-off: list GSUB features and check a few code points in TrueType / TTC fonts (no fontTools available).
import struct, sys


def tables(b, off=0):
    n = struct.unpack('>H', b[off + 4:off + 6])[0]; t = {}
    for i in range(n):
        tag, _, o, ln = struct.unpack('>4sIII', b[off + 12 + 16 * i:off + 28 + 16 * i]); t[tag.decode('latin1')] = (o, ln)
    return t


def features(b, t):
    if 'GSUB' not in t:
        return []
    o = t['GSUB'][0]; fl = o + struct.unpack('>H', b[o + 6:o + 8])[0]; n = struct.unpack('>H', b[fl:fl + 2])[0]
    return sorted({b[fl + 2 + 6 * i:fl + 6 + 6 * i].decode('latin1') for i in range(n)})


def has_cp(b, t, cp):
    o = t['cmap'][0]; n = struct.unpack('>H', b[o + 2:o + 4])[0]
    for i in range(n):
        pid, eid, so = struct.unpack('>HHI', b[o + 4 + 8 * i:o + 12 + 8 * i]); s = o + so; fmt = struct.unpack('>H', b[s:s + 2])[0]
        if fmt == 4:
            seg = struct.unpack('>H', b[s + 6:s + 8])[0] // 2; ends = struct.unpack('>%dH' % seg, b[s + 14:s + 14 + 2 * seg]); starts = struct.unpack('>%dH' % seg, b[s + 16 + 2 * seg:s + 16 + 4 * seg])
            if any(a <= cp <= e for a, e in zip(starts, ends)):
                return True
        if fmt == 12:
            ng = struct.unpack('>I', b[s + 12:s + 16])[0]
            for g in range(ng):
                a, e, _ = struct.unpack('>III', b[s + 16 + 12 * g:s + 28 + 12 * g])
                if a <= cp <= e:
                    return True
    return False


for p in sys.argv[1:]:
    b = open(p, 'rb').read(); off = struct.unpack('>I', b[12:16])[0] if b[:4] == b'ttcf' else 0; t = tables(b, off)
    print(p.split('\\')[-1], 'fvar' in t, 'feat:', ' '.join(f for f in features(b, t) if f in ('tnum', 'pnum', 'lnum', 'onum', 'zero', 'case', 'ss01', 'ss02', 'frac', 'sups', 'halt', 'palt', 'fwid', 'hwid', 'pwid')),
          '| U+2212', has_cp(b, t, 0x2212), 'U+25B2', has_cp(b, t, 0x25B2), 'U+25BC', has_cp(b, t, 0x25BC), 'U+2192', has_cp(b, t, 0x2192), 'U+00B7', has_cp(b, t, 0xB7))
