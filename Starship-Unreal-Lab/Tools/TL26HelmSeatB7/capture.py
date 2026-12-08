"""Observe only the helm in the cumulative B6-R1 and B7 ordinary 720p clients."""
from pathlib import Path
import math
import os
import shutil
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from TL26HelmSeatB7.scope import BASE, EV, OUT, PART, prepare, read, sha, write

B4=EV/'TL26Batch04Scope'
B2=EV/'TL26Batch02'
HEIGHT=720


def make_plan():
    original=read(B4/'before/inspection-plan.json')
    selected=read(OUT/'selection.json')
    b6=read(BASE/'after/inspection-plan.json')
    b2=read(B2/'after/inspection-plan.json')
    b4_shots={s['name']:s for s in original['shots']}
    walk_in=b4_shots['r2-helm-walk-in']
    forward=b4_shots['r2-helm-forward']
    sampling=next(s for s in b2['shots'] if s['name']=='pilot-starboard')
    end_pose=sampling['transforms'][PART]
    cycle=[]
    for row in b2['cycle']:
        if row['label']=='doors-seat-ramp-tray':
            cycle.append(dict(label='helm_seat',t=row['t'],transforms={PART:row['transforms'][PART]}))
            if row['t']==1.0:
                break
    assert len(cycle)>2 and cycle[0]['t']==0 and cycle[-1]['t']==1
    assert all(a['t']<b['t'] for a,b in zip(cycle,cycle[1:]))
    assert max(abs(a-b) for a,b in zip(end_pose,cycle[-1]['transforms'][PART],strict=True))<.0001
    yaw=math.degrees(math.atan2(end_pose[4],end_pose[0]))
    assert abs(yaw-80)<.0001
    forward=dict(forward,transforms=dict(forward['transforms'],**{PART:end_pose}))
    sampling=dict(sampling,transforms=dict(sampling['transforms']))
    for child in ('SM_TL26_SampleCartridge','SM_TL26_CoreCarrier'):
        sampling['transforms'][child]=sampling['transforms']['SM_TL26_Probe_Head']
    assert original['boxes']==b6['boxes'] and len(original['boxes'])==86
    assert original['inspectionLightScale']==b6['inspectionLightScale']==.065
    assert walk_in['eye']==[922,-289,155] and forward['eye']==sampling['eye']==[1012,-230,120]
    assert forward['target']==[1400,-230,130] and sampling['target']==[1060,430,-165]
    for state in ('before','after'):
        parts=[dict(id=k,**{f:v[f] for f in ('asset','triangles','slot')}) for k,v in selected[state].items()]
        plan=dict(original,parts=parts,boxes=b6['boxes'],routes=[],openings=[],
                  shots=[walk_in,forward,sampling],mechanisms=['helm_seat'],cycle=cycle)
        write(OUT/state/'inspection-plan.json',plan)
    return yaw,len(cycle)


def run():
    if not (OUT/'selection.json').exists():
        prepare()
    yaw,frame_count=make_plan()
    # The shared launcher and the B2 observer each carry their own local scope module.
    sys.modules.pop('scope',None)
    sys.path.insert(0,str(HERE.parent/'TL26Survey/batch02'))
    import client
    client.OUT=OUT
    old_dir=B4/'shipping/before/720'
    old=read(old_dir/'capture.json')
    binary_id=old['inputs']['binary']
    assert read(BASE/'shipping/after/720/capture.json')['inputs']['binary']==binary_id
    build=next(p for p in B2.glob('observer-*/build.json') if read(p)['sha256']==binary_id)
    binary=build.parent/read(build)['binary']
    assert sha(binary)==binary_id and read(build)['hostRestored']
    runs={}
    for state,assets in [('before',BASE/'mounted'),('after',OUT/'mounted')]:
        client.capture(binary,state,HEIGHT,bundle_dir=assets)
        folder=OUT/'shipping'/state/'720'
        capture=read(folder/'capture.json')
        actual=read(folder/'tl26-run.json')
        assert capture['ordinaryShipping'] and capture['inputs']['fixture']==old['inputs']['fixture']
        assert len(actual['meshes'])==49 and actual['submittedBoxCount']==86
        assert actual['inspectionLightScale']==.065
        seat=next(m for m in actual['meshes'] if m['id']==PART)
        assert seat['triangles']==(1598 if state=='after' else 80) and seat['material']=='MI_TL26_Surface'
        if state=='after':
            assert actual['mechanismFrames']==frame_count and actual['drivenMechanisms']==1
            assert actual['matrixReadbackMaxError']<.003
        runs[state]=actual
    b4_run=read(old_dir/'tl26-run.json')
    by_name=lambda run:{i['file']:i for i in run['images']}
    before,after,old_pose=map(by_name,(runs['before'],runs['after'],b4_run))
    pairs={}
    for name in before:
        assert all(before[name][k]==after[name][k] for k in ('eye','target','hfov','forward'))
        assert math.dist(before[name]['measuredEye'],after[name]['measuredEye'])<.00001
        if name in old_pose:
            assert all(old_pose[name][k]==after[name][k] for k in ('eye','target','hfov','forward'))
        pair={state:str(OUT/'shipping'/state/'720'/name) for state in ('before','after')}
        if name in old_pose:
            assert sha(old_dir/name)==old['images'][name]['sha256']
            pair['historicalB4']=str(old_dir/name)
        pairs[name]=pair
    data=dict(installed=False,observer=binary_id,actualPackagedClient=True,
              shipPoseSource=str(B2/'after/inspection-plan.json'),ordinaryLightScale=.065,
              seatYawDegrees=yaw,mechanismFrames=frame_count,eye=[1012,-230,120],
              UETransformError=runs['after']['matrixReadbackMaxError'],
              unchangedOtherMeshes=48,collisionBoxes=86,originals=pairs)
    write(OUT/'client-review.json',data)
    print('B7 comparables:',list(pairs),'seat sweep',frame_count,'frames, yaw',yaw,flush=True)


if __name__=='__main__':
    sys.path.insert(0,str(HERE.parent/'K01Bedding'))
    from galley_upper_client import use_host_shell
    from service_wall_b3_client import background_scope
    if shell:=shutil.which('pwsh.exe'):
        os.environ.setdefault('WF_AUDIT_POWERSHELL',shell)
    use_host_shell()
    with background_scope(OUT,task='TL26 B7 ordinary Shipping helm observations'):
        run()
