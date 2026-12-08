"""Fit bounded centimetre-scale cloth folds, using the fixed B view as a sculpt guide.

The concept supplies fold locations. Only a signed height field goes into the
mesh; its pixels, painted highlights and shadows are never used as a texture.
"""
from hashlib import sha256
import json
from pathlib import Path
import sys

import bpy
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
import pillow_b as pillow

FIRST = pillow.OUT
OUT = FIRST.parent/"pillow-b-fit"


def luminance(path):
    image = bpy.data.images.load(str(path),check_existing=False)
    w,h = image.size
    rgba = np.empty(w*h*4,dtype=np.float32)
    image.pixels.foreach_get(rgba)
    rgb = np.clip(rgba.reshape(h,w,4)[::-1,:,:3],0,1)
    srgb = np.where(rgb<=.0031308,12.92*rgb,1.055*np.power(rgb,1/2.4)-.055)
    result = srgb @ np.array([.2126,.7152,.0722])*255
    bpy.data.images.remove(image)
    return result


def sample(values,x,y):
    h,w = values.shape[:2]
    x,y = np.clip(x,0,w-1.001),np.clip(y,0,h-1.001)
    i,j = np.floor(x).astype(int),np.floor(y).astype(int)
    tx,ty = x-i,y-j
    if values.ndim==3:
        tx,ty = tx[:,:,None],ty[:,:,None]
    return ((1-tx)*(1-ty)*values[j,i]+tx*(1-ty)*values[j,i+1]+
            (1-tx)*ty*values[j+1,i]+tx*ty*values[j+1,i+1])


def soften(field,sigma):
    half = max(1,int(np.ceil(3*sigma)))
    kernel = np.exp(-.5*(np.arange(-half,half+1)/sigma)**2)
    kernel /= sum(kernel)
    def convolve(line):
        return np.convolve(np.pad(line,half,mode="reflect"),kernel,mode="valid")
    return np.apply_along_axis(convolve,0,np.apply_along_axis(convolve,1,field))


def smooth(t):
    t=np.clip(t,0,1)
    return t*t*(3-2*t)


def project(points):
    pitch,yaw = np.deg2rad((-25.252266,-106.776514))
    forward = np.array((np.cos(pitch)*np.cos(yaw),np.cos(pitch)*np.sin(yaw),np.sin(pitch)))
    right = np.array((-np.sin(yaw),np.cos(yaw),0.))
    up = np.cross(forward,right)
    d = points-np.array((215.,-99.,150.))
    factor = (960/np.tan(np.deg2rad(76/2)))/(d@forward)
    return 960+factor*(d@right),540-factor*(d@up)


def gradient(z,dx,dy):
    x,y = np.zeros_like(z),np.zeros_like(z)
    x[:,:-1] = np.diff(z,axis=1)/dx
    y[:-1] = np.diff(z,axis=0)/dy
    return x,y


def adjoint(x,y,dx,dy):
    value = np.zeros_like(x)
    value[:,:-1] -= x[:,:-1]/dx
    value[:,1:] += x[:,:-1]/dx
    value[:-1] -= y[:-1]/dy
    value[1:] += y[:-1]/dy
    return value


