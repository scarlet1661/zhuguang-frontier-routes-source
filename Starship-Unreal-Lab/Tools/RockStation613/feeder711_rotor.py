"""Split the verified feeder into two render meshes and test tooth passage at the stationary arm."""
import os
import sys
from pathlib import Path

import numpy as np
from feeder711 import family, out
from candidate_review import game, observe_stop_request
from Workflow.resource_budget import reserve

root = out/'uv/split'


def triangles_from_obj(path):
    points, groups, faces = [], [], []
    for line in path.read_text('ascii').splitlines():
        op,*args=line.split()
        if op=='g':group=args[0]
        elif op=='v':points.append(list(map(float,args)))
        elif op=='f':
            assert len(args)==3
            groups.append(group)
            faces.append([int(i)-1 for i in args])
    return np.asarray(points)[faces],np.asarray(groups)


def inside(point, tris):
    # Odd/even intersections with the actual closed surface. Coalesce shared triangle edges.
    direction=np.array([.432, .891, .139])
    e1,e2=tris[:,1]-tris[:,0],tris[:,2]-tris[:,0]
    h=np.cross(direction,e2);det=(e1*h).sum(1)
    test=abs(det)>1e-9
    v=point-tris[test,0]
    u=(v*h[test]).sum(1)/det[test]
    q=np.cross(v,e1[test])
    b=q@direction/det[test]
    t=(e2[test]*q).sum(1)/det[test]
    hits=t[(u>=0)&(b>=0)&(u+b<=1)&(t>1e-8)]
    return len(np.unique(np.round(hits,7)))%2==1


def arm_witness(tris,groups,pivot,axis):
    boom=tris[groups=='boom']-pivot
    drum=tris[groups=='drum']-pivot
    # The arm is a solid with eight corners. Walk its actual long edges toward the body centre.
    centre=boom.reshape(-1,3).mean(0)
    angles=np.arange(30)*np.pi/180
    for face in boom:
        for a,b in zip(face,np.roll(face,-1,axis=0)):
            if np.linalg.norm(b-a)<6:continue
            for t in np.linspace(.02,.98,97):
                p=.98*((1-t)*a+t*b)+.02*centre
                axial=float(p@axis);radial=p-axial*axis
                if not (2.28<np.linalg.norm(radial)<2.35 and 0<axial<1.38):continue
                if not inside(p,boom):continue
                # Inverse rotation of the point is equivalent to rotating the mesh.
                probes=axial*axis+np.cos(angles)[:,None]*radial-np.sin(angles)[:,None]*np.cross(axis,radial)
                hits=[inside(point,drum) for point in probes]
                if any(hits) and not all(hits):
                    return dict(siteMetres=(pivot+p).tolist(),radiusM=float(np.linalg.norm(radial)),axialM=axial,
                        depthInsideEndCm=float(((drum.reshape(-1,3)@axis).max()-axial)*100),
                        insideBoom=True,insideAtDegrees=hits.index(True),outsideAtDegrees=hits.index(False),
                        sampledDegrees=list(range(30)),insideRotatingMesh=hits)
    raise RuntimeError('No alternating contact witness found in the sampled tooth band')


def fit_arm(tris,groups,pivot,axis):
    arm=tris[groups=='boom']-pivot
    vertices=np.unique(arm.reshape(-1,3),axis=0)
    drum=tris[groups=='drum']-pivot
    end=float((drum.reshape(-1,3)@axis).max())
    near=vertices[(vertices@axis)<end]
    assert len(vertices)==8 and len(near)==2
    # Shorten the two existing thickness edges at the shaft end by the same fraction.
    # Each displaced corner remains on its own edge inside the original convex arm.
    width_edges=[]
    for p in near:
        edge=vertices-p
        valid=(edge@axis>1.) & (np.abs(np.linalg.norm(edge,axis=1)-1.2)<.002)
        assert valid.sum()==1
        width_edges.append(edge[valid][0])
    fraction=max((end+.05-p@axis)/(e@axis) for p,e in zip(near,width_edges))
    assert 0<fraction<1
    adjusted=arm.copy()
    for corner,edge in zip(near,width_edges):
        adjusted[np.all(arm==corner,axis=-1)]=corner+fraction*edge
    gap=(adjusted.reshape(-1,3)@axis).min()-end
    assert gap>=.05-1e-9
    hub=tris[groups=='hub']-pivot
    joint=next((s*axis for s in np.arange(end+.07,end+.35,.01)
                if inside(s*axis,adjusted) and inside(s*axis,hub)),None)
    assert joint is not None
    result=tris.copy();result[groups=='boom']=adjusted+pivot
    return result,dict(gapCm=gap*100,movedArmCorners=len(near),
        greatestCornerTravelCm=max(np.linalg.norm(e)*fraction*100 for e in width_edges),
        sharedHubArmPointM=(pivot+joint).tolist(),hubUnchanged=True)


