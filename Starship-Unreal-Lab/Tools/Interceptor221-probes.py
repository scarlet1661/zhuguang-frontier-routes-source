"""Transient motion/collision probes in the fixed MAIN221 imported candidate; no saves."""
from pathlib import Path
import os,json,traceback,math
import unreal as U
ROOT=Path(U.Paths.project_dir()).resolve();assert os.environ.get('WAYFARER_INTERCEPTOR221_FIXED')=='MAIN221'
assert json.loads((ROOT/'interceptor221-marker.json').read_text())['task']=='MAIN221'
P=json.loads((ROOT/'Input/plan.json').read_text('utf-8'));BASE='/Game/Interceptor221'
R=dict(task='MAIN221',checks=[],boxMeasurements=[],motion=[],completed=False,gpu=False,saved=False)
def ck(n,b,d=None):R['checks'].append(dict(name=n,passed=bool(b),detail=d))
def arr(v):return [v.x,v.y,v.z]
def vec(v):return U.Vector(*v)
def error(a,b):return max(abs(x-y) for x,y in zip(a,b))
def add(a,b):return [x+y for x,y in zip(a,b)]
def mul(a,s):return [x*s for x in a]
def line(w,s,e,ignored):
    h=U.SystemLibrary.line_trace_single(w,vec(s),vec(e),U.TraceTypeQuery.TRACE_TYPE_QUERY1,False,ignored,U.DrawDebugTrace.NONE,False)
    if h is None:return None
    try:return h.to_tuple()
    except BaseException:
        R['hitMethods']=dir(h);raise
