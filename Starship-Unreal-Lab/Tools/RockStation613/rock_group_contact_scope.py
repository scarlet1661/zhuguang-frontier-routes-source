"""Map the released C00 flight controls to source faces and the selected composition."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from notch680_paths import swept_box
from notch669_compare import game,out,pack,unpack,xyz,ue_basis


def main():
    target=out.parent/'Notch713/rock-group'
    frozen=pack.parent/'analysis-c00-cluster-p0'
    handoff=game.read(pack.parent/'handoff-main713-c00-cluster.json')
    manifest=frozen/'SHA256SUMS.txt'
    assert game.digest(manifest)==handoff['deliver']['sha256sums']
    inventory={}
    for line in manifest.read_text('utf-8-sig').splitlines():
        sha,n=line.split(maxsplit=1)
        p=(frozen/n).resolve()
        assert p.is_relative_to(frozen.resolve()) and game.digest(p)==sha
        inventory[n]=sha
    assert len(inventory)==handoff['deliver']['files']
    release=target.parent/'normal'
    flight=game.read(release/'manual.json')
    assert flight['passed'] and flight['sha256']==game.read(release/'acceptance-verified.json')['exeSHA256']
    cases=game.read(out/'contact-fit/cases.json')
    row=next(r for r in game.read(game.lab/'Content/World428/Data/environment571.json')['instances'] if r['id']=='C00')
    axes=np.array([row[k] for k in ('xAxisUe','yAxisUe','zAxisUe')])
    mesh=Path(game.read(out/'admission.json')['fbx'])
    assert game.digest(mesh)==game.read(out/'reopen.json')['fbxSHA']
    src=unpack(mesh)['tris']
    t=src[:,:,[1,0,2]]@axes*row['scale']+row['locationUeCm']
    half=np.array(game.read(out/'manual-clearance/mesh-sweep.json')['hullHalfCm'])
    shot=next(s for s in game.read(release/'shipping/720/captures.json')['samples'] if s['file']=='approach-far.png')
    axes=ue_basis(xyz(shot['rotation']))@ue_basis(xyz(shot['siteRoot'].split('|')[1])).T
    v=(t-xyz(shot['siteCameraCm']))@axes.T
    uv=[640,360]+v[:,:,1:]/v[:,:,:1]*[1,-1]*640/np.tan(np.deg2rad(shot['fov']/2))
    before=Image.open(release/'shipping/720/approach-far.png').convert('RGB')
    after=Image.open(target/'selected-placement-720.png').convert('RGB')
    panels=[img.crop((384,27,450,70)).resize((396,258),Image.Resampling.NEAREST) for img in (before,after)]
    colors=['#32ef9d','#fcd34d','#fe8651','#61bffa']
    findings={}
    for (name,c),color in zip(cases.items(),colors):
        observed=next(r for r in flight['cases'] if r['case']==name)
        nearest=swept_box(t,c['a'],c['b'],half)
        if nearest is None:
            assert not observed['hitC00'] and c['new'] is None
            ids=[]
        else:
            assert observed['hitC00'] and abs(observed['worldSweepM']-nearest)<.01
            # Geometry numbering refers only to the pinned source FBX.
            ids=[i for i in range(len(t)) if swept_box(t[i:i+1],c['a'],c['b'],half)==nearest]
            assert ids
        x,y=c['pixel']
        findings[name]=dict(pixel720=[x,y],startSiteCm=c['a'],endSiteCm=c['b'],firstContactM=nearest,
                shippingSweepM=observed['worldSweepM'],sourceTriangleIndices0=ids,
                triangleVerticesSiteCm=t[ids].tolist(),photoRGB=before.getpixel((x,y)),placementRGB=after.getpixel((x,y)))
        for idx,panel in enumerate(panels):
            draw=ImageDraw.Draw(panel)
            if idx==0:
                for i in ids:
                    polygon=[((a-384)*6,(b-27)*6) for a,b in uv[i]]
                    draw.line(polygon+[polygon[0]],fill=color,width=1)
            px,py=(x+.5-384)*6,(y+.5-27)*6
            draw.ellipse((px-4,py-4,px+4,py+4),outline=color,width=2)
    board=Image.new('RGB',(804,312),'#12171d')
    for i,panel in enumerate(panels):board.paste(panel,(i*408,22))
    d=ImageDraw.Draw(board)
    d.text((4,4),'MAIN713 Shipping | first-contact source faces',fill='white')
    d.text((412,4),'Selected 2D layout | same flight-axis pixels',fill='white')
    for i,(name,color) in enumerate(zip(cases,colors)):d.text((8+i*193,287),name,fill=color)
    board.save(target/'contact-constraints.png')
    game.write(target/'contact-constraints.json',dict(releaseSHA=flight['sha256'],fbxSHA=game.digest(mesh),
        selectedImageSHA=game.digest(target/'selected-placement-720.png'),clusterManifestSHA=game.digest(manifest),
        checkedClusterEntries=len(inventory),hullHalfCm=half.tolist(),cases=findings,
        note='The markers are hull-centre ray pixels. Only the original 3D box sweeps establish contact. '
             'Vertex indices and face numbers may change with re-export; retain the site-space control geometry. '
             'Never derive collision from painted silhouette or the withdrawn first concept.'))
    print({k:(r['sourceTriangleIndices0'],r['firstContactM']) for k,r in findings.items()})


if __name__=='__main__':main()
