"""Targeted native surface distances for the two rear seat supports at rest. Units are cm."""
import numpy as np

from geometry import OUT, PART, REPORT, label_triangles, native_function, polygon_memberships, read, triangles, write


def witness(p, q):
    """Nearest pair for the single witness triangle pair returned by the native distance query."""
    pairs = []
    def endpoints(a, b, swapped):
        def add(x,y):
            pairs.append((y,x) if swapped else (x,y))
        edges = b[[1,2,0]] - b
        normal = np.cross(edges[0], b[2]-b[0]); norm2 = normal@normal
        for x in a:
            for base,d in zip(b,edges):
                if d@d:
                    add(x,base+d*np.clip((x-base)@d/(d@d),0,1))
            if norm2:
                y = x-normal*((x-b[0])@normal/norm2)
                if np.min(np.cross(edges,y-b)@normal)>=-1e-8:
                    add(x,y)
        for origin,d in zip(a,a[[1,2,0]]-a):
            if abs(d@normal)>1e-10:
                t=((b[0]-origin)@normal)/(d@normal)
                h=origin+t*d
                if -.00000001<=t<=1.00000001 and np.min(np.cross(edges,h-b)@normal)>=-1e-8:
                    add(h,h)
            for base,e in zip(b,edges):
                u,_,rank,_=np.linalg.lstsq(np.column_stack([d,-e]),base-origin,rcond=None)
                if rank==2 and np.all((0<=u)&(u<=1)):
                    add(origin+u[0]*d,base+u[1]*e)
    endpoints(p,q,False); endpoints(q,p,True)
    return min(pairs,key=lambda pair:np.linalg.norm(pair[0]-pair[1]))


def run():
    original,=read(OUT/'native-delta.json').values()
    tri=triangles(original); labels=label_triangles(tri,polygon_memberships({PART:lambda label:True})[PART])
    assert labels.all() and len(tri)==1598
    groups={'neck':('neck_plate',),'backShell':('back_shell_rnd','back_shell_edge'),
            'headShell':('headrest_shell_rnd','headrest_shell_edge'),'spine':('spine',),
            'turntable':('swivel_disc_rnd',)}
    index={name:np.flatnonzero(np.isin(labels,members)) for name,members in groups.items()}
    native_distance=native_function()
    def closest(a,b):
        distance,i,j=native_distance(tri[a],tri[b]); x,y=witness(tri[a[i]],tri[b[j]])
        assert abs(np.linalg.norm(x-y)-distance)<.000001
        return dict(cm=distance,fromFace=str(labels[a[i]]),toFace=str(labels[b[j]]),fromUECm=x.round(5).tolist(),toUECm=y.round(5).tolist())
    results={a+'To'+b[0].upper()+b[1:]:closest(index[a],index[b]) for a,b in (
        ('neck','backShell'),('neck','headShell'),('spine','backShell'),('spine','turntable'))}
    results['neckToAnyOtherSeatGeometry']=closest(index['neck'],np.flatnonzero(labels!='neck_plate'))
    write(REPORT/'neck-plate-connections.json',dict(source='complete reopened B7 native triangle groups; surface-to-surface, t0 ship cm',counts={k:len(v) for k,v in index.items()},results=results))
    print(results)


if __name__=='__main__':run()
