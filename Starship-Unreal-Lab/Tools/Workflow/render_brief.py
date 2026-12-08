"""A cheap, read-only handoff for FLIGHT-02. No render, process polling or per-frame pixel loads."""
from pathlib import Path
from builds import LAB, OUT, load, write
A=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-FLIGHT-02-cockpit-motion-v1'
def brief():
    p=load(A/'source/fm_params.json');t=load(A/'work/data/track.json')
    camera=load(A/'work/data/chase.json')['frames']
    clip=p['clips']['C_exit_to_arrival']; fps=t['fps']
    start,end=[round(clip[x]*fps) for x in ('t0','t1')]
    shots={}
    for i in range(start,end):
        phase=t['frames'][i]['phase'];shots.setdefault(phase,i)
    shots['已复现的低机位外露']=2730
    shots['收放机构窗口末端']=2729
    shots['末帧停泊']=end-1
    assert all(start<=k<end and str(k) in camera for k in shots.values())
    adopt=load(A/'work/logs/adopt2.json')['views']
    old=load(A/'work/logs/resume-test.json')
    counts={}
    for d in (A/'work/objects').iterdir():
        if d.is_dir():
            # File names/mtimes are progress hints only, never a cache/acceptance criterion.
            idx=[x for x in d.glob('k*.npz') if x.stem[1:].isdigit() and start<=int(x.stem[1:])<end]
            counts[d.name]=dict(filesPresent=len(idx),latestWrite=max((x.stat().st_mtime for x in idx),default=None))
    return dict(clip='C_exit_to_arrival',sourceKind='CPU art, not the game viewport',clipFrames=end-start,
                checkBeforeLongRun=[dict(reason=s,sourceFrame=k,clipIndex=k-start) for s,k in shots.items()],
                samplePolicy='两个视角取关键帧；刹停/接管各加一个一秒动作片段。预览审过后才出正常质量的连续片，最终不能用抽帧替代。',
                workWhileRendering=['整理接口或复用清单','审核已有关键帧、文案、布局','准备下一里程碑的验收条件'],
                doNotDuplicate=['物体层未改时只重合成改变的区域/帧','不另启第二个 Blender、编译、烘焙或 GPU 作业','不为等待循环写重复日志'],
                notify=['关键帧可审','出现错误或返修阻断','全部完成'],
                countsNotProofOfCompletion=counts,legacyDecision=adopt,knownFailedReuse=old.get('finding'))
if __name__=='__main__':
    r=brief();assert r['clipFrames']>900 and {'manual_brake','dock_resume'} <= {x['reason'] for x in r['checkBeforeLongRun']}
    write(OUT/'render-handoff.json',r);print(r['clipFrames'],len(r['checkBeforeLongRun']))