try:
    W=U.EditorLoadingAndSavingUtils.load_map(BASE+'/Assembly');assert W
    actors={};boxes={}
    for a in U.EditorLevelLibrary.get_all_level_actors():
        label=a.get_actor_label()
        if label.startswith('GP221_mesh_'):actors[label[11:]]=a
        if label.startswith('GP221_box_'):boxes[label[10:]]=a
    ck('candidate actors loaded',len(actors)==12 and len(boxes)==16)
    for b in P['collision']['boxes']:
        a=boxes[b['id']];axes=[arr(a.get_actor_forward_vector()),arr(a.get_actor_right_vector()),arr(a.get_actor_up_vector())]
        angle_error=max(math.degrees(math.acos(max(-1.,min(1.,sum(x*y for x,y in zip(v,b['axes'][k])))))) for v,k in zip(axes,('x','y','z')))
        ck(b['id']+' quaternion matches declared axes within contract 0.1 degree',angle_error<.1,dict(maxAngleErrorDeg=angle_error,axes=axes))
        ds=[]
        for idx,k in enumerate(('x','y','z')):
            d=b['axes'][k];dist=b['halfExtentCm'][idx]+50;s=add(b['centreCm'],mul(d,-dist));e=add(b['centreCm'],mul(d,dist));ignored=[a for key,a in boxes.items() if key!=b['id']]
            h=line(W,s,e,ignored);ck(b['id']+' exact native face '+k,h is not None and h[0] and abs(h[3]-50)<.01, None if h is None else dict(blocking=h[0],distanceCm=h[3],point=arr(h[5])))
            ds.append(None if h is None else h[3])
        R['boxMeasurements'].append(dict(id=b['id'],faceDistancesCm=ds))
    # Preserve world-space assembly when making the declared component hierarchy.
    root=U.EditorLevelLibrary.spawn_actor_from_class(U.StaticMeshActor,U.Vector());root.set_actor_label('GP221_transient_root');root.static_mesh_component.set_mobility(U.ComponentMobility.MOVABLE)
    for key,spec in P['assembly']['components'].items():
        a=actors[key];a.static_mesh_component.set_mobility(U.ComponentMobility.MOVABLE)
        parent=actors[spec['attachedTo']] if spec['attachedTo'] else root
        a.attach_to_actor(parent,'',U.AttachmentRule.KEEP_WORLD,U.AttachmentRule.KEEP_WORLD,U.AttachmentRule.KEEP_WORLD,False)
        ck(key+' native parent',a.get_attach_parent_actor()==parent)
        ck(key+' hierarchy preserves assembly coordinates',error(arr(a.get_actor_location()),spec['localTransform']['translationCm'])<.001)
    # A three-centimeter-thick panel is represented exactly by a moving box.
    # The 16 author boxes stay fixed; these extra test boxes cover deployed panels.
    moving={}
    for key in ('weapon_door_l','weapon_door_r'):
        spec=P['assembly']['components'][key];lo=spec['aabbCm']['min'];hi=spec['aabbCm']['max'];origin=spec['localTransform']['translationCm']
        centre=[(a+b)/2 for a,b in zip(lo,hi)];half=[(b-a)/2 for a,b in zip(lo,hi)]
        a=U.EditorLevelLibrary.spawn_actor_from_class(U.TriggerBox,vec(centre));c=a.get_component_by_class(U.BoxComponent);c.set_mobility(U.ComponentMobility.MOVABLE);c.set_box_extent(vec(half),True);c.set_collision_profile_name('BlockAll');c.set_collision_enabled(U.CollisionEnabled.QUERY_AND_PHYSICS)
        a.attach_to_actor(actors[key],'',U.AttachmentRule.KEEP_WORLD,U.AttachmentRule.KEEP_WORLD,U.AttachmentRule.KEEP_WORLD,False);moving[key]=a
    for key,rollsign in [('weapon_door_l',1),('weapon_door_r',-1)]:
        actor=actors[key];hinge=P['assembly']['hinges'][key];closed=hinge['freeEdgeMidClosedCm'];origin=hinge['pointCm'];local=[a-b for a,b in zip(closed,origin)];samples=[]
        for angle in (0,15,30,45,60,75,90,75,60,45,30,15,0):
            actor.set_actor_rotation(U.Rotator(roll=rollsign*angle,pitch=0,yaw=0),False)
            pt=U.MathLibrary.transform_location(actor.get_actor_transform(),vec(local));theta=math.radians(-rollsign*angle);y=local[1]*math.cos(theta)-local[2]*math.sin(theta);z=local[1]*math.sin(theta)+local[2]*math.cos(theta)
            ck(key+' angle '+str(angle)+' native hinge',error(arr(pt),add(origin,[local[0],y,z]))<.001,arr(pt))
            box=moving[key];pos=arr(box.get_actor_location());axis=arr(box.get_actor_up_vector());ignored=list(boxes.values())+[b for k,b in moving.items() if k!=key]
            hit=line(W,add(pos,mul(axis,-10)),add(pos,mul(axis,10)),ignored)
            ck(key+' angle '+str(angle)+' moving collision',hit is not None and hit[0] and abs(hit[3]-8.5)<.01,None if hit is None else hit[3]);samples.append(dict(angle=angle,freeEdgeCm=arr(pt),collisionDistanceCm=None if hit is None else hit[3]))
        R['motion'].append(dict(id=key,samples=samples))
    # Real native socket follows the gun carriage, both endpoints and intermediate travel.
    actor=actors['weapon_barrels'];spec=P['assembly']['components']['weapon_barrels'];start=spec['localTransform']['translationCm']
    for slide in (0,24.9575,49.915,74.8725,99.83,49.915,0):
        actor.set_actor_location(vec(add(start,[slide,0,0])),False,True)
        for name in ('muzzle_l','muzzle_r'):
            m=P['markers']['markers'][name];p=actor.static_mesh_component.get_socket_location(name)
            ck(name+' native carriage '+str(slide),error(arr(p),add(m['positionCm'],[slide,0,0]))<.001,arr(p))
    R['completed']=True
except BaseException as ex:R.update(error=str(ex),traceback=traceback.format_exc())
finally:
    R['passed']=R['completed'] and all(x['passed'] for x in R['checks']);(ROOT/'probes-result.json').write_text(json.dumps(R,ensure_ascii=False,indent=2),encoding='utf-8')
print('MAIN221 probes '+str(R['passed']))
if not R['completed']:raise RuntimeError(R.get('error'))
