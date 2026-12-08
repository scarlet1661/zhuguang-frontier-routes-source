"""Replace the two pull pockets on the B transom with inset hex tool locks."""
from pathlib import Path
import json
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
TOOLS = HERE.parents[1]
sys.path.insert(0, str(TOOLS))
from K01Transom920.model.inspect import BODY, base, prior


from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

RADIUS = 5.6
FACE_X = -1150.6
LOCK_Y = 169.0
LOCK_Z = 151.5


def cut_lock(mesh, panel_tri, center, graphite, metal, well):
    # Each bore fits wholly inside one original face. At the three old corners
    # retain both UV channels and vertex normals, also on the newly split face.
    angle = np.arange(24) * np.pi / 12
    direction = np.column_stack((np.cos(angle), np.sin(angle)))
    ring = center + RADIUS * direction
    yz = panel_tri[:, 1:3]
    coords = np.vstack((yz, ring))
    # An aft-facing triangle is clockwise in the YZ chart. CDT expects the
    # boundary counterclockwise when computing face ownership.
    outer = [0, 2, 1] if np.linalg.det(yz[1:]-yz[0])<0 else [0, 1, 2]
    hole = list(range(3, len(coords)))
    verts, _, faces, _, _, owners = delaunay_2d_cdt(
        [Vector(p) for p in coords], [], [outer, hole], 0, 1.e-6)
    basis = np.vstack((yz.T, np.ones(3)))
    skin_area = 0.
    for face, groups in zip(faces, owners):
        if groups == [0]:
            points = np.array([list(verts[i]) for i in face])
            skin_area += abs(np.linalg.det(points[1:]-points[0])) / 2
            weights = np.linalg.solve(basis, np.column_stack((points, np.ones(3))).T).T
            mesh.add(weights @ panel_tri, graphite)
    bore_area = len(ring)*RADIUS**2*np.sin(2*np.pi/len(ring))/2
    assert abs(skin_area + bore_area - abs(np.linalg.det(yz[1:]-yz[0]))/2) < .02

    # The outer seat breaks inward. The tool interface has six flats and a floor.
    hex_radius = 1.60 / np.cos((angle % (np.pi / 3)) - np.pi / 6)
    def layer(radius, depth):
        profile = center + direction * np.broadcast_to(radius, (len(angle),))[:, None]
        return np.column_stack((np.full(len(angle), FACE_X + depth), profile))
    layers = [(layer(RADIUS, 0), graphite), (layer(5.08, .41), well),
              (layer(4.76, .41), well), (layer(4.53, .12), metal),
              (layer(hex_radius + .32, .12), metal), (layer(hex_radius, .47), metal),
              (layer(hex_radius, 1.75), well)]
    for (a, _), (b, slot) in zip(layers, layers[1:]):
        for i, point in enumerate(a):
            j = (i+1) % len(a)
            start = len(mesh.faces)
            inward = np.r_[-1., -direction[i]]
            mesh.facet([point, a[j], b[j], b[i]], inward)
            mesh.slots[start:] = [slot] * (len(mesh.faces)-start)
    # Triangle fan from the center avoids degenerates along the six straight runs.
    b = layers[-1][0]
    for i, v in enumerate(b):
        start = len(mesh.faces)
        mesh.facet([[FACE_X+1.75, *center], v, b[(i+1) % len(b)]], [-1.,0,0])
        mesh.slots[start:] = [well] * (len(mesh.faces)-start)


def build():
    stock, row, uv = base(TOOLS/'K01Transom920/model')
    assert row['sha256'] == 'ecec0218c236d7d507926a1da9adaaf933f9f3b457c178e327f9e3a09e5664f9'
    f = np.asarray(stock.faces)
    slots = np.asarray(stock.slots)
    p = f[:, :, :3]
    ivory, graphite, well = [row['slots'].index(s) for s in ('K01_Ivory','K01_Graphite','K01_SocketMatte')]
    alloy = row['slots'].index('K01_Sage')
    flat = ((slots == graphite) & (np.abs(p[:,:,0]-FACE_X).max(1) < .015)
            & (np.abs(p[:,:,1]).max(1) < 202) & (p[:,:,2].min(1) > 58)
            & (p[:,:,2].max(1) < 235))
    assert flat.sum() == 32
    skin_ids = np.flatnonzero(flat)
    skin = f[flat]
    yz = skin[:,:,1:3]
    edges = np.roll(yz,-1,axis=1) - yz
    skip = np.zeros(len(f),dtype=bool)
    added = prior.io.Surface()
    for sign in (-1,1):
        old_y = sign*107.
        pocket = (np.isin(slots,[ivory,graphite]) & (np.abs(p[:,:,1]-old_y).max(1)<30.01)
                  & (p[:,:,0].min(1)>-1151) & (p[:,:,0].max(1)<-1141)
                  & (p[:,:,2].min(1)>135.99) & (p[:,:,2].max(1)<167.01))
        assert pocket.sum() == 214 and not (pocket & flat).any()
        skip |= pocket
        rim_points = yz.reshape(-1,2)
        rim_points = np.unique(rim_points[(abs(rim_points[:,0]-old_y)<30.01)
                                         & (abs(rim_points[:,1]-151.5)<15.51)],axis=0)
        assert len(rim_points)==8
        theta = np.arctan2(rim_points[:,1]-151.5,rim_points[:,0]-old_y)
        rim_points = rim_points[np.argsort(theta)]
        start = len(added.faces)
        added.facet([[FACE_X,*q] for q in rim_points],[-1.,0,0])
        added.slots[start:] = [graphite]*(len(added.faces)-start)
        center = np.array([sign*LOCK_Y, LOCK_Z])
        d = center-yz
        side = (edges[:,:,0]*d[:,:,1]-edges[:,:,1]*d[:,:,0])/np.linalg.norm(edges,axis=2)
        contains = np.maximum(side.min(1), (-side).min(1))>RADIUS+.1
        assert contains.sum()==1
        idx = skin_ids[contains][0]
        skip[idx]=True
        cut_lock(added, f[idx], center, graphite, alloy, well)
    out = prior.io.Surface()
    out.faces = list(f[~skip]) + added.faces
    out.slots = list(slots[~skip]) + added.slots
    io = prior.io
    io.HERE = HERE
    io.ASSET = row['asset'].split('/Meshes/')[0]
    io.ORIGINS[BODY] = np.asarray(row['pivotCm'])
    result = io.register(BODY, out, row['slotAssets'], uv, row['sha256'], dict(sourcePivotCm=row['pivotCm']))
    (HERE/'manifest.json').write_text(json.dumps({'parts':{BODY:result}},indent=2))
    print('B transom locks:',result['triangles'],'triangles;',int(skip.sum()),'source triangles replaced')


if __name__ == '__main__':
    build()
