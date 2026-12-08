"""Photograph all six directions from one standing position in the installed cabin."""
import argparse
import math

import numpy as np
from PIL import Image

from cockpit_views import camera


position = np.array([611., -32., 174.])
# Camera yaw is zero when looking up or down. A tiny positive X fixes its
# azimuth explicitly and uses the ordinary Unreal no-roll camera convention.
directions = {
    "forward": (1.,0.,0.), "starboard": (0.,1.,0.), "aft": (-1.,0.,0.),
    "port": (0.,-1.,0.), "roof": (.00001,0.,1.), "deck": (.00001,0.,-1.),
}
horizontal_fov = 123.


def shoot(version,root):
    stage = camera.load((camera.PREVIOUS if version=="before" else camera.RELEASE/("normal-"+version))/"static.json")
    native=camera.R7 if version=="before" else camera.helm.OUT/("native-"+version)
    for name,vector in directions.items():
        target = (position+200*np.array(vector)).tolist()
        camera.JOINTS["look-"+name] = (position.tolist(),target,horizontal_fov)
    camera.photograph(stage,native,"haven",1080,
                      ["look-"+k for k in directions],root)


def panorama(root):
    folder = root/"haven"/"1080"
    proof = camera.load(folder/"installation.json")
    width,height = 4096,2048
    longitude = 2*math.pi*((np.arange(width)+.5)/width-.5)
    latitude = math.pi*(.5-(np.arange(height)+.5)/height)
    result = np.zeros((height,width,3),dtype=np.uint8)
    frames = []
    for name,vector in directions.items():
        file = folder/("look-"+name+".png")
        if camera.digest(file)!=proof["views"][file.name]:
            raise ValueError(file)
        forward = np.asarray(vector)/np.linalg.norm(vector)
        yaw = math.atan2(vector[1],vector[0])
        right = np.array([-math.sin(yaw),math.cos(yaw),0])
        up = np.cross(forward,right)
        with Image.open(file) as im:
            pixels = np.array(im.convert("RGB"))
        if pixels.shape[:2] != (1080,1920):
            raise ValueError(file)
        frames.append((pixels,forward,right,up))
    scale = math.tan(math.radians(horizontal_fov*.5))
    for first in range(0,height,64):
        last = min(height,first+64)
        lat = latitude[first:last,None]
        rays = np.stack([np.cos(lat)*np.cos(longitude), np.cos(lat)*np.sin(longitude),
                         np.broadcast_to(np.sin(lat),(last-first,width))],axis=-1)
        face = np.argmax(np.stack([rays@f for _,f,_,_ in frames]),axis=0)
        for i,(pixels,forward,right,up) in enumerate(frames):
            take = face==i
            if not take.any():
                continue
            local = rays[take]
            distance = local@forward
            u = 959.5+960*(local@right)/(scale*distance)
            v = 539.5-960*(local@up)/(scale*distance)
            if u.min()<0 or v.min()<0 or u.max()>=1919 or v.max()>=1079:
                raise ValueError("Missing face coverage")
            x,y = u.astype(int),v.astype(int)
            dx,dy = (u-x)[:,None],(v-y)[:,None]
            c = ((1-dy)*((1-dx)*pixels[y,x]+dx*pixels[y,x+1])
                  +dy*((1-dx)*pixels[y+1,x]+dx*pixels[y+1,x+1]))
            result[first:last][take] = np.rint(c).astype(np.uint8)
    xmp = (f'<x:xmpmeta xmlns:x="adobe:ns:meta/"><rdf:RDF '
           f'xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#"><rdf:Description '
           f'rdf:about="" xmlns:GPano="http://ns.google.com/photos/1.0/panorama/" '
           f'GPano:ProjectionType="equirectangular" GPano:UsePanoramaViewer="True" '
           f'GPano:FullPanoWidthPixels="{width}" GPano:FullPanoHeightPixels="{height}" '
           f'GPano:CroppedAreaImageWidthPixels="{width}" GPano:CroppedAreaImageHeightPixels="{height}" '
           f'GPano:CroppedAreaLeftPixels="0" GPano:CroppedAreaTopPixels="0"/></rdf:RDF></x:xmpmeta>')
    Image.fromarray(result).save(root/"cabin-360.jpg",quality=95,subsampling=0,xmp=xmp.encode("utf-8"))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("version",nargs="?",choices=("before","r10","r11","r12"),default="r12")
    version=parser.parse_args().version
    folder=camera.helm.OUT/("craft-"+version)/"panorama"
    shoot(version,folder)
    panorama(folder)
