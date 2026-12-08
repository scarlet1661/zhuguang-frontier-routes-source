"""CPU-only review geometry. Inputs are local metres; no engine or asset writes.

Sweeps translate a fixed-orientation AABB continuously through [start,end].
This is not a rotating hull sweep, physics simulation or terrain solid test.
"""
import numpy as np

def load_obj(path):
    vertices, faces = [], []
    with path.open(encoding='utf-8-sig') as stream:
        for line in stream:
            words = line.split()
            if not words: continue
            if words[0] == 'v': vertices.append([float(x) for x in words[1:4]])
            elif words[0] == 'f':
                indices = [int(x.split('/')[0]) for x in words[1:]]
                if len(indices) != 3: raise ValueError('Explicitly triangulated OBJ required')
                faces.append([i-1 if i>0 else len(vertices)+i for i in indices])
    v, f = np.asarray(vertices, float), np.asarray(faces, int)
    if not len(v) or not len(f) or not np.isfinite(v).all() or f.min()<0 or f.max()>=len(v):
        raise ValueError('Invalid OBJ geometry')
    return v, v[f]

def triangle_sweep(tri, low, high, start=(0,0,0), end=(0,0,0)):
    """Exact translation SAT, including touches and initial overlap.

    Returns triangle indices and their entry/exit times in [0,1]. Uses all
    13 separating axes and one common overlap time, not sampled positions.
    """
    low, high, start, end = [np.asarray(p,float) for p in (low,high,start,end)]
    half, center = (high-low)/2, (high+low)/2 + start
    delta = end-start
    broad_low, broad_high = low+np.minimum(start,end), high+np.maximum(start,end)
    ids = np.where(np.all(tri.max(1)>=broad_low-1e-8,1)&np.all(tri.min(1)<=broad_high+1e-8,1))[0]
    v = tri[ids]-center
    if not len(v): return ids, np.zeros(0), np.zeros(0)
    e = np.stack([v[:,1]-v[:,0],v[:,2]-v[:,1],v[:,0]-v[:,2]],1)
    axes = [np.broadcast_to(a,(len(v),3)) for a in np.eye(3)]
    axes += [np.cross(e[:,0],e[:,1])]
    axes += [np.cross(e[:,k],a) for k in range(3) for a in np.eye(3)]
    enter, leave = np.zeros(len(v)), np.ones(len(v))
    valid = np.ones(len(v),bool)
    for axis in axes:
        norm = np.linalg.norm(axis,axis=1)
        axis = axis / np.maximum(norm,1e-30)[:,None]
        projection = np.einsum('nvc,nc->nv',v,axis)
        radius, speed = np.abs(axis)@half, axis@delta
        lo, hi = projection.min(1)-radius, projection.max(1)+radius
        moving = np.abs(speed)>1e-12
        valid &= moving | ((lo<=1e-8)&(hi>=-1e-8)) | (norm<1e-12)
        t0 = np.divide(lo,speed,out=np.zeros_like(lo),where=moving)
        t1 = np.divide(hi,speed,out=np.ones_like(hi),where=moving)
        enter=np.maximum(enter,np.where(moving,np.minimum(t0,t1),0))
        leave=np.minimum(leave,np.where(moving,np.maximum(t0,t1),1))
    valid &= enter <= leave+1e-10
    return ids[valid], enter[valid], leave[valid]

def obb_basis(row):
    x,z=np.asarray(row['axisX'],float),np.asarray(row['axisZ'],float)
    if abs(np.linalg.norm(x)-1)>1e-5 or abs(np.linalg.norm(z)-1)>1e-5 or abs(x@z)>1e-5:
        raise ValueError('Invalid OBB basis: '+row['name'])
    x,z=x/np.linalg.norm(x),z/np.linalg.norm(z)
    half=np.asarray(row['half'],float)
    if not np.isfinite(half).all() or not np.all(half>0): raise ValueError('Invalid OBB extent')
    return np.array([x,np.cross(z,x),z]),half

