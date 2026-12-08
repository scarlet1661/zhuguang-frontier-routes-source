from pathlib import Path
import sys,numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01CowlRoot878.scene import site,assembly,overlay,prior,BODY
from K01CowlFair881.surface import project
BASE='K01CowlFair881'
cam=site.measure.Camera('stern')
def main():
    parts,piv=assembly();overlay(parts,BASE)
    t,labels=site.make_tree(parts,piv)
    m,s,_=prior.load(BASE,BODY);f=np.array(m.faces);mt=prior.tree(f)
    print('cam',cam.eye,cam.f)
    for y in range(590,615,2):
        row=[]
        for x in range(698,755,2):
            d=cam.ray(x+.5,y+.5);p,n,i,dist=t.ray_cast(cam.eye,d)
            row.append(str(labels[i]) if x in (704,726,746) else labels[i][0][-2:])
        print(y, ' '.join(row))
    for x in (704,716,725,728,734,742,748):
        print('column',x)
        for y in range(594,614):
            p,n,i,di=mt.ray_cast(cam.eye,cam.ray(x+.5,y+.5))
            print(y,di and round(di,2),i,project(np.array(p)).round(1).tolist(),np.array(n).round(2).tolist(),s['slots'][m.slots[i]])
if __name__=='__main__':main()

