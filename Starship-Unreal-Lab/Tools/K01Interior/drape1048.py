"""One displacement field for both layers, their join over the rod and both overlocked edges."""
import numpy as np

def drape(ob):
    m=ob.data
    inv=ob.matrix_world.inverted()
    points=np.array([tuple(ob.matrix_world@v.co) for v in m.vertices])
    x,y,z=points.T.copy()
    u=(y-255.925)/18.657
    def ease(t):
        t=np.clip(t,0.,1.)
        return t*t*(3.-2.*t)
    # Slightly off-square over the bar. Keep the fitted 0.2 mm clearance
    # around the actual radius. The front of the towel is on +X.
    slack=ease((89.35-z)/33)
    free=ease((67-z)/19.)
    grain=u-.052*slack+.025*np.sin(3*u)*free
    def relief(t):
        return (1.07*np.exp(-((t+.59)/.157)**2)-.64*np.exp(-((t+.31)/.176)**2)
              + .69*np.exp(-((t-.173)/.186)**2)-.51*np.exp(-((t-.505)/.155)**2)
              + .95*np.exp(-((t-.87)/.145)**2))
    shape=relief(grain)
    # Compress projected width as material is taken up by the folds.
    s=np.linspace(-1.2,1.2,401)
    slope=np.gradient(relief(s),s*18.657)
    tuck=np.cumsum((np.sqrt(1+slope*slope)-1))*18.657*(s[1]-s[0])
    draw=np.interp(grain,s,tuck)-tuck[len(tuck)//2]
    points[:,1]+=(-draw*slack**2+.21*slack-.33*free*u**3)
    points[:,0]+=slack*shape+free*(.51-.35*u+.72*u**6)
    # Rounded roll-out at the ends. Only the free hem shows the bias cut.
    points[:,2]+=slack*(.86*u+.31*shape+.62*u**4-.24)+free*(.41*np.sin(4.3*u+.8)+.63*u**8)
    tie=ease((90.3-z)/3.8)*ease((z-77.5)/9.5)
    points[:,0]+=tie*(.155*np.sin(7.9*u+.5)+.065*np.cos(14.6*u)-.038*u)
    # A slightly different lay of the rear ply, tapering out before contact.
    at_return=ease((z-80.5)/6.)*ease((90.5-z)/4.)
    points[:,1]-=at_return*.16*ease((26.7-x)/.5)
    # Distinguish the two plies by developed length, not by X (folds overlap in projection).
    # Increase the narrow return gap where opposing quads triangulate differently.
    ends=np.zeros(len(m.vertices))
    for loop in m.loops:
        ends[loop.vertex_index]=m.uv_layers.active.data[loop.index].uv.y
    facing=np.where(ends<.52,1.,-1.)
    assert set(facing[z<57])=={1.} and np.min(x[(z>85)&(z<86)&(facing==1)])>27.
    points[:,0]+=facing*.058*ease((87-z)/10.)
    from mathutils import Vector
    for vertex,p in zip(m.vertices,points):
        vertex.co=inv@Vector(p)
    m.update()
    return dict(biasCm=1.72,hemReliefCm=float(np.ptp(points[z<47.4,2])),maxTuckCm=float(np.max(abs(draw*slack**2))))

