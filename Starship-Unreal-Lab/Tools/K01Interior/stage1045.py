"""H25B is texture-only, preserving the exact meshes and geometry checks from H25A."""
import json,os
from accept1042 import root,base,read,sha,assembly

def main():
    original=base+'19B22C21C22DEF23E24B25A'
    before=root/original
    after=root/(original+'B')
    assembly(original)
    assert (before/'acceptance1045.json').is_file()
    after.mkdir(exist_ok=True)
    meta=read(before/'changes.json')
    saved=meta['model']
    meta['model']='K01-HAB-'+after.name+'.blend'
    meta['geometrySource']=original
    for k in ('contacts.json','inter-zone.json','sweep.json','bunk-check.json','K01-helm.glb',
              'runtime.json','source-map.json','materials-source.json','degenerate-source.json',
              'selection.json','screen-planes.json','source-lights.json',saved):
        a,b=before/k,after/(meta['model'] if k==saved else k)
        if not b.exists():os.link(a,b)
        assert b.samefile(a)
    (after/'changes.json').write_text(json.dumps(meta,ensure_ascii=False,indent=1),encoding='utf8')
    assert sha(after/meta['model'])==meta['modelSHA256']
    print(sha(after/'K01-helm.glb'))
if __name__=='__main__':main()