def prepare():
    root.mkdir(exist_ok=True)
    baseline=game.read(out/'uv/input.json')
    source=Path(baseline['obj']['path']);uvfile=Path(baseline['uv0']['path'])
    assert game.digest(source)==baseline['obj']['sha256'] and game.digest(uvfile)==baseline['uv0']['sha256']
    tris,groups=triangles_from_obj(source); uv=np.array(game.read(uvfile)['uv0PerFace'])
    planfile=family/'motion-drum-spin-p0/data/unreal-drum-spin.json'
    sums=(planfile.parents[1]/'SHA256SUMS.txt').read_text('utf8')
    assert any(line.split()==[game.digest(planfile),'data/unreal-drum-spin.json'] for line in sums.splitlines())
    parameters=game.read(planfile);axis=np.array(parameters['axisUnitUe']);axis/=np.linalg.norm(axis)
    pivot=np.array(parameters['pivotUeCm'])/100
    moving=groups=='drum'
    assert np.flatnonzero(moving).tolist()==parameters['rotatingFaces']['indices']
    fitted,fit=fit_arm(tris,groups,pivot,axis)
    for name,mask,origin,geometry in [('drum',moving,pivot,tris),('fixed',~moving,np.zeros(3),tris),
                                      ('fixed-fit',~moving,np.zeros(3),fitted)]:
        dest=root/name;dest.mkdir(exist_ok=True)
        path=dest/(name+'.obj');lines=[];last=None
        for j,(group,tri) in enumerate(zip(groups[mask],geometry[mask]-origin)):
            if group!=last:lines.append('g '+group);last=group
            lines.extend('v %.8f %.8f %.8f'%tuple(v) for v in tri)
            lines.append('f %d %d %d'%(3*j+1,3*j+2,3*j+3))
        path.write_bytes(('\n'.join(lines)+'\n').encode('ascii'))
        split,order=triangles_from_obj(path)
        np.testing.assert_allclose(split+origin,geometry[mask],atol=1e-8,rtol=0)
        np.testing.assert_array_equal(order,groups[mask])
        obj=dict(path=str(path),sha256=game.digest(path))
        uvpath=dest/'uv0.json';game.write(uvpath,dict(obj=obj,uv0PerFace=uv[mask].tolist()))
        counts=[int(sum(baseline['groups'][s]==i for s in order)) for i in range(4)]
        nslots=1 if name=='drum' else 4
        assert sum(counts[:nslots])==len(split)
        game.write(dest/'input.json',dict(asset='/Game/World428/Feeder711/Split/SM_Feeder_'+name.replace('-','_'),obj=obj,
            uv0=dict(path=str(uvpath),sha256=game.digest(uvpath)),placementCm=(origin*100).tolist(),
            scale=100,groups={s:baseline['groups'][s] for s in sorted(set(order))},
            materials=baseline['materials'][:nslots],slots=baseline['slots'][:nslots],counts=counts[:nslots]))
    witness=arm_witness(tris,groups,pivot,axis)
    game.write(root/'tooth-clearance.json',dict(witness=witness,fit=fit,pivotCm=parameters['pivotUeCm'],
        axis=axis.tolist(),angularSpeed=parameters['degPerSec'],sourceSHA=game.digest(source),
        method='Closed stationary boom and rotating drum; point-in-mesh by ray parity on original triangles. A witness, not a global maximum.'))


def native():
    observe_stop_request()
    for phase in ('create','reopen'):
        for name in ('drum','fixed','fixed-fit'):
            dest=root/name
            info=game.read(dest/'input.json')
            if not (dest/(phase+'.json')).exists():
                game.guard.idle(game.host)
                with reserve('texture'):
                    game.run_tool([str(game.engine/'UnrealEditor-Cmd.exe'),game.project,'-run=pythonscript',
                        '-script='+str(Path(__file__).with_name('bin_bridge_asset.py')),*game.guard.FLAGS],
                        game.host,phase,dest,dict(os.environ,WF637_LAB=str(game.lab),WF637_PHASE=phase,
                        WF711_FEEDER='1',WF711_ATLAS='1',WF711_SPLIT=name,WAYFARER_COMMANDLET='1'))
            actual=game.read(dest/(phase+'.json'))
            assert actual['objSHA']==info['obj']['sha256'] and actual['counts']==info['counts']
            assert actual['asset']==info['asset'] and actual==game.read(dest/'create.json')


