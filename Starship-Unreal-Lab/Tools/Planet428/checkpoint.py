"""Update the existing MAIN428 record from completed native evidence."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];E=LAB/'Automation/Evidence/Planet428'
sys.path.insert(0,str(LAB/'Tools'))
from Session370.capture import read,write,sha
from Workflow.plan import create

def main():
    outer=read(E/'outer-current.json');resume=read(E/'resume-current.json')
    assert outer['passed'] and outer['hostRestored'] and resume['passed']
    report=Path(outer['folder'])/'outer.json';assert read(report)['passed']
    r=read(E/'world04-review.json')
    r['assemblyPhysics']=dict(passed=True,instances=105,report=str(report),sha256=sha(report),
        scope='Actual isolated game map; original hull swept through both approaches, 120m and 200m centreline ascent, deck positive control, imported complex collision and context unloading. Not arbitrary freeflight/whole-volume or interior walking certification.')
    r['engineeringPending']=['Two-resolution complete-client art review and release remain pending.',
        'Station interiors/door-path safety are WORLD05; no claim of completed on-foot interior access.',
        'Current 200m centreline ascent does not certify every arbitrary flight angle around the relay overhang.']
    r['integrationNotes']=['Apply imported +90 yaw exactly once before author instance axes.',
        'New meshes use imported material slot names; WORLD02 reuse is exactly forced LOD2.',
        'Private placement clones use complex-as-simple query collision; frozen source and original native imports unchanged.']
    for p in (E/'world04-review.json',LAB/'Docs/ArtContracts/ART-WORLD-04-outer-belt-main428-review.json'):write(p,r)
    state=read(E/'work-state.json');state['authorProgress']='WORLD04 CPU/native/reopen/105-instance assembly and hull clearance passed; complete-client review in progress. WORLD05 continues.'
    state['implemented']=list(dict.fromkeys(state['implemented']+['actual two-colony surface contact','two-colony freight journey and separate-process terminal reopen','WORLD04 isolated physical assembly']))
    state['remaining']=['near/far rendering and atmosphere continuity','general planet manual access beyond existing local-port domain','GPU review','normal release and desktop/editor update']
    state['evidence'].update(assembly=str(report),journey='native/20261110-141735-526316/journey.json',remainingJourney='native/20261110-142543-349105/resume.json',separateReopen='native/20261110-142543-349105/reopen.json')
    write(E/'work-state.json',state)
    old='进展：行星实体首版已通过原生几何与物理接触检查，青禾/矿月殖民地基础位于原港坪下25cm，64km局部网格有真实曲率；不能据此称完整星球访问已完成。完整地图起降/货运/接管与恢复继续验证，GPU和发布待验。'
    new='进展：行星实体首版已通过原生几何与物理接触检查，青禾/矿月殖民地基础位于原港坪下25cm，64km局部网格有真实曲率。完整地图独立档已走青禾、石脊、矿料回启明；中途Ⅲ级截击按正常脱离指令续程，食品/矿料交付一次，另起进程恢复终档与泊位一致。已有航次接管、暂停与拒写恢复证据复用；这不是任意地表手动访问或行星视觉衔接完成，GPU和发布仍待验。'
    more='\n\nWORLD04工程装配补充：105个实例、5个灰材质、16件旧LOD2复用已在隔离资源中生成并重开；实际游戏地图三站可见/接触各41/32/32，整船双向400m进近、120m及200m中心线上升通过，原平台向下正控仍阻挡，离开地点全部隐藏并关闭接触。寂静中继悬垂的任意姿态绕飞不在本次结论内。仅在私有容器和测试Shipping接入，不写生产Content；两档每站进场/总览各一张，合计12张预算。'
    for p in (LAB/'Docs/ArtRequests.md',LAB.parent/'Starship-Interior/docs/并行开发.md'):
        s=p.read_text('utf-8-sig')
        if old in s:s=s.replace(old,new+more,1)
        p.write_text(s,'utf8')
    p=E/'acceptance-plan.json';prior=read(p)
    paths=list(dict.fromkeys(prior['paths']+['Tools/Planet428/'+n for n in ('bundle.py','capture.py','visual.inl','checkpoint.py')]))
    write(p,create(paths,task='MAIN428',test_only=True,impacts=['navigation'],surfaces=2))
    print('Native journey/assembly evidence recorded; render and planetary-access limits remain explicit.')

if __name__=='__main__':main()
