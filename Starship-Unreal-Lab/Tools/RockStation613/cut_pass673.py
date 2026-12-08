"""Make one metre-scaled excavation mask and screen-space feasibility previews."""
import numpy as np
from PIL import Image

from cut_mapping673 import digest, evidence, read, sample_surface, write


def smooth(value):
    value = np.clip(value, 0., 1.)
    return value * value * (3. - 2. * value)


def make_mask():
    y, x = np.mgrid[:180, :260]
    x = (x + .5) * .1
    z = 18. - (y + .5) * .1
    layer = np.zeros_like(x)
    # Overlapping sweeps stop at different points as the exposed face recedes.
    # Texture values represent fresh stone coverage, leaving rock grain to the base material.
    for start, end, base, strength in [(1., 21., 4.0, .9), (1.5, 18., 6.3, .72), (3., 15., 8.7, 1.)]:
        line = base + .13*x + .48*np.sin(x*.25)
        band = (z-line)/1.65
        tip = end - 1.4*band**2
        body = smooth((x-start)/1.2)*smooth((tip-x)/1.4)*smooth((1.-abs(band))/.5)
        layer = np.maximum(layer, body*strength)
    return np.round(layer*255).astype(np.uint8)


def sample_mask(mask, points):
    # Texel centres in the authored XZ projection. Bilinear interpolation of linear mask.
    width, height = mask.shape[::-1]
    u = np.clip((points[:,0]+169.)/26.*width-.5, 0, width-1)
    v = np.clip((9.-points[:,2])/18.*height-.5, 0, height-1)
    i, j = u.astype(int), v.astype(int)
    a, b = u-i, v-j
    ni, nj = np.minimum(i+1,width-1), np.minimum(j+1,height-1)
    return ((1.-b)*((1.-a)*mask[j,i]+a*mask[j,ni])+b*((1.-a)*mask[nj,i]+a*mask[nj,ni]))/255.


def exposed_colour(rgb, coverage):
    v = rgb.astype(float)/255.
    linear = np.where(v<=.04045,v/12.92,((v+.055)/1.055)**2.4)
    linear *= 1.+.38*coverage[:,None]
    srgb = np.where(linear<=.0031308,12.92*linear,1.055*linear**(1./2.4)-.055)
    return np.uint8(np.rint(np.clip(srgb,0.,1.)*255.))


def main():
    folder = evidence/'CutMapping673'
    study = read(folder/'mapping.json')
    geo = evidence/'Transfer622/clear/blockout.json'
    assert digest(geo)==study['geometrySHA']
    model = read(geo)
    faces = np.asarray(model['vertices'])[model['faces']]
    original = read(evidence/'Foreground665/normal/visual-review.json')['images']
    mask = make_mask()
    assert not (mask[0].any() or mask[-1].any() or mask[:,0].any() or mask[:,-1].any())
    texture = folder/'cut-pass-mask.png'
    Image.fromarray(mask).save(texture)
    rows = []
    for record in original:
        if record['state']!='berth-wide':
            continue
        height = record['height']
        photo, _, rgb, ys, xs, hits, pos, *_ = sample_surface(height,faces,study['sourceFaces'],record)
        panel = np.isin(hits,[78,484])
        y,x = ys[panel],xs[panel]
        old = rgb[y,x].copy()
        cov = sample_mask(mask,pos[panel])
        rgb[y,x] = exposed_colour(old,cov)
        delta = (rgb[y,x].astype(float)-old)@[.2126,.7152,.0722]
        dest = folder/f'pass-preview-{height}.png'
        Image.fromarray(rgb).save(dest)
        assert int(panel.sum()) == next(s['panel']['visiblePixels'] for s in study['views'] if s['height']==height)
        rows.append(dict(height=height,photo=str(photo),originalSHA=digest(photo),preview=str(dest),
                         previewSHA=digest(dest),affectedPixels=int(np.count_nonzero(delta)),
                         maximumCodeDelta=round(float(delta.max()),2),
                         pixelsAtLeastFourCodes=int(np.count_nonzero(delta>=4))))
    write(folder/'cut-pass.json',dict(mask=str(texture),maskSHA=digest(texture),siteFaces=[78,484],
          widthM=26,heightM=18,centimetresPerTexel=10,format='linear grayscale; 0 intact, 255 freshly cut',
          mapping='u=(siteX+169)/26, v=(9-siteZ)/18',maximumLinearMultiplier=1.38,views=rows,
          method='Approximation applied to decoded final Shipping sRGB. Same grain and shadow. No new lighting, native render, normal map or geometry.'))
    print([(r['height'],r['affectedPixels'],r['maximumCodeDelta'],r['pixelsAtLeastFourCodes']) for r in rows])


if __name__=='__main__':
    main()