def obb_sweep(row,low,high,start=(0,0,0),end=(0,0,0)):
    basis,bhalf=obb_basis(row)
    low,high,start,end=[np.asarray(p,float) for p in (low,high,start,end)]
    half=(high-low)/2; displacement=np.asarray(row['centre'])-(high+low)/2-start
    delta=end-start; enter,leave=0.,1.
    axes=list(np.eye(3))+list(basis)+[np.cross(a,b) for a in np.eye(3) for b in basis]
    for axis in axes:
        norm=np.linalg.norm(axis)
        if norm<1e-12:continue
        axis=axis/norm
        radius=np.abs(axis)@half+np.abs(basis@axis)@bhalf
        projection=displacement@axis;speed=delta@axis
        if abs(speed)<1e-12:
            if abs(projection)>radius+1e-8:return None
        else:
            t0,t1=(projection-radius)/speed,(projection+radius)/speed
            enter=max(enter,min(t0,t1));leave=min(leave,max(t0,t1))
            if enter>leave+1e-10:return None
    return (enter,leave)

def uncovered_vertices(vertices,proxies):
    """Diagnostic only; not proof of face coverage or correct collision volume."""
    covered=np.zeros(len(vertices),bool)
    for row in proxies:
        basis,half=obb_basis(row)
        local=(vertices-np.asarray(row['centre']))@basis.T
        covered|=np.all(np.abs(local)<=half+1e-6,axis=1)
    return np.where(~covered)[0]

def controls():
    probe=np.array([[[-2,-2,0],[2,-2,0],[0,2,0]],[[.9,2,0],[2,.9,0],[2,2,0]],[[3,3,3],[4,3,3],[3,4,3]]],float)
    assert list(triangle_sweep(probe,[-1]*3,[1]*3)[0])==[0]
    # Both discrete endpoints miss; continuous travel detects the thin barrier.
    barrier=np.array([[[5,-2,-2],[5,2,-2],[5,0,2]]],float)
    assert not len(triangle_sweep(barrier,[-1]*3,[1]*3)[0])
    assert not len(triangle_sweep(barrier,[-1]*3,[1]*3,[10,0,0],[10,0,0])[0])
    ids,a,b=triangle_sweep(barrier,[-1]*3,[1]*3,[0,0,0],[10,0,0])
    assert list(ids)==[0] and abs(a[0]-.4)<1e-10 and abs(b[0]-.6)<1e-10
    back=triangle_sweep(barrier,[-1]*3,[1]*3,[10,0,0],[0,0,0])
    assert abs(back[1][0]-(1-b[0]))<1e-10
    unit=dict(name='control',centre=[0,0,0],half=[2,2,2],axisX=[1,0,0],axisZ=[0,0,1])
    assert obb_sweep(unit,[-1]*3,[1]*3)==(0.,1.) # solid containment
    q=2**-.5;rot=dict(unit,centre=[2,2,0],half=[2,.1,.1],axisX=[q,-q,0])
    assert obb_sweep(rot,[-1]*3,[1]*3) is None
    assert obb_sweep(dict(rot,centre=[0,0,0]),[-1]*3,[1]*3) is not None
    times=obb_sweep(dict(unit,centre=[5,0,0],half=[.01,2,2]),[-1]*3,[1]*3,[0,0,0],[10,0,0])
    assert abs(times[0]-.399)<1e-10 and abs(times[1]-.601)<1e-10
    # A face can miss a diagonal moving box although its swept AABB overlaps.
    off=np.array([[[0,8,-1],[0,9,-1],[0,8,1]]],float)
    assert not len(triangle_sweep(off,[-.1]*3,[.1]*3,[0,0,0],[10,10,0])[0])
    return ['triangle crossing with all vertices outside','overlapping AABBs with separated triangle',
            'thin obstacle between endpoint positions','reverse path interval symmetry',
            'solid containment','rotated OBB separation','continuous thin OBB collision',
            'diagonal translation false-positive rejection']
