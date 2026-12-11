"""Check the rendered curtain model in ship centimetres, following the mid-surface of the editable cloth."""
from pathlib import Path
import numpy as np

def curve(arm,weight,twist,fan,fan_scale=1.):
    drop=weight*weight*(2.-weight)
    x,y=arm[:,0:1],arm[:,1:2]
    angle=np.clip(fan,-.2,.2)*(1.6*fan_scale/22.)*drop*x
    # The test uses exact circular arcs, not the shader's small-angle expansion.
    along=x*np.sinc(angle/np.pi)-y*np.sin(angle)
    across=x*.5*angle*np.sinc(angle/(2*np.pi))**2+y*np.cos(angle)
    az=np.clip(twist,-.22,.22)*drop
    return np.column_stack((along*np.cos(az)-across*np.sin(az),along*np.sin(az)+across*np.cos(az),arm[:,2]))

class SectionMeasurements:
    def __init__(self,vertices):
        source=Path(__file__).resolve().parents[3]/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-K01-interior-detail-v1/candidate-h22-cloth-load/weights/curtain-sway.npz'
        with np.load(source,allow_pickle=False) as data:
            assert np.max(abs(vertices-data['position']))<.001
        self.rest=self.middle(vertices)
        self.rows=np.flatnonzero(self.rest[:,:,2].max(1)<152.3)
        self.reference=self.distances(self.rest)
        y=self.rest[-1,:,1]
        self.ridges=np.where((y[1:-1]>y[:-2])&(y[1:-1]>y[2:]))[0]+1
        assert len(self.ridges)==5

    def middle(self,vertices):
        return vertices.reshape(2,58,177,3).mean(axis=0)

    def distances(self,points):
        rows=points[self.rows]
        return np.linalg.norm(np.diff(rows,axis=1),axis=2),np.linalg.norm(np.diff(rows,axis=0),axis=2)

    def measure(self,vertices):
        mesh=self.middle(vertices)
        weft,warp=self.distances(mesh)
        cross,long=self.reference
        return dict(hemRidgesCm=mesh[-1,self.ridges].tolist(),
                    freeWeftLengthPct=float(100*max(abs(weft.sum(1)/cross.sum(1)-1))),
                    freeWarpLengthPct=float(100*max(abs(warp.sum(0)/long.sum(0)-1))),
                    localEdgeStrainP99Pct=float(100*np.percentile(abs(np.concatenate(((weft/cross-1).ravel(),(warp/long-1).ravel()))),99)))
