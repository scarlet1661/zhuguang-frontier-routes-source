"""Register the isolated engineering increment; author work remains MAIN574."""
import hashlib,json,sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];T=Path(__file__).parent;E=L/'Automation/Evidence/Navigation575'
sys.path.insert(0,str(L/'Tools'))
from Workflow import plan,shared_markdown as md

def main():
    paths=[p.relative_to(L).as_posix() for p in T.iterdir() if p.is_file()]
    E.mkdir(parents=True,exist_ok=True)
    result=plan.create(paths,task='MAIN575',test_only=True,scope_review=
        'Tools-only isolated navigation-map presentation controller. Existing production Session/Gameplay/flight/schema unchanged. No publication. Compile staged private copy and verify only preview/confirm/admission/transaction behavior with synthetic memory persistence.')
    plan.write(E/'plan.json',result)
    block='''## MAIN575 · 等母岩期间补星图工程接口（Codex，2026-11-15）

MAIN574仍是当前美术主项，source-foundation-p0已有、冻结候选尚未交付；不催促重复出图、不恢复MAIN572细梁独立发布。工程只在Tools/Navigation575准备隔离导航面板控制器：地点坐标读WFStellar，点选/取消只改UI局部状态，确认调用现有ChooseDestination；任务分别定位接单港、打开委托详情或定位已载货交付港。不接新改航权限，不修改原Session/Gameplay/存档格式。

只做普通权限NullRHI定向编译与合成内存档断言，核取消、拒写/重试、重建控制器、装卸/只读/暂停/在途/跨星系限制。作者UI19源和所有冻结包不动；暂无Slate页面接入、GPU或新发布，桌面MAIN571保持。母岩候选交齐后优先回到整体环境验收。证据Navigation575/plan.json，工程占用Tools/Navigation575，Claude继续MAIN574和已开工MAIN573。

'''
    marker='## MAIN574 · 砾环改为大型母岩上的采掘基地'
    for path in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
        md.insert_before(path,marker,block,identity='## MAIN575 · 等母岩期间补星图工程接口')
    print('MAIN575 isolated map-controller scope registered; production and author sources unchanged.')
if __name__=='__main__':main()
