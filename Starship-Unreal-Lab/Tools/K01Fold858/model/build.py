"""Give the integral K-01 pressing a continuous rolled shoulder at its change of plane."""
from pathlib import Path
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from K01Integral857.model import build as previous

norm = previous.prior.norm


def formed_skin(mesh, grid, hints, arc, joints, slots, *, shoulder_rise=3.5, flat_land=None, rolled_return=None):
    center = grid[:, 6].copy()
    lateral = hints[:, 0]
    # The lower run turns in toward the glass. Ease the outside of the metal
    # section outward without moving the glazing contact or the rubber foot.
    sill = np.clip((207. - center[:, 2]) / 25., 0., 1.)
    sill *= sill * (3. - 2. * sill)
    section = np.array([0., .30, .79, .97, 1., .86, .62, .37, .22, .105, .035, 0., 0.])
    grid += (shoulder_rise * sill[:, None, None] * section[None, :, None]) * lateral[:, None]

    # Compute normal angles from the formed sheet on both sides of each roll.
    # A physical-distance kernel is independent of the closely spaced bend rings.
    widths = np.linalg.norm(np.diff(grid, axis=1), axis=2)
    mid = (grid[:, 1:] + grid[:, :-1]) * .5
    faces = norm(np.cross(np.diff(grid, axis=1), np.gradient(mid, arc, axis=0)))
    orientation = np.where(np.sum(faces*lateral[:, None], axis=2) > 0., 1., -1.)
    if rolled_return is not None:
        # The return bends past the lateral tangent. Keep the winding of the
        # adjoining sheet across that lip, including its contact with the pane.
        orientation[rolled_return, 5:] = orientation[rolled_return, 4:5]
    faces *= orientation[:, :, None]
    ds = np.gradient(arc)
    weights = np.exp(-.5*((arc[:, None] - arc[None, :])/6.5)**2) * ds[None, :]
    weights /= weights.sum(axis=1)[:, None]
    along = norm((weights @ faces.reshape(len(arc), -1)).reshape(faces.shape))
    if flat_land is not None:
        delta = grid[:,8]-grid[:,3]
        t = np.gradient((grid[:,8]+grid[:,3])*.5,arc,axis=0)
        face = norm(np.cross(delta,t))
        face *= np.where(np.sum(face*lateral,axis=1)>0.,1.,-1.)[:,None]
        land = norm(weights@face)
    for j, slot in enumerate(slots):
        # The rubber-to-metal boundaries are actual separate materials. Within a
        # single material, both adjacent strips share the same vertex normal.
        ends = []
        for k in (j, j+1):
            if k in (0, len(slots)) or slots[k-1] != slots[k]:
                n = along[:, j]
            else:
                w = widths[:, k-1] / np.maximum(widths[:, k-1] + widths[:, k], 1.e-6)
                n = norm(along[:, k-1]*(1.-w[:, None]) + along[:, k]*w[:, None])
            if flat_land is not None and 3 <= k <= 8:
                mix = flat_land[:,None]
                n = norm(n*(1.-mix) + land*mix)
            ends.append(n)
        for i in range(len(arc)-1):
            q = grid[[i,i,i+1,i+1], [j,j+1,j+1,j]]
            n = np.array([ends[0][i], ends[1][i], ends[1][i+1], ends[0][i+1]])
            uv = np.array([[arc[i], j], [arc[i], j+1], [arc[i+1], j+1], [arc[i+1], j]]) / 70.
            mesh.add(np.column_stack((q,n,uv,uv)), slot)


def make(mesh, grid, sills, carrier):
    result = previous.make(mesh, grid, sills, carrier, form_skin=formed_skin)
    result.update(style='A integral pressing with rolled sill', maxShoulderRiseCm=3.5)
    return result


if __name__ == '__main__':
    previous.prior.build(HERE, previous.HERE, make)

