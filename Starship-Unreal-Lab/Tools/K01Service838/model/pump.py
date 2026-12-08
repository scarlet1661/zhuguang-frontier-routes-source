"""Zone 05. Form the coolant elbow, its end fittings and the cast pump case."""
import numpy as np


CAST = 'K01_CastSlate'
STEEL = 'K01_TrimSteel'
SEAL = 'K01_Plenum'
OCHRE = 'K01_SafetyOchre'


def unit(vectors):
    return vectors / np.linalg.norm(vectors, axis=-1, keepdims=True)


def coolant_pipe(form):
    # There is just one skin through both union nuts. Each fitting takes over
    # the outer profile of the pipe, including the two rounded sleeve shoulders.
    stations = []

    def add(x, v, depth, radius, material):
        stations.append((form.place(x, v, depth), radius, material))

    depth = -19.0
    x0 = -875.0
    bend_radius = 44.0
    bend_z = 90.0
    outer_radius = 22.5
    for v, radius, mat in [
        (22, 20.8, CAST), (27, 21.8, CAST), (47, 21.8, CAST),
        (51, 22.2, CAST), (53.5, 24.0, STEEL), (55, 24.5, STEEL),
        (58.2, 24.5, STEEL), (59.6, 23.6, STEEL), (60.4, 23.4, SEAL),
        (61.3, 24.4, OCHRE), (67.5, 24.4, OCHRE), (69, 23.4, OCHRE),
        (70, 23.4, SEAL), (71, 24.2, STEEL), (75.8, 24.2, STEEL),
        (77, 23.7, STEEL), (79.5, outer_radius, CAST), (85, outer_radius, CAST),
    ]:
        add(x0, v, depth, radius, mat)

    for angle in np.linspace(0, np.pi / 2, 15):
        x = x0 + bend_radius * (1 - np.cos(angle))
        v = bend_z + bend_radius * np.sin(angle)
        add(x, v, depth, outer_radius, CAST)

    top_z = bend_z + bend_radius
    for x, radius, mat in [
        (-825.0, 22.5, CAST), (-823, 23.2, STEEL), (-821, 24.7, STEEL),
        (-817, 24.7, STEEL), (-815.8, 23.8, STEEL), (-815, 23.8, SEAL),
        (-813.8, 24.6, OCHRE), (-808.7, 24.6, OCHRE), (-807.2, 23.8, OCHRE),
        (-806.1, 23.8, SEAL), (-804.8, 25, STEEL), (-800, 25, STEEL),
        (-798, 24.4, STEEL), (-795, 23.2, CAST),
    ]:
        add(x, top_z, depth, radius, mat)

    # The second elbow disappears perpendicular to the rear plenum at d=-58.
    # The takeoff follows the upstream run and the terminal tube has no open end.
    path = np.array([[-795., depth], [-776., depth], [-770., -33.], [-770., -48.]])
    for t in np.linspace(0, 1, 11)[1:]:
        x, d = ((1-t)**3 * path[0] + 3*t*(1-t)**2 * path[1]
                + 3*t*t*(1-t) * path[2] + t**3 * path[3])
        add(x, top_z, d, 23.2 - t, CAST)
    add(-770, top_z, -62, 22.2, CAST)

    points = np.array([p for p, _, _ in stations])
    axes = unit(np.diff(points, axis=0))
    tangents = np.vstack((axes[0], unit(axes[:-1] + axes[1:]), axes[-1]))
    angles = np.arange(28) * (2 * np.pi / 28)
    normal = np.array([1., 0., 0.])
    rings = []
    for (point, radius, _), axis in zip(stations, tangents):
        normal = unit(normal - np.dot(normal, axis) * axis)
        binormal = np.cross(axis, normal) * form.sign
        radial = np.cos(angles)[:, None]*normal + np.sin(angles)[:, None]*binormal
        rings.append(point + radial * radius)
    rings = np.asarray(rings)
    along = unit(np.diff(rings, axis=0))
    along = np.concatenate((along[:1], unit(along[:-1] + along[1:]), along[-1:]))
    around = np.roll(rings, -1, axis=1) - np.roll(rings, 1, axis=1)
    outward = unit(np.cross(around, along)) * form.sign
    form.tag = '05 continuous coolant elbow and two swaged unions'
    for k, (_, _, mat) in enumerate(stations[1:]):
        for i in range(len(angles)):
            j = (i + 1) % len(angles)
            idx = ([k,k,k+1,k+1], [i,j,j,i])
            normals = outward[idx]
            form.facet(rings[idx], mat, normals.mean(0), normals)
    form.facet(rings[0], CAST, -tangents[0])
    form.facet(rings[-1], CAST, tangents[-1])


