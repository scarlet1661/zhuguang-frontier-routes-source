"""Inflate the upper fabric without lifting the support face. Ship centimetres."""
import math
from math import exp,sin,cos

def ease_hem(o):
    """Unfold the two pinched triangles of the turned-under corner, not the piping."""
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    m=o.data
    m.calc_loop_triangles()
    tri=[tuple(f.vertices) for f in m.loop_triangles]
    def check():
        t=BVHTree.FromPolygons([v.co for v in m.vertices],tri,all_triangles=True)
        return [(i,j) for i,j in t.overlap(t) if i<j and not set(tri[i]).intersection(tri[j])]
    hits=check()
    patch={v for i,j in hits for v in tri[i]+tri[j]}
    assert patch and all((m.vertices[v].co-Vector((110.36,200.08,86.))).length<1.21 for v in patch)
    # Average only the affected fold, keeping edge connectivity and both UV islands.
    ring={i:set() for i in patch}
    for edge in m.edges:
        i,j=edge.vertices
        if i in patch:ring[i].add(j)
        if j in patch:ring[j].add(i)
    for step in range(9):
        nextpos={i:m.vertices[i].co.lerp(sum((m.vertices[j].co for j in adj),Vector())/len(adj),.27) for i,adj in ring.items()}
        for i,v in nextpos.items():m.vertices[i].co=v
        m.update()
        if not check():return
    raise ValueError('Pillow seam still crosses')

def settle(obj,row,unfold=False):
    is_pillow='pillow' in obj.name
    if not is_pillow and 'duvet' not in obj.name:return
    def ramp(t):
        t=max(0,min(1,t))
        return t*t*(3-2*t)
    def peak(v,w):return exp(-(v/w)**2)
    for vert in obj.data.vertices:
        x,y,z=vert.co
        if is_pillow:
            # One continuous deformation field carries both faces of the case
            # and the short visible end of the insert. Preserve the opening.
            u=(x-133.7)/26.8
            v=(y-240)/40.9
            top=ramp((z-81.3)/7.5)
            body=exp(-.54*u**4-.41*v**4)
            tuck=.39*peak(x-131-.18*(y-241),10)*peak(y-240,17)
            dart=.33*peak(x-115-.32*(y-206),1.6)*peak(y-206,9)
            dart+=.26*peak(x-147+.36*(y-272),1.35)*peak(y-272,12)
            rise=(3.6*body+.32*sin(.18*x+.072*y)-tuck-dart)*top
            vert.co.z+=rise
        else:
            # Lift the loft across the crown, taper into the stitched binding.
            # The outside lip keeps its gravity-simulated fall.
            u=x-166.0
            v=y-181.0
            span=ramp(u/8)*ramp((333-x)/16)*ramp(v/8)*ramp((293-y)/10)
            body=ramp((z-80.73)/2.0)*span
            long=.52+.43*sin(.10*u+.045*v)+.16*cos(.19*v-.041*u)
            high=1.43*peak(u-55-.37*v,9)*peak(v-32,29)
            valley=.53*peak(u-63-.37*v,3.6)*peak(v-30,28)
            high+=1.05*peak(u-119+.28*(v-36),6.8)*peak(v-36,37)
            high+=.77*peak(v-85-.105*u,4.6)*peak(u-45,51)
            high+=1.10*peak(u-14-.17*v,5.3)*peak(v-42,38)
            vert.co.z+=body*(.59+long+high-valley)
    obj.data.update()
    if unfold and obj.name.endswith("pillowcase"):ease_hem(obj)
    co=[v.co for v in obj.data.vertices]
    row['boundsMin']=[round(min(v[i]*s for v in co),5) for i,s in enumerate((1,-1,1))]
    row['boundsMax']=[round(max(v[i]*s for v in co),5) for i,s in enumerate((1,-1,1))]

