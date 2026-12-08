"""Compare the projected aft mesh outlines at the actual Shipping camera positions."""
import json
import re
from PIL import Image, ImageDraw
import numpy as np

from review_model import ROOT, load, tri_data


def solid_outline(mask):
    # Join runs of empty pixels on adjacent rows; class zero reaches the frame edge.
    labels=[0]
    def root(i):
        while i!=labels[i]:
            labels[i]=labels[labels[i]]
            i=labels[i]
        return i
    runs=[]
    previous=[]
    h,w=mask.shape
    for y,row in enumerate(mask):
        edges=np.flatnonzero(np.diff(np.r_[False,~row,False]))
        current=[]
        j=0
        for left,right in edges.reshape(-1,2):
            label=len(labels);labels.append(label)
            if left==0 or right==w or y==0 or y==h-1:labels[label]=0
            while j<len(previous) and previous[j][1]<=left:j+=1
            k=j
            while k<len(previous) and previous[k][0]<right:
                u,v=root(label),root(previous[k][2]);labels[max(u,v)]=min(u,v)
                k+=1
            current.append((left,right,label))
        runs.append(current)
        previous=current
    filled=mask.copy()
    for y,row in enumerate(runs):
        for left,right,label in row:
            if root(label)!=0:filled[y,left:right]=True
    return filled


def main():
    rows,current,prior,changed = load()
    poses=json.loads((ROOT/"photography/before/1080/captures.json").read_bytes())["samples"]
    readings={}
    for pose in poses:
        def triple(field):
            return np.array([float(n) for n in re.findall(r"=(-?[0-9.]+)",pose[field])])
        eye=triple("camera")
        pitch,yaw,roll=np.deg2rad(triple("rotation"))
        assert abs(roll)<1.e-5
        f=np.array([np.cos(yaw)*np.cos(pitch),np.sin(yaw)*np.cos(pitch),np.sin(pitch)])
        right=np.array([-np.sin(yaw),np.cos(yaw),0.])
        orientation=np.stack((f,right,np.cross(f,right)))
        w,h=3840,2160
        focal=w/2/np.tan(np.deg2rad(pose["fov"])/2)
        def draw(parts,keys,img):
            mask=ImageDraw.Draw(img)
            for key in keys:
                part=parts[key]
                v=part["V"]*[100,-100,100]+rows[key]["origin"]
                view=(v-eye)@orientation.T
                ids,_=tri_data(part)
                screen=view[:,1:3]/view[:,0:1]*[focal,-focal]+[w/2,h/2]
                pts=np.round(screen[ids]).astype(int)
                for ff in pts[(view[ids,0]>0).all(1)]:
                    mask.polygon([tuple(p) for p in ff],fill=1)
        common=Image.new("L",(w,h))
        draw(prior,prior.keys()-changed,common)
        old,new=common.copy(),common.copy()
        draw(prior,changed,old);draw(current,changed,new)
        a,b=np.asarray(old,dtype=bool),np.asarray(new,dtype=bool)
        # Limit the result to the exterior contour. Interior triangle rasterization
        # can leave fractional differences while subdividing a flat face.
        a,b=solid_outline(a),solid_outline(b)
        readings[pose["file"]]={"addedQuarterPixels":int((b&~a).sum()),"removedQuarterPixels":int((a&~b).sum())}
    result={"method":"Silhouette of rear exterior assembly at Shipping camera, solid union, 2x linear sampling at 1080p, before/after actual FBX. Open interior raster seams excluded.","assets":sorted(changed),"views":readings}
    (ROOT/"outline.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
    print(readings)


if __name__=="__main__":main()