def compare():
    from PIL import Image,ImageDraw,ImageFont
    from left_face699 import first_hits,ue_basis,xyz
    report=game.read(root/'tooth-clearance.json')
    pivot=np.array(report['pivotCm'])/100;axis=np.array(report['axis'])
    old,groups=triangles_from_obj(out/'north-wall-feeder.obj')
    fixed,names=triangles_from_obj(root/'fixed-fit/fixed-fit.obj')
    assert np.array_equal(names,groups[groups!='drum'])
    new=old.copy();new[groups!='drum']=fixed
    images={}
    for height in (720,1080):
        receipt=game.read(out/f'uv/{height}/captures.json')
        photo=out/f'uv/{height}/berth-wide.png'
        assert game.digest(photo)==receipt['images'][photo.name]
        shot=next(s for s in receipt['samples'] if s['file']==photo.name)
        eye=xyz(shot['siteCameraCm'])/100
        axes=ue_basis(xyz(shot['rotation']))@ue_basis(xyz(shot['siteRoot'].split('|')[1])).T
        f=height*8/9/np.tan(np.deg2rad(shot['fov']/2))
        xy=np.array([747,155,870,218])*height/720
        xs=np.arange(np.floor(xy[0]),np.ceil(xy[2]))+.5;ys=np.arange(np.floor(xy[1]),np.ceil(xy[3]))+.5
        a,_,_=first_hits({'machine':old},eye,axes,f,xs,ys,height)
        b,_,_=first_hits({'machine':new},eye,axes,f,xs,ys,height)
        hit=np.isfinite(a)&np.isfinite(b)
        images[height]=dict(photoSHA=game.digest(photo),silhouetteChanges=int(np.logical_xor(np.isfinite(a),np.isfinite(b)).sum()),
            depthChangedOver1cm=int((abs(a[hit]-b[hit])>.01).sum()))
    game.write(root/'projection.json',dict(restPose=True,source='CPU mesh at pixel centres, machine alone, same berth camera',frames=images))
    probe=np.array(report['witness']['siteMetres'])-pivot
    radial=probe-axis*(probe@axis);radial/=np.linalg.norm(radial)
    plane=np.cross(axis,radial)
    radians=np.deg2rad(report['witness']['insideAtDegrees'])
    d=old[groups=='drum']-pivot
    rotated=d*np.cos(radians)+np.cross(axis,d)*np.sin(radians)+(d@axis)[:,:,None]*axis*(1-np.cos(radians))
    board=Image.new('RGB',(812,330),'#182227');pen=ImageDraw.Draw(board)
    font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',16)
    pen.text((12,6),'滚筒轴向剖面　｜　青色为滚筒，橙色为液压臂，灰色为轴毂',font=font,fill='white')
    for i,(tris,title) in enumerate([(old,'原臂端　红点处齿面扫入臂内'),(new,'修正后　齿端至臂面至少 5 cm')]):
        left=14+i*400
        pen.text((left,36),title,font=font,fill='white')
        def screen(v):return (left+80+float(v@axis)*94, 301-float(v@radial)*94)
        for mesh,color in [(rotated,'#75c3d5'),(tris[groups=='hub']-pivot,'#8b969b'),(tris[groups=='boom']-pivot,'#efaf63')]:
            for triangle in mesh:
                distance=triangle@plane
                points=[]
                for j,k in ((0,1),(1,2),(2,0)):
                    if distance[j]*distance[k]<0:
                        t=distance[j]/(distance[j]-distance[k]); points.append(triangle[j]+t*(triangle[k]-triangle[j]))
                if len(points)==2:
                    # Clip the section to the chart bounds in axial and radial coordinates.
                    a,b=points
                    lower,upper=0.,1.
                    for normal,lo,hi in ((axis,-.7,3.1),(radial,-.05,2.55)):
                        p,q=a@normal,(b-a)@normal
                        if abs(q)<1e-10:
                            if not lo<=p<=hi:upper=-1.
                        else:
                            ends=sorted(((lo-p)/q,(hi-p)/q));lower=max(lower,ends[0]);upper=min(upper,ends[1])
                    if lower<=upper:pen.line([screen(a+lower*(b-a)),screen(a+upper*(b-a))],fill=color,width=2)
        if i==0:
            x,y=screen(probe);pen.ellipse((x-3,y-3,x+3,y+3),fill='#ff5656')
    board.save(root/'arm-section.png')

if __name__=='__main__':
    {'prepare':prepare, 'native':native, 'compare':compare}[sys.argv[1]]()
