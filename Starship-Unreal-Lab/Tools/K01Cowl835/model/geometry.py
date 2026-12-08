"""Read the accepted assembly and the existing aft shoulder surface in ship centimetres."""
from pathlib import Path
import json
import sys
from hashlib import sha256

import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
OLD = HERE.parents[1] / 'K01Cowl834/model'
sys.path.insert(0, str(OLD))
import survey

io = survey.cowl.previous
face = survey.cowl.face
old = json.loads((OLD/'manifest.json').read_bytes())['parts']

def load():
    rows, parts = survey.scene()
    for key, row in old.items():
        path = OLD / row['fbx']
        assert sha256(path.read_bytes()).hexdigest() == row['sha256']
        parts[key] = io.source.batch_models(path)[key]
    return rows, parts

def zone(tri, row):
    begin = row['firstTriangle']
    return tri[begin:begin+row['triangles']]

def shoulder_info():
    rows, parts = load()
    t = survey.triangles(rows,parts,'part_02488')
    mesh = parts['part_02488']
    labels = np.array(mesh['slots'])[np.repeat(mesh['mat'],mesh['sizes']-2)]
    tree = survey.bvh(t)
    for z in [-20,0,8,13,30,70,125,174,202,214,220,228,239,245,260,270]:
        row = []
        for x in [-1060,-1030,-1010,-995,-980,-970,-962,-956,-951,-947,-943,-938,-933,-929,-924,-919,-914,-907,-895]:
            p,n,i,_ = tree.ray_cast(Vector((x,780,z)),Vector((0,-1,0)))
            if p and p.y>510:
                row.append('%d:%d/%s'%(x,round(p.y),labels[i].replace('K01_','')))
        print(z, ' '.join(row))
if __name__=='__main__': shoulder_info()
