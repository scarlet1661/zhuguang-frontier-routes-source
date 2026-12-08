"""Choose an exterior source view at the windshield for the two recorded Haven orbits."""
import numpy as np
from PIL import Image
from compare636 import front_mask
from hangar_reflection_paths import L, geometry, intersect, read, read_panes, ref, ue_basis, write, xyz

out = L / 'Automation/Evidence/Canopy656'
world = L / 'SourceData/RuntimeWorld'
walls = ('wpart_00281', 'wpart_00329')


def wall_faces():
    result = []
    for part in read(world / 'import-manifest.json')['parts']:
        if part['id'] in walls:
            mesh = geometry(world / 'FBX' / part['fbx'], part['id'])
            vertices = np.asarray(mesh['vertices']) * [100, -100, 100] + part['origin']
            result.append((part['id'], vertices[np.asarray(mesh['polygons'])]))
    assert len(result) == 2
    return result


def view_rays(frame, camera, triangles, targets):
    width, height = Image.open(frame).size
    eye = xyz(camera['eye'])
    front, right, up = ue_basis(xyz(camera['rotation']))
    x0, y0, x1, y1 = front_mask((width, height), camera, triangles).getbbox()
    yy, xx = np.mgrid[y0:y1, x0:x1]
    focal = .5 * width / np.tan(np.deg2rad(camera['fov'] / 2))
    rays = front + ((xx.ravel()[:, None] + .5 - width/2) * right -
                    (yy.ravel()[:, None] + .5 - height/2) * up) / focal
    rays /= np.linalg.norm(rays, axis=1, keepdims=True)
    depth, face = intersect(np.broadcast_to(eye, rays.shape), rays, triangles)
    keep = face >= 0
    rays = rays[keep]
    points = eye + rays * depth[keep, None]
    a, b, c = triangles[face[keep]].transpose(1, 0, 2)
    normals = np.cross(b-a, c-a)
    normals /= np.linalg.norm(normals, axis=1, keepdims=True)
    cos = (normals*rays).sum(1)
    mirrors = rays - 2*cos[:, None]*normals
    distance = np.min([intersect(points, mirrors, tri)[0] for _, tri in targets], axis=0)
    assert np.isfinite(distance).all()
    return xx.ravel()[keep], yy.ravel()[keep], points + mirrors*distance[:, None], mirrors, np.abs(cos), points


def get_views():
    result = []
    for task, name in [('Canopy636', 'external-before.png'), ('Canopy642', 'wall-present.png')]:
        folder = out.parent / task / '720'
        data = read(folder / 'phase-108.json')['presentationMetrics']['samples']
        result.append((folder / name, next(row for row in data if row['file'] == name)))
    return result


def main():
    triangles = next(p[1] for p in read_panes() if p[0] == 'part_01822')
    targets = wall_faces()
    probe = np.unique(triangles.reshape(-1, 3), axis=0).mean(0)
    views = get_views()
    rows = [view_rays(frame, camera, triangles, targets) for frame, camera in views]
    # Put the source camera outside the glass, facing the wall hit by the reflected rays.
    center = np.concatenate([row[2] for row in rows]).mean(0)
    aim = center - probe
    probe += 12 * aim / np.linalg.norm(aim)
    rot = np.rad2deg([np.arctan2(aim[2], np.hypot(*aim[:2])), np.arctan2(aim[1], aim[0]), 0])
    axes = ue_basis(rot)
    samples = []
    for (frame, cam), (_, _, ends, mirrors, _, _) in zip(views, rows, strict=True):
        local = (ends-probe) @ axes.T
        assert (local[:, 0] > 0).all()
        slopes = local[:, 1:] / local[:, :1]
        source_rays = (ends-probe)/np.linalg.norm(ends-probe, axis=1, keepdims=True)
        parallax = np.rad2deg(np.arccos(np.clip((source_rays*mirrors).sum(1), -1, 1)))
        samples.append(dict(frame=ref(frame), camera=cam, pixels=len(ends), maxSlope=np.abs(slopes).max(0).tolist(),
                            uncorrectedDirectionErrorDeg=np.percentile(parallax, [50, 95, 100]).tolist()))
    reach = np.max([r['maxSlope'] for r in samples], axis=0)
    # A 16:9 camera must also cover the vertical footprint. Leave 10% compositional margin.
    fov = float(np.ceil(np.rad2deg(2*np.arctan(1.1*max(reach[0], reach[1]*16/9)))))
    out.mkdir(exist_ok=True)
    write(out/'probe.json', dict(locationCm=probe.tolist(), rotationDeg=rot.tolist(), hfov=fov, views=samples,
          scope='Geometric mirror with two known hangar wall meshes. Foreground and reflected occluders require native images.'))
    print(probe, rot, fov, [s['uncorrectedDirectionErrorDeg'] for s in samples])


if __name__ == '__main__':
    main()
