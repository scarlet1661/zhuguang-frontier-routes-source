"""Fair the enamel above the little hatch on both nozzle cowls, retaining its rolled edges."""
from pathlib import Path
import json
import sys
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from scene import assembly,site,BASE,prior,OUT,clayray
from sections import BODY
from K01CowlBlend874.model.build import smooth

STEP=4.
XS=np.arange(-1212.,-676.,STEP)
YS=np.arange(292.,664.,STEP)

def roof(tree,side,x,y):
    p,n,i,_=tree.ray_cast((x,side*y,490.),(0,0,-1))
    return (p.z,n,i) if p else (np.nan,None,None)

class Crown:
    def __init__(self,tree,labels,side):
        self.side=side
        self.tree=tree
        height=np.zeros((len(XS),len(YS)))
        skin=np.zeros(height.shape,bool)
        for i,x in enumerate(XS):
            for j,y in enumerate(YS):
                h,n,idx=roof(tree,side,x,y)
                if idx is None:continue
                height[i,j]=h
                skin[i,j]=(labels[idx][:2]==(BODY,'K01_Ivory') and abs(n.z)>.15)
        # Never bridge the hatch, a return lip, or a different sheet. Distance
        # from those features feathers the correction inside the enamel.
        for axis in (0,1):
            jump=np.abs(np.diff(height,axis=axis))>18.
            jumps=np.zeros_like(skin)
            if axis==0:
                jumps[:-1]|=jump;jumps[1:]|=jump
            else:
                jumps[:,:-1]|=jump;jumps[:,1:]|=jump
            skin &= ~jumps
        valid=skin.copy()
        valid[[0,-1],:]=False;valid[:,[0,-1]]=False
        dist=np.zeros(height.shape)
        for _ in range(9):
            dist+=valid*STEP
            p=np.pad(valid,1)
            valid=np.logical_and.reduce([p[a:a+len(XS),b:b+len(YS)] for a,b in [(0,1),(1,0),(1,1),(1,2),(2,1)]])
        weight=smooth((dist-1.5)/13.)
        x,y=np.meshgrid(XS,YS,indexing='ij');v=y-height
        weight*=smooth((x+1185.)/25.)*smooth((-720.-x)/28.)*smooth((v+45.)/22.)*smooth((351.-v)/30.)
        # Project the approved near-side footprint onto the mirrored sheet.
        # The rear edge, louver mouth and hatch seat are outside this footprint.
        origin,_=clayray(0,0)
        horizontal=clayray(1,0)[0]-origin;vertical=clayray(0,1)[0]-origin
        p=np.stack((x,y,height),-1)-origin
        px=p@horizontal/(horizontal@horizontal);py=p@vertical/(vertical@vertical)
        # Width and height refer to the original 800-pixel clay view.
        # Signed distance to the union of a gently tapered band in screen space.
        top=np.interp(px,[-100,380,615,690],[-12,-18,21,78])
        bottom=np.interp(px,[-100,55,189,254,351,464,585,690],[168,199,202,167,178,202,196,97])
        weight*=smooth(np.minimum.reduce([py-top,bottom-py,px+100,690-px])/16.)
        # Lock the entire band accepted in MAIN875, including its boundary.
        outside=np.maximum.reduce([-1021.8-x,x+934.3,219.3-v,np.zeros_like(x)])
        weight*=smooth(outside/19.)
        # At each valid station fit one curved sheet to the surrounding skin.
        # Quadratic terms keep its overall arch while averaging individual facets.
        rx,rv=22,18
        di,dj=np.mgrid[-rx:rx+1,-rv:rv+1]
        u,t=di/8.,dj/6.
        phi=np.stack([np.ones_like(u),u,t,u*u,u*t,t*t],axis=-1)
        kernel=np.exp(-.5*(u*u+t*t))
        self.field=np.zeros((*height.shape,4))
        self.field[:,:,3]=weight
        for i,j in zip(*np.where(dist>0)):
            ii=slice(max(0,i-rx),min(len(XS),i+rx+1));jj=slice(max(0,j-rv),min(len(YS),j+rv+1))
            pi=slice(ii.start-i+rx,ii.stop-i+rx);pj=slice(jj.start-j+rv,jj.stop-j+rv)
            ok=skin[ii,jj]
            design=phi[pi,pj][ok];w=kernel[pi,pj][ok]
            z=height[ii,jj][ok]-height[i,j]
            weighted=design.T*w
            co=np.linalg.solve(weighted@design+np.eye(6)*1e-7,weighted@z)
            # Suppress the influence of rolled-under or raised portions beyond the sheet.
            resid=np.abs(z-design@co)
            weighted*=np.minimum(1.,2.4/np.maximum(resid,.01))**2
            co=np.linalg.solve(weighted@design+np.eye(6)*1e-7,weighted@z)
            self.field[i,j,:3]=[height[i,j]+co[0],co[1]/(8*STEP),co[2]/(6*STEP)]
        # Extend the fitted height into feather cells for interpolation only.
        filled=dist>0
        for _ in range(2):
            a=np.pad(self.field[:,:,:3],((1,1),(1,1),(0,0)));m=np.pad(filled,1)
            total=np.zeros_like(self.field[:,:,:3]);count=np.zeros_like(dist)
            for di,dj in [(0,1),(1,2),(2,1),(1,0)]:
                near=m[di:di+len(XS),dj:dj+len(YS)]
                count+=near;total+=near[:,:,None]*a[di:di+len(XS),dj:dj+len(YS)]
            use=(~filled)&(count>0)
            self.field[use,:3]=total[use]/count[use,None];filled|=use

    def sample(self,x,v):
        u=np.clip((x-XS[0])/STEP,0,len(XS)-1.00001);t=np.clip((v-YS[0])/STEP,0,len(YS)-1.00001)
        i=u.astype(int);j=t.astype(int);u=(u-i)[:,None];t=(t-j)[:,None];f=self.field
        return (1-u)*((1-t)*f[i,j]+t*f[i,j+1])+u*((1-t)*f[i+1,j]+t*f[i+1,j+1])

    def shape(self,mesh,spec):
        fs=np.asarray(mesh.faces);slots=np.asarray(mesh.slots);side=self.side
        x=fs[:,:,0];y=side*fs[:,:,1]
        select=((slots==list(spec['slotAssets']).index('K01_Ivory'))&(x.max(1)>XS[0])&(x.min(1)<XS[-1])&
                (y.max(1)>YS[0])&(y.min(1)<YS[-1])&(fs[:,:,2].max(1)>241))
        work=fs[select]
        points=work.reshape(-1,10).copy()
        x=points[:,0];v=side*points[:,1];h=points[:,2]
        target,dx,dv,w=self.sample(x,v).T
        # Source can contain parallel skins. Preserve the depth of each skin.
        hits={}
        for i in np.flatnonzero(w>.00001):
            key=(round(float(x[i]),4),round(float(v[i]),4))
            if key not in hits:hits[key]=roof(self.tree,side,*key)[0]
        reference=h.copy()
        for i in np.flatnonzero(w>.00001):
            reference[i]=hits[round(float(x[i]),4),round(float(v[i]),4)]
        w*=smooth((5.0-np.nan_to_num(np.abs(reference-h),nan=50.))/4.5)
        # Limit the correction to a shallow fairing even next to the deep lip.
        # The shallow geometric adjustment is confined to the two dimple centres.
        # Further up, the crown just covers a second sheet, so fair the normals there.
        lateral=v-h
        reach=np.maximum(1.-((x+1022.)/48.)**2-((lateral-191.)/46.)**2,
                         1.-((x+844.)/30.)**2-((lateral-305.)/29.)**2)
        correction=np.where(w>0,w*smooth(reach)*1.05*np.tanh((target-reference)/1.05),0.)
        points[:,2]+=correction
        axis=prior.unit(np.column_stack((-dx,-side*dv,np.ones_like(dx))))
        normal=prior.unit(points[:,3:6])
        blend=w*smooth((np.sum(axis*normal,axis=1)-.1)/.38)
        points[:,3:6]=prior.unit(normal+blend[:,None]*(axis-normal))
        new=points.reshape(-1,3,10)
        fs[select]=new
        out=prior.io.Surface()
        out.faces=list(fs);out.slots=list(slots)
        return out,{'originalTriangles':len(fs),'adjustedPositionCorners':int((abs(correction)>.001).sum()),
                    'peakTravelCm':round(float(np.max(np.abs(correction))),3)}

def main():
    parts,piv=assembly()
    tree,labels=site.make_tree(parts,piv)
    mesh,spec,uv=prior.load(BASE,BODY)
    result={}
    for side in (1,-1):
        mesh,result[str(side)]=Crown(tree,labels,side).shape(mesh,spec)
    prior.io.HERE=HERE;prior.io.ASSET=spec['asset'].split('/Meshes/')[0];prior.io.ORIGINS[BODY]=np.array(spec['pivotCm'])
    entry=prior.io.register(BODY,mesh,spec['slotAssets'],uv,spec['sha256'],dict(sourcePivotCm=spec['pivotCm']))
    (HERE/'manifest.json').write_text(json.dumps({'parts':{BODY:entry}},indent=2))
    OUT.mkdir(exist_ok=True,parents=True)
    (OUT/'workset.json').write_text(json.dumps(result,indent=2))
    print(result)
if __name__=='__main__':main()
