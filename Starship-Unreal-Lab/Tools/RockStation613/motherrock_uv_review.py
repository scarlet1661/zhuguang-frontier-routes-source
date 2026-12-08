"""Measure natural-rock texture scale and chart breaks on a whole FBX, in station metres."""
import argparse
from collections import defaultdict
from pathlib import Path
import sys

import numpy as np

lab = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(lab/'Tools/Outer561'))
from review import read, sha, unpack, write
from shoulder_transit import scene


def approach_edges(points, charts, cameras):
    """Count face-ID boundaries after self-occlusion, without guessing screen exposure from length."""
    by_pair = {tuple(sorted(item['faceIds'])): item for item in charts}
    size = len(points)
    result = {}
    for name,camera in cameras.items():
        _,_,face = scene.raster(camera,[points])
        counts = defaultdict(int)
        for left,right in ((face[:,:-1],face[:,1:]),(face[:-1],face[1:])):
            mask=(left>=0)&(right>=0)&(left!=right)
            a,b=left[mask].astype(np.int64),right[mask].astype(np.int64)
            codes,frequencies=np.unique(np.minimum(a,b)*size+np.maximum(a,b),return_counts=True)
            for code,count in zip(codes,frequencies):
                pair=divmod(int(code),size)
                if pair in by_pair:
                    counts[pair]+=int(count)
        ordered=sorted(counts,key=counts.get,reverse=True)
        result[name]=dict(edgesOnRockProjection=len(ordered),pixelBoundarySteps=sum(counts.values()),
                          largest=[dict(**by_pair[key],pixelBoundarySteps=counts[key]) for key in ordered[:3]])
    return result


def measure(path, repeats):
    mesh = unpack(path)
    assert mesh['names'][0] == 'MI_W13_RockMass'
    ids = np.flatnonzero(mesh['slots'] == 0)
    points = mesh['tris'][ids][:,:,[1,0,2]] / 100
    uv = mesh['uv'][ids]
    edges = points[:,1:] - points[:,:1]
    normals = np.cross(edges[:,0],edges[:,1])
    areas = np.linalg.norm(normals,axis=1) / 2
    valid = areas > 1e-10
    normals[valid] /= 2*areas[valid,None]
    local_uv = uv[:,1:] - uv[:,:1]
    mapped = valid & (np.abs(np.linalg.det(local_uv)) > 1e-16)
    spans = np.linalg.svd(np.linalg.solve(local_uv[mapped]*repeats,edges[mapped]),compute_uv=False)
    ratios = spans[:,0]/spans[:,1]
    def percentile(values,weights,fraction):
        order = np.argsort(values)
        summed = weights[order].cumsum()
        return float(values[order[np.searchsorted(summed,summed[-1]*fraction)]])
    charts = defaultdict(list)
    for i, corners in enumerate(mesh['indices'][ids]):
        if not valid[i]:
            continue
        for a,b in ((0,1),(1,2),(2,0)):
            if corners[a] > corners[b]:
                a,b = b,a
            charts[(corners[a],corners[b])].append((i,a,b))
    examples = []
    for entries in charts.values():
        if len(entries) != 2:
            continue
        (i,a,b),(j,c,d) = entries
        if normals[i]@normals[j] < np.cos(np.deg2rad(10)):
            continue
        # Different corner UVs alone may be a periodic offset. Test both physical
        # ends and the intervening change of phase on the whole shared edge.
        delta = (uv[i,[a,b]]-uv[j,[c,d]])*repeats
        if np.abs(delta-np.round(delta[0])).max() < 0.01:
            continue
        examples.append(dict(lengthM=float(np.linalg.norm(points[i,a]-points[i,b])),
                             centreSiteM=points[i,[a,b]].mean(axis=0).round(2).tolist(),
                             faceIds=[int(ids[i]),int(ids[j])],
                             dihedralDeg=float(np.rad2deg(np.arccos(np.clip(normals[i]@normals[j],-1,1))))))
    examples.sort(key=lambda item:-item['lengthM'])
    weights = areas[mapped]
    return dict(file=str(path),sha=sha(path),naturalFaces=len(ids),unmappedAreaM2=float(areas[~mapped].sum()),
                periodShortMedianM=percentile(spans[:,1],weights,.5),
                periodLongMedianM=percentile(spans[:,0],weights,.5),
                periodLongP95M=percentile(spans[:,0],weights,.95),
                areaStretchedBeyond2xPercent=100*float(weights[ratios>2].sum()/areas.sum()),
                smoothSharedEdgesWithPhaseBreak=len(examples),longestExamples=examples[:5],
                approachSelfOcclusionOnly=approach_edges(mesh['tris'][:,:,[1,0,2]]/100, examples,scene.cameras()))


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('fbx',type=Path,nargs='+')
    parser.add_argument('--out',required=True,type=Path)
    args=parser.parse_args()
    receipt=read(lab/'Automation/Evidence/Foreground660/reopen.json')
    assert receipt['materials'][0].split('.')[-1]=='MI_CavernNaturalPhoto'
    recipe=lab.parent/'Starship-Interior/artifacts/gameplay-art/ART-WORLD-14-belt-environment-v1/candidate-material-rebuild-p0/data/material-recipe.json'
    repeats=read(recipe)['parameters']['DetailTiling']
    report=dict(primaryTiling=repeats,materials=receipt['materials'],measurements=[measure(p.resolve(),repeats) for p in args.fbx],
                scope='Natural slot only; physical UV0 footprint, before macro offsets and mip selection. Chart breaks on indexed adjacent faces under 10 degrees are inspection points, not verified visual defects.')
    write(args.out, report)
