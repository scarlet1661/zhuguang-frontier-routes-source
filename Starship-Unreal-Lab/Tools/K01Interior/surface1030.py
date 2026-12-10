import numpy as np,json,sys
from pathlib import Path
def transforms(item):
    t=item['shipRelativeTransform']
    p,y,r=np.radians(t['rotationDeg'])
    a,b,c=np.cos([p,y,r]);d,e,f=np.sin([p,y,r])
    axes=np.array(((a*b,a*e,d),(f*d*b-c*e,f*d*e+c*b,-f*a),(-c*d*b-f*e,-c*d*e+f*b,c*a)))
    return np.array(item['lod0VerticesLocalCm']).reshape(-1,3)*t['scale3D']@axes+t['locationCm']
def load_meshes(root):
    out={}
    for job in ['mesh','table']:
        data=json.loads((root/(job+'-M02R2-H02R1')/'geometry.json').read_bytes())
        for item in data['items']:
            if not item.get('visible') or not item.get('lod0Indices'):continue
            v=transforms(item);ix=np.array(item['lod0Indices']).reshape(-1,3)
            lo,hi=np.array(item['shipBoundsCm'])
            assert ix.min()>=0 and ix.max()<len(v) and np.all(v>=lo-.025) and np.all(v<=hi+.025),item['queryId']
            out[item['queryId']]=(v,ix)
    return out
def scan(data,x,z,sign,axis=1):
    hits=[]
    for name,(v,ix) in data.items():
        if x<v[:,0].min() or x>v[:,0].max() or z<v[:,3-axis].min() or z>v[:,3-axis].max():continue
        arr=v[ix]; a,b,c=arr[:,0],arr[:,1]-arr[:,0],arr[:,2]-arr[:,0];u=x-a[:,0];w=z-a[:,3-axis]
        i=3-axis
        den=b[:,0]*c[:,i]-c[:,0]*b[:,i]
        den[abs(den)<1.e-9]=float('nan')
        l=(u*c[:,i]-w*c[:,0])/den;m=(w*b[:,0]-u*b[:,i])/den
        q=(a[:,axis]+l*b[:,axis]+m*c[:,axis])*sign
        h=q[(l>=-1e-6)&(m>=-1e-6)&(l+m<=1.000001)&(q>0)]
        if len(h):hits.append((float(h.min()),name))
    if not hits:return '-'
    q,n=min(hits);return n[-4:]+'='+str(round(q*sign,2))