def pump_case(form):
    # All dimensions are expressed on the inclined equipment-bay front plane.
    # The rear flange meets the plenum. At the front the crown pitches downward
    # to make the pressure case's top visible from the boarding camera.
    form.tag = '05 cast pump housing, pitched crown and machined cover'

    def ring(left, right, bottom, top, radius, depth):
        p = []
        for cx, cz, angle in [(right-radius,top-radius,0), (left+radius,top-radius,90),
                              (left+radius,bottom+radius,180), (right-radius,bottom+radius,270)]:
            for a in np.radians(np.linspace(angle, angle+90, 5)):
                p.append(form.place(cx + radius*np.cos(a), cz + radius*np.sin(a), depth))
        return np.asarray(p)

    # Sections give this casting depth, a rolled front rim, then a gasket and
    # a removable cover. Transition strips share boundary vertices exactly.
    sections = [
        (-844, -762, 22, 99, 7, -59, CAST), (-847,-760,20,99,8,-55,CAST),
        (-847,-760,20,96,8,-41,CAST), (-847,-760,20,88,8,-9,CAST),
        (-846.8,-760.2,20.2,87.7,7.8,-7.0,CAST), (-846,-761,21,87,7.5,-5.2,CAST),
        (-845,-762,22,86,7,-4.5,CAST), (-842,-765,25,83,5,-4.5,CAST),
        (-842,-765,25,83,5,-2.5,SEAL), (-843,-764,24,84,6,-2.2,CAST),
        (-843,-764,24,84,6,0,CAST), (-842.4,-764.6,24.6,83.4,5.4,1.0,CAST),
        (-841.4,-765.6,25.6,82.4,4.4,1.5,CAST),
    ]
    previous = None
    for left, right, lo, hi, r, d, mat in sections:
        points = ring(left,right,lo,hi,r,d)
        if previous is None:
            form.facet(points,mat,[0,-form.sign,0])
        else:
            center = (points.mean(0)+previous.mean(0))*.5
            for i in range(len(points)):
                j=(i+1)%len(points)
                quad=np.array([previous[i],previous[j],points[j],points[i]])
                hint=quad.mean(0)-center
                # Coplanar section pairs are the narrow front-facing flange.
                if d == -4.5:
                    hint=np.array([0,form.sign,0])
                form.facet(quad,mat,hint)
        previous=points
    form.facet(points,CAST,[0,form.sign,0])

    form.tag = '05 captive cover hardware and inlet foot'
    for x,v in [(-834,34),(-773,34),(-773,75),(-834,75)]:
        form.sunk_screw(x,v,2.8,1.5)
    form.box(-824,-804,50,59,2,2,1.35,2.1,CAST)
    form.box(-823,-805,52,57,1,1,2.0,2.2,OCHRE)

    # The inlet shoe carries the upright AND reaches into the left wall of
    # the crankcase. Its rear casting is bolted against the plenum floor.
    form.box(-900,-833,14,31,7,4,-59.5,1.4,CAST)
    form.box(-895,-837,12,18,3,2,-46,-1.0,SEAL)


def build_pump(form):
    coolant_pipe(form)
    pump_case(form)