def fold_field():
    geometry = json.loads((FIRST/"geometry.json").read_bytes())
    blend = FIRST/"K01-Bunk-Pillow-B.blend"
    assert sha256(blend.read_bytes()).hexdigest()==geometry["blendSha256"]
    bpy.ops.wm.open_mainfile(filepath=str(blend))
    first = np.array([v.co[:] for v in bpy.data.objects[pillow.bed.PILLOW].data.vertices[:83*57]])
    first = first.reshape(83,57,3)*pillow.bed.MIRROR
    us,vs = np.linspace(-1,1,77),np.linspace(-1,1,119)
    u,v = np.meshgrid(us,vs)
    xyz = sample(first,(u+1)*28,(v+1)*41)
    proof = FIRST/"shipping/1080/blanket-fold.png"
    concept = FIRST.parents[1]/"pillow-options-r1/B-slept-in.png"
    captures = json.loads((proof.parent/"captures.json").read_bytes())
    assert sha256(proof.read_bytes()).hexdigest()==captures["images"][proof.name]
    real,guide = luminance(proof),luminance(concept)
    px,py = project(xyz)
    observed = sample(real,px,py)
    target_xyz = xyz.copy()
    target_xyz[:,:,0] += .72
    target_xyz[:,:,1] = -240.1+.95*(xyz[:,:,1]+240.1)
    qx,qy = project(target_xyz)
    wanted = sample(guide,(qx-220)*guide.shape[1]/896,(qy-262)*guide.shape[0]/504)
    du,dv = np.gradient(xyz,axis=1),np.gradient(xyz,axis=0)
    n = np.cross(du,dv)
    n /= np.linalg.norm(n,axis=2,keepdims=True)
    view = np.array([215.,-99.,150.])-xyz
    view /= np.linalg.norm(view,axis=2,keepdims=True)
    visible = (n*view).sum(axis=2)
    interior = (abs(u)<.86)&(abs(v)<.86)&(visible>.40)
    design = np.concatenate((np.ones((*u.shape,1)),n),axis=2)
    samples = design[interior]
    values = observed[interior]
    weights = np.ones_like(values)
    for _ in range(4):
        coeff = np.linalg.lstsq(samples*weights[:,None],values*weights,rcond=None)[0]
        weights = np.minimum(1.,5./np.maximum(.001,abs(values-samples@coeff)))
    correlation = float(np.corrcoef(values,samples@coeff)[0,1])
    assert correlation>.55,("light response from first photographic pass",correlation)
    light = coeff[1:]
    dot = n@light
    a = n[:,:,2]*(-light[0]+dot*n[:,:,0])
    b = n[:,:,2]*(-light[1]+dot*n[:,:,1])
    dx,dy = 48.9/(len(us)-1),83.8/(len(vs)-1)
    edge = np.minimum((1-abs(u))*24.45,(1-abs(v))*41.9)
    valid = smooth((visible-.13)/.30)*smooth((edge-.45)/2.)
    delta = wanted-observed
    # Ignore overall colour/exposure and millimetre yarn. Transfer broad and
    # medium fold slopes only, weighted by actual visibility from the chosen eye.
    fine = soften(delta*valid,.9)/np.maximum(.05,soften(valid,.9))
    broad = soften(delta*valid,12.)/np.maximum(.05,soften(valid,12.))
    wanted_slope = np.clip(fine-broad,-25.,25.)
    weight = valid**2

    def system(z):
        gx,gy = gradient(z,dx,dy)
        value = weight*(a*gx+b*gy)
        return adjoint(a*value+12*gx,b*value+12*gy,dx,dy)+(2.8+22*(1-valid))*z

    rhs = adjoint(a*weight*wanted_slope,b*weight*wanted_slope,dx,dy)
    height = np.zeros_like(rhs)
    residual,direction = rhs.copy(),rhs.copy()
    norm = np.sum(residual**2)
    for _ in range(210):
        value = system(direction)
        step = norm/max(1.e-16,np.sum(direction*value))
        height += step*direction
        residual -= step*value
        next_norm = np.sum(residual**2)
        if next_norm<1.e-6:
            break
        direction = residual+(next_norm/norm)*direction
        norm = next_norm
    limit = smooth(edge/3.2)
    sculpt = 3.2*np.tanh(1.45*height/3.2)*limit
    # Short edge now has a fuller rolled underside inside its seam and a
    # shallower wall-side crown, matching the selected outline.
    sculpt += limit*(1.05*np.exp(-((v-.76)/.23)**2)*(1-.30*u*u)
                     -.76*np.exp(-((v+.54)/.37)**2-.85*u*u))
    return dict(height=sculpt,record=dict(sourceConceptSha256=sha256(concept.read_bytes()).hexdigest(),
        firstShippingSha256=captures["images"][proof.name],fitCorrelation=round(correlation,4),
        minCorrectionCm=round(float(sculpt.min()),3),maxCorrectionCm=round(float(sculpt.max()),3),
        chart=[len(us),len(vs)]))


if __name__=="__main__":
    result = fold_field()
    print("B cloth guide",result["record"],flush=True)
    pillow.main(fit=result,output=OUT)
