"""Locate a grounded cutter base and a visible bite above the existing MAIN629 chute study."""
import numpy as np
from PIL import Image, ImageDraw
from beacon664_compare import evidence, read, xyz, ue_basis, sha
from site_checks import hits
from transfer659_sight import site
from cut_mapping673 import write


def main():
    folder=evidence/'Pickup675'
    folder.mkdir(exist_ok=True)
    scene,bridge_low,bridge_high=site()
    pocket=read(evidence/'FeedPocket629/study.json')
    wall=scene['northWall']
    floor=scene['foundation574/rock00']
    lip=np.mean(pocket['lip'],axis=0)
    origin=np.array([-171.,95.,6.])
    direction=np.array([0.,1.,0.])
    bite=origin+hits(wall,origin,direction).min()*direction
    # The midpoint between the two lip endpoints need not lie on the uneven rock.
    photos=evidence/'Foreground665/terminal/shipping/720'
    frame=photos/'berth-wide.png'
    s=next(r for r in read(photos/'phase-108.json')['presentationMetrics']['samples'] if r['file']==frame.name)
    assert sha(frame)==read(photos/'originals.json')[frame.name]
    eye=xyz(s['siteCameraCm'])/100
    # Keep all four feet out of the study chute, south of its first row of feet.
    # The nearest clear footprint reduces the required reach to the rock.
    world=np.concatenate(list(scene.values()))
    sites=[]
    for x in (-177.,-174.,-171.,-168.):
        for y in (97.,99.,101.):
            corners=[]
            for dx,dy in ((-2,-2),(-2,2),(2,-2),(2,2)):
                o=np.array([x+dx,y+dy,0.])
                down=np.array([0.,0.,-1.])
                foot=o+hits(floor,o,down).min()*down
                ray=foot-eye
                dist=np.linalg.norm(ray)
                cross=hits(world,eye,ray/dist)
                if cross.size and cross.min()<dist-.02:
                    break
                corners.append(foot)
            if len(corners)==4:
                sites.append((np.linalg.norm(np.mean(corners,axis=0)-bite),corners))
    assert sites,'No fully visible footing in the proposed strip'
    base=min(sites,key=lambda item:item[0])[1]
    landmarks={'baseCentre':np.mean(base,axis=0),'cuttingHeadContact':bite,'lipMidpoint':lip,
               'chuteOutlet':np.mean(pocket['sill'],axis=0)}
    basis=ue_basis(xyz(s['rotation']))@ue_basis(xyz(s['siteRoot'].split('|')[1])).T
    focal=640/np.tan(np.deg2rad(s['fov']/2))
    im=Image.open(frame).convert('RGB')
    draw=ImageDraw.Draw(im)
    records={}
    for i,(name,point) in enumerate(landmarks.items()):
        ray=point-eye
        dist=np.linalg.norm(ray)
        forward,right,up=basis@ray
        u,v=640+focal*right/forward,360-focal*up/forward
        # Reject an intersection with the southern bridge's conservative box.
        assert np.all(abs(ray)>1e-8)
        times=np.array([bridge_low-eye,bridge_high-eye])/ray
        assert max(0.,times.min(axis=0).max())>min(1.,times.max(axis=0).min())
        front=[]
        for owner,triangles in scene.items():
            distances=hits(triangles,eye,ray/dist)
            if distances.size and distances.min()<dist-.02:
                front.append((float(distances.min()),owner))
        obstacle=min(front)[1] if front else None
        records[name]=dict(siteM=point.round(3).tolist(),pixel720=[round(u,1),round(v,1)],blockedBy=obstacle)
        col=('#ffca68','#69d8fd','#ef8a84','#e6e994')[i]
        draw.ellipse((u-2,v-2,u+2,v+2),outline=col,width=1)
        dy=(-8, -12,12,18)[i]
        draw.line((u+2,v,u+14,v+dy),fill=col)
        draw.text((u+15,v+dy-5),str(i+1),fill=col)
    im.save(folder/'anchors-720.png')
    write(folder/'anchors.json',dict(originalSHA=sha(frame),footCornersM=np.round(base,3).tolist(),
        anchors=records,scope='Site triangle sample only; no cutter design, full-machine sweep, physical installation or added lighting.'))
    print(records)


if __name__=='__main__':
    main()
