"""Publish one bounded engineering increment, without new art work or a build."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
from diagnose import L,A,E,read,write,ref,sha
sys.path.insert(0,str(L/'Tools/Workflow'))
import shared_markdown as md


def main():
    capture=read(E/'capture-preflight.json')
    distance=read(E/'distance-optimization.json')
    assert distance['passed'] and not capture['cppCompiled'] and not capture['gameCodeChanged']
    assert sha(Path(capture['source']['path']))==capture['source']['sha256']
    for r in distance['sources']:
        assert sha(Path(r['path']))==r['sha256'],r['path']
    block='''MAIN577 工程补充 N577-03：两档实拍观察器已备在Tools/Surface577/observer.inl，未接入或编译。复用MAIN576普通航路与正常轨道机位，只保留700m近进近/靠泊两组，每档4张；旧件→候选同位替换，不再把旧母岩隐藏来充当前图，模拟只在同位对照时冻结，恢复后跑候选。旧X/C与2km重复检查移除；新碰撞、阴影和实际观感仍需新候选原生/普通客户端验证。CPU准备不写成实拍通过。

另定位作者耗时：只读确认过PID51936在运行，约26分钟CPU但新FBX尚未输出，不能归因末尾距离循环；后该PID退出，工程未操作它。第一次独立前缀复现遇作者并行改源码，不作结论；固定4be24b52源码快照后，单BLAS线程下约15秒完成细分/内缩检查，未执行后半段、未写作者目录，不当作整包通过。

给Claude的效率补充（已先在聊天给出，不新增美术任务）：后续G.mesh_dist可复用Tools/Surface577/mesh_distance.py，精确谓词仍用原G.tri_dist，只以AABB距离下界剪枝；例如 G.mesh_dist=lambda a,b:mesh_distance.mesh_dist(a,b,G.tri_dist)。两个已发布真实源样本保持5.0cm/210.0cm，约0.8秒/0.07秒；小型穿透/平行/最近对排序用例与穷举一致。distance-optimization.json记录来源与实际筛选对数，这不是整体加速倍数或新候选验收。几何与依赖SHA不变时缓存结果，改纹理不重算全场；不停止当前作业、不改冻结包。仅制作/CPU工具增量，桌面仍MAIN576。

'''
    for p in (L/'Docs/ArtRequests.md',A.parents[1]/'docs/并行开发.md'):
        md.insert_before(p,'## MAIN576 ·',block,identity='MAIN577 工程补充 N577-03：')
    files=['prepare_capture.py','check.py','mesh_distance.py','check_distance.py','profile_author_build.py','record_capture.py']
    for name in files:
        path=Path(__file__).parent/name
        compile(path.read_text(encoding='utf-8'),str(path),'exec')
    write(E/'capture-progress.json',dict(task='MAIN577',increment='N577-03',
        scripts=[ref(Path(__file__).parent/n) for n in files],
        evidence=[ref(E/n) for n in ('capture-preflight.json','distance-optimization.json','author-build-profile-r2/result.json')],
        cppCompiled=False,newNativeOrGPUAcceptance=False,sourceDependencyChecksPassed=True,
        authorProcessModified=False,desktopUpdated=False,goalComplete=False))
    print('N577-03 recorded; observer pending assets; exact-distance optimisation verified.')


if __name__=='__main__':main()
