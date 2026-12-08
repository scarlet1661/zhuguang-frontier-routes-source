"""Compare a real sign's toggle/recovery on the sign itself and inside the installed windshield."""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from canopy_probe656 import out, read, read_panes, ref, ue_basis, write, xyz
from compare636 import front_mask


def main():
    folder=out/'sign/720'
    rows=read(folder/'phase-108.json')['presentationMetrics']['samples']
    cam=rows[0]
    paths=[folder/r['file'] for r in rows]
    rgb=[np.asarray(Image.open(p).convert('RGB'),float) for p in paths]
    on,off,restore=rgb
    h,w=on.shape[:2]
    mask=Image.open(out/'sign-rays.png').convert('L')
    expected=np.array(mask)>0
    assert expected.sum()==read(out/'next-orbit.json')['best']['visibleBrightSamples']
    tri=next(p[1] for p in read_panes() if p[0]=='part_01822')
    front=np.asarray(front_mask((w,h),cam,tri),bool)
    near=np.asarray(mask.filter(ImageFilter.MaxFilter(7)))>0
    normal=ue_basis(xyz(cam['rotation']))
    corners=np.array([[900+x,-2380,700+z] for x,z in [(-310,-62),(310,-62),(310,62),(-310,62)]])
    local=(corners-xyz(cam['eye']))@normal.T
    assert (local[:,0]>0).all()
    f=w*.5/np.tan(np.deg2rad(cam['fov']/2))
    uv=np.stack([w/2+f*local[:,1]/local[:,0],h/2-f*local[:,2]/local[:,0]],axis=1)
    direct=Image.new('1',(w,h))
    ImageDraw.Draw(direct).polygon([tuple(p) for p in uv],fill=1)
    # Agreed signed responses reject ordinary frame-to-frame flicker and sign reversals.
    a=(on-off).mean(2)
    b=(restore-off).mean(2)
    change=np.where(a*b>0,np.minimum(abs(a),abs(b)),0)
    noise=np.abs(on-restore).mean(2)
    def stats(region):
        return dict(pixels=int(region.sum()),median=float(np.median(change[region])),
                    p95=float(np.percentile(change[region],95)),repeatP95=float(np.percentile(noise[region],95)),
                    stableAbove6=int(((change>6)&(change>3*noise)&region).sum()))
    groups={key:stats(region) for key,region in [('directSign',np.asarray(direct,bool)),('reflectedLetters',expected),
            ('withinThreePx',near&front),('remainingFront',front&~near)]}
    assert groups['directSign']['stableAbove6']>20,'Direct control did not resolve the sign'
    write(out/'sign-review.json',dict(originals=[ref(p) for p in paths],metrics=groups,
          camera=cam,source=ref(out/'source-review.json'),expected=ref(out/'next-orbit.json'),
          scope='Isolated Shipping with MAIN650 ordinary content. Actual 3D sign hidden then restored; glass is untouched. Letter mask covers the photographed portion of the sign. Remaining front may include frame or other foreground.'))
    print(groups)


if __name__=='__main__':
    main()
