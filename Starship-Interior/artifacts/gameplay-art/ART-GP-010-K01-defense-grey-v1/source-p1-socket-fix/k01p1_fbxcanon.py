# ART-GP-010-P1-A socket fix (Claude): canonical, ID-free view of a binary FBX for content comparison (k01d_fbx.parse_fbx reader). Models,
# geometries, materials and connections are keyed by name, numeric object IDs dropped, header / document timestamps left out, so two exports
# of the same scene compare equal and any change of a vertex, index, normal, UV, material or transform shows up. Plus the calibrated model
# of the native socket import (Codex Turret250 measurement).
import math
import numpy as np
import k01d_fbx as X


def _val(v):
    if isinstance(v, bytes):
        return v.split(b'\x00')[0].decode('utf-8', 'replace')
    if isinstance(v, list):
        return [_val(x) for x in v]
    return v


def _node(n, drop=()):
    name, props, kids = n
    return {'name': name, 'props': [_val(p) for p in props], 'kids': [_node(k, drop) for k in kids if k[0] not in drop]}


def canon(path):
    top, ver = X.parse_fbx(path); objs = X.find(top, 'Objects')[0][2]
    names = {o[1][0]: '%s:%s' % (o[0], _val(o[1][1])) for o in objs}
    conns = sorted('%s -> %s' % (names.get(c[1][1], 'root' if c[1][1] == 0 else c[1][1]), names.get(c[1][2], 'root' if c[1][2] == 0 else c[1][2]))
                   for c in X.find(X.find(top, 'Connections')[0][2], 'C'))
    out = {'fbxVersion': ver, 'globalSettings': X.props70(X.find(top, 'GlobalSettings')[0]), 'connections': conns, 'objects': {}}
    for o in objs:
        k = names[o[1][0]]; d = _node(o); d['props'] = d['props'][1:]       # drop the numeric ID
        out['objects'][k] = d
    out['globalSettings'] = {k: _val(v) for k, v in out['globalSettings'].items()}
    return out


def diff(a, b, path=''):
    """list of paths where two canonical trees differ"""
    if type(a) != type(b):
        return [path]
    if isinstance(a, dict):
        out = []
        for k in sorted(set(a) | set(b)):
            out += diff(a.get(k), b.get(k), path + '/' + str(k)) if (k in a and k in b) else [path + '/' + str(k)]
        return out
    if isinstance(a, list):
        if len(a) != len(b):
            return [path + '[len]']
        out = []
        for i, (x, y) in enumerate(zip(a, b)):
            out += diff(x, y, '%s[%d]' % (path, i))
        return out
    return [] if a == b else [path]


def euler_xyz(deg):
    """FBX default rotation order eEulerXYZ: R = Rz . Ry . Rx (degrees)"""
    x, y, z = [math.radians(v) for v in deg]
    cx, sx, cy, sy, cz, sz = math.cos(x), math.sin(x), math.cos(y), math.sin(y), math.cos(z), math.sin(z)
    Rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]]); Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]); Rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return Rz @ Ry @ Rx


MIRROR = np.diag([1.0, -1.0, 1.0])


def native_socket(mesh_lcl_rot, sock_lcl_t, sock_lcl_rot):
    """calibrated model of the native static-mesh socket import (Codex Turret250, frozen P1 file): the socket position comes out relative to the
    mesh in UE axes (file y negated) and the socket rotation keeps the mesh node's Lcl rotation: R_UE = M (R_mesh R_socket) M, M = diag(1,-1,1).
    With the frozen file (R_mesh = Rz(180), R_socket = I) it reproduces the measured position (180, -/+9.5, 0) and direction (-1, 8.7e-8, 0)."""
    t = MIRROR @ np.asarray(sock_lcl_t, float)
    R = MIRROR @ euler_xyz(mesh_lcl_rot or (0, 0, 0)) @ euler_xyz(sock_lcl_rot or (0, 0, 0)) @ MIRROR
    return {'positionCm': t.tolist(), 'direction': R[:, 0].tolist(), 'up': R[:, 2].tolist()}


def sockets(path):
    """socket Null models parented to the mesh model: name -> (Lcl Translation, Lcl Rotation, Lcl Scaling, parent is the mesh)"""
    top, ver = X.parse_fbx(path); objs = X.find(top, 'Objects')[0][2]
    models = {m[1][0]: m for m in X.find(objs, 'Model')}
    conns = [c[1] for c in X.find(X.find(top, 'Connections')[0][2], 'C')]
    mesh = [i for i, m in models.items() if m[1][2] == b'Mesh']
    out = {}
    for i, m in models.items():
        if m[1][2] == b'Null':
            p = X.props70(m); par = [c[2] for c in conns if c[1] == i]
            out[_val(m[1][1])] = {'t': p.get('Lcl Translation'), 'r': p.get('Lcl Rotation'), 's': p.get('Lcl Scaling'), 'parentIsMesh': par == mesh and len(mesh) == 1}
    meshrot = X.props70(models[mesh[0]]).get('Lcl Rotation') if len(mesh) == 1 else None
    return out, meshrot
