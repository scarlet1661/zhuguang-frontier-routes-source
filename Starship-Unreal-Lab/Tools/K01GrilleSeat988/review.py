"""Compare only captures from the same executable, slot layout, camera and exposure."""
from pathlib import Path
import sys

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01GrilleSeat988.client import out,base,last,game
from K01Spine983.review import pair
from Workflow.shared_markdown import insert_before

def main():
    review=out/'review'; active=Path(game.read(out/'selected-assets.json')['directory'])
    assert game.read(active/'create.json')==game.read(active/'reopen.json')
    row=game.read(out/'model/hatches.json');fit=game.read(out/'model/fit.json')
    sections=game.read(out/'model/section-check.json')
    assert game.digest(out/'model'/row['fbx'])==game.read(active/'recipe.json')['rows'][row['part']]['sha256']
    photos={}
    for h in ('720','1080'):
        roots=[last.out/'shipping'/base.name/h,out/'shipping'/active.name/h]
        a,b=[game.read(p/'captures.json') for p in roots];pa,pb=a['samples'][0],b['samples'][0]
        assert a['clientSha256']==b['clientSha256'] and all(pa[k]==pb[k] for k in ('camera','rotation','fov','vpWidth','vpHeight','exposure'))
        assert game.digest(roots[0]/'crew-seed.json')==game.digest(roots[1]/'crew-seed.json')
        old,new=pa['meshParts'],pb['meshParts'];assert old.keys()==new.keys()
        assert [k for k in old if old[k]!=new[k]]==[row['part']]
        assert [k for k in old[row['part']] if old[row['part']][k]!=new[row['part']][k]]==['triangles']
        assert new[row['part']]['triangles']==row['triangles']
        phase=game.read(roots[1]/'phase-110.json');assert phase['passed'] and phase['actualPackagedClient'] and not phase['personalSaveAccessed']
        paths=[p/'roof-service.png' for p in roots]
        for path,d in zip(paths,(a,b)):assert game.digest(path)==d['images'][path.name]
        photos[h]=list(map(str,paths))
    a,b=photos['1080'];labels=['改前 · MAIN987','改后 · MAIN988 一体翻边']
    pair(review/'grille.jpg',a,b,labels,box=(175,550,950,927),width=685)
    pair(review/'roof.jpg',a,b,labels,width=660)
    pair(review/'grey.jpg',review/'grey-oblique.png',review/'grey-return.png',
         ['装配灰模 · 斜俯','分离灰模 · 反向低角度'],width=540)
    launcher=Path(game.read(out/'playable.json')['launcher']);assert launcher.is_file()
    game.write(review/'comparison.json',dict(photos=photos,launcher=str(launcher),model=fit,sections=sections,
                    sourceFbx=row['sha256'],triangleCount=row['triangles']))
    insert_before(here.parents[2]/'Starship-Interior/docs/并行开发.md','## MAIN987 ·',
        """## MAIN988 · 红隼登船侧机顶固定格栅 A 版一体翻边（隔离）

原黑色格栅保留，外缘改为米白蒙皮翻入开口。近侧长边在原蒙皮交界处收坡，四角连到胶边。FBX 核对了 57 个内圈接点、154 个外圈接点，2,560 条截面采样均命中，20,930 个原深色三角的位置、法线和两层 UV 沿用。

隔离原生导入、重开后，用 MAIN987 同一普通 Shipping、独立档、机顶机位和曝光补拍 720p、1080p。两档改前均复用原帧。实拍、双角度灰模、选中网格与入口在 Starship-Unreal-Lab/Automation/Evidence/K01GrilleSeat988/review/comparison.json 和同级目录下。""",
        identity='## MAIN988 ·')

if __name__=='__main__':main()
