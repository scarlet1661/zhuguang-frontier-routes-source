extends Node3D
## Cosmetic only, after the existing atomic transaction succeeds. No new save state.
var game: Node3D
var carrier: Node3D
var active:=false
var unloading:=false
var waiting_for_person:=false
var elapsed:=0.0
var lift: Node3D
var transfer_gate: Node3D
var yield_notice: Label3D
var manifest_notice: Label3D
var case_visual: Node3D
var jobs: Array[Dictionary]=[]
var job_index:=0
var homes: Array[Transform3D]=[]
var displayed: Array=[]
var committed: Array=[]
var carrier_body: StaticBody3D
var carrier_shape: CollisionShape3D
var aligning:=false
var waiting_at_origin:=false
var case_labels: Node3D
var received: Node3D
var rover: Node3D
var returning:=false
var return_clock:=0.0
var return_start:=0.0
var return_end:=0.0
var return_tail:=Vector3.ZERO
var grip_time:=0.0
var approaching:=false
var return_head:=Vector3.ZERO
var queued: Array[Dictionary]=[]
const Payload=preload("res://src/cargo_payload.gd")
const Standard=preload("res://src/cargo_standard.gd")
var snapshot_manifest: Array=[]
var before_manifest: Array=[]
var after_manifest: Array=[]
var display_manifest: Array=[]
var cargo_order: String="relief"
var cargo_secured:=true
const DURATION:=10.9
const RECEIVING_TIME:=2.0
const FLOOR: float=-1.635
# Centre the whole wheelbase on the lift deck, clear of the fixed transfer threshold.
const PATH: Array[Vector3]=[Vector3(28,FLOOR,0),Vector3(6.44,FLOOR,0),Vector3(6.44,0,0),Vector3(6.44,0,0),Vector3(4.55,0,0),Vector3(2,0,0),Vector3(0,0,0),Vector3(0,0,3.8),Vector3(0,.30,3.8),Vector3(2.22,.30,3.8)]
const TIMES: Array[float]=[.7,4.9,6.1,6.7,7.4,8.0,8.5,9.5,9.8,10.9]

func setup(g: Node3D) -> void:
	game=g;name="CargoHandling"
	for crate in game.ship.cargo_crates:homes.append(crate.transform)
	displayed=snapshot();committed=displayed.duplicate(true)
	carrier=Node3D.new();add_child(carrier)
	# Dedicated cargo collision layer: crew can walk around a waiting case,
	# while environment-clearance probes do not collide with the probe's own box.
	carrier_body=StaticBody3D.new();carrier_body.collision_layer=32;carrier_body.collision_mask=0;carrier.add_child(carrier_body)
	carrier_shape=CollisionShape3D.new();var bounds:=BoxShape3D.new();bounds.size=Vector3(1.20,1.0,1.10)
	carrier_shape.shape=bounds;carrier_shape.position.y=.515;carrier_shape.disabled=true;carrier_body.add_child(carrier_shape)
	game.player.collision_mask|=32
	case_visual=Node3D.new();carrier.add_child(case_visual)
	case_labels=Node3D.new();carrier.add_child(case_labels)
	manifest_notice=Label3D.new();manifest_notice.font=game.ship.font;manifest_notice.font_size=24;manifest_notice.pixel_size=.0025
	manifest_notice.position=Vector3(0,1.28,0);manifest_notice.billboard=BaseMaterial3D.BILLBOARD_ENABLED;carrier.add_child(manifest_notice)
	yield_notice=Label3D.new();yield_notice.text="货运让行";yield_notice.font=game.ship.font;yield_notice.font_size=24;yield_notice.pixel_size=.003
	yield_notice.position=Vector3(0,1.45,0);yield_notice.billboard=BaseMaterial3D.BILLBOARD_ENABLED;yield_notice.visible=false;carrier.add_child(yield_notice)
	carrier.visible=false
	received=Node3D.new();received.name="WarehouseReceipts";add_child(received)
	rover=preload("res://src/cargo_rover.gd").new();add_child(rover);rover.setup(game.ship);rover.park()

func snapshot() -> Array:
	snapshot_manifest=Standard.plan(game.mission.data)
	return Standard.counts(snapshot_manifest)

func request(outbound: bool, before: Array) -> void:
	# Transactions commit immediately; visuals follow in order without teleporting
	# an active vehicle. Departure still cancels all cosmetic work in finish().
	var previous: Array=snapshot_manifest.duplicate(true)
	var order: Dictionary={"outbound":outbound,"before":before.duplicate(),"after":snapshot(),"order_key":game.mission.data.order_key,"secured":bool(game.mission.data.secured),"before_manifest":previous,"after_manifest":Standard.plan(game.mission.data)}
	if active:queued.append(order)
	else:start_request(order)

func start_request(order: Dictionary) -> void:
	var pending: Array[Dictionary]=queued.duplicate()
	begin(order.outbound,order.before,order.after,order.get("order_key",game.mission.data.order_key),int(order.get("secured",game.mission.data.secured)))
	queued=pending
	if active and order.has("before_manifest"):
		before_manifest=order.before_manifest.duplicate(true);after_manifest=order.after_manifest.duplicate(true)
		display_manifest=before_manifest.duplicate(true)
		assign_job_profiles();start_case();pose()
	if active and unloading:
		approaching=true;returning=true;return_clock=0
		return_start=.7;return_end=8.5
		rover.park()
		return_head=rover.position
		return_tail=Vector3(0,0,homes[int(jobs[0].slot)].origin.z)
		carrier.visible=false;carrier_body.collision_layer=0
		rover.set_enabled(false);waiting_at_origin=true;sync_visibility();pose()

func begin(outbound: bool=false, before: Array=[], after: Array=[], order_key: String="", secured: int=-1) -> void:
	if game.flight.dock.is_empty():return
	finish()
	cargo_order=game.mission.data.order_key if order_key.is_empty() else order_key
	cargo_secured=bool(game.mission.data.secured) if secured<0 else bool(secured)
	committed=snapshot() if after.is_empty() else after.duplicate()
	# Callers capture this before the atomic transaction emits mission.changed.
	# Legacy preview callers can still demonstrate a full manifest transfer.
	var preview: bool=before.is_empty()
	if before.is_empty():before=committed.duplicate() if outbound else [0,0,0,0,0]
	while before.size()<5:before.append(0)
	while committed.size()<5:committed.append(0)
	displayed=before.duplicate()
	before_manifest=[];after_manifest=[]
	for i in 5:
		before_manifest.append(Payload.spec(Payload.kind(cargo_order,i),int(before[i]),i in [2,4]))
		after_manifest.append(Payload.spec(Payload.kind(cargo_order,i),int(committed[i]),i in [2,4]))
	if after.is_empty():after_manifest=Standard.plan(game.mission.data)
	display_manifest=before_manifest.duplicate(true)
	jobs.clear();job_index=0
	for i in 5:
		var difference: int=int(committed[i])-int(before[i])
		if difference!=0 or (preview and outbound and int(before[i])>0 and before==committed):
			jobs.append({"slot":i,"units":absi(difference) if difference!=0 else int(before[i])})
	if jobs.is_empty():return
	active=true;unloading=outbound;elapsed=0
	lift=game.ship.get_node("ShipBoarding/ShipFreight/CargoLift/Platform")
	transfer_gate=lift.get_parent().get_parent().get_node("TransferGate")
	# A second purchase can interrupt a raised lift. Reset the empty mechanism
	# smoothly through the same presence interlock before starting a new timeline.
	aligning=absf(lift.position.y-FLOOR)>.001 or absf(transfer_gate.position.y)>.001
	carrier.visible=game.ship.get_node("ShipBoarding").is_deployed()
	carrier_shape.set_deferred("disabled",not carrier.visible)
	game.ship.doors[1].service_open=true
	assign_job_profiles();start_case()
	pose()

func assign_job_profiles() -> void:
	var source: Array=before_manifest if unloading else after_manifest
	var other: Array=after_manifest if unloading else before_manifest
	var remaining: Dictionary={}
	for bay in other:
		for cell in bay.contents:
			if not cell.is_empty():
				var key: String=JSON.stringify(cell);remaining[key]=int(remaining.get(key,0))+1
	var changed: Array=[]
	for bay in source:
		for cell in bay.contents:
			if cell.is_empty():continue
			var key: String=JSON.stringify(cell)
			if int(remaining.get(key,0))>0:remaining[key]-=1
			else:changed.append(cell)
	for job in jobs:
		var upper: bool=int(job.slot) in [2,4]
		var packed: Array=Standard.cells(upper)
		for i in int(job.units):
			packed[i]=changed.pop_front() if not changed.is_empty() else {"kind":Payload.kind(cargo_order,int(job.slot)),"role":"trade"}
		job.profile=Standard.profile(packed,upper)
		# Whole-pallet pickup/placement retains the exact arrangement at its ship-side endpoint.
		var bay: int=job.slot
		if (after_manifest[bay].units==0 if unloading else before_manifest[bay].units==0):
			var whole: Array=[];var moved: Array=[]
			for item in source[bay].contents:
				if not item.is_empty():whole.append(JSON.stringify(item))
			for item in packed:
				if not item.is_empty():moved.append(JSON.stringify(item))
			whole.sort();moved.sort()
			if whole==moved:job.profile=source[bay].duplicate(true)

func start_case() -> void:
	# Turn off the old body's layer before teleporting to the next case origin.
	# A visitor in the warehouse or beside an unloading bay must never be trapped.
	carrier_body.collision_layer=0;carrier_shape.set_deferred("disabled",true)
	waiting_at_origin=true;carrier.visible=false
	grip_time=0;rover.set_enabled(false)
	for root in [case_visual,case_labels]:
		for child in root.get_children():child.free()
	var slot: int=jobs[job_index].slot
	var p: Dictionary=jobs[job_index].get("profile",Payload.spec(Payload.kind(cargo_order,slot),int(jobs[job_index].units),slot in [2,4]))
	Payload.populate(case_visual,game.ship,p,cargo_secured or p.packages.all(func(item):return item.role=="trade"))
	carrier_shape.shape=BoxShape3D.new();carrier_shape.shape.size=Vector3(1.20,p.size.y+.02,1.10)
	carrier_shape.position.y=(p.size.y+.02)*.5
	manifest_notice.position.y=p.size.y+.20
	manifest_notice.text="%d 箱 · %d U" % [p.count,int(jobs[job_index].units)]
	sync_visibility()

func part_visible(part: Node3D, root: Node3D) -> bool:
	var node: Node=part
	# The cargo root itself may be hidden because this is a pending shipment.
	while node!=root:
		if node is Node3D and not node.visible:return false
		node=node.get_parent()
	return true

func try_origin() -> void:
	if not waiting_at_origin:return
	if route_occupied(0):set_waiting(true);return
	waiting_at_origin=false;set_waiting(false)
	carrier.visible=game.ship.get_node("ShipBoarding").is_deployed()
	carrier_body.collision_layer=32 if carrier.visible else 0
	carrier_shape.set_deferred("disabled",not carrier.visible)
	rover.set_enabled(carrier.visible)
	sync_visibility()

func sync_visibility() -> void:
	if not active:return
	var moving_slot: int=jobs[job_index].slot
	var visible_manifest: Array=display_manifest.duplicate()
	for i in 5:
		# Other occupied bays stay put. Only the case currently on the carrier moves.
		var shown: bool=int(displayed[i])>0 and (i!=moving_slot or waiting_at_origin)
		if returning:shown=int(displayed[i])>0
		elif gripping() and i==moving_slot:shown=int(displayed[i])>0
		# A partial sale retains an aggregate remainder. Reveal it as soon as the
		# departing case clears its footprint, never put two solid cases in one spot.
		if unloading and i==moving_slot and int(committed[i])>0 and carrier.position.distance_to(homes[i].origin)>1.3:shown=true
		if not unloading and i==moving_slot and int(displayed[i])>0 and carrier.position.distance_to(homes[i].origin)>1.3:shown=true
		var amount: int=int(displayed[i])
		if unloading and i==moving_slot and not waiting_at_origin and not returning and not gripping():amount=int(committed[i])
		var profile: Dictionary=display_manifest[i]
		if unloading and i==moving_slot and not waiting_at_origin and not returning and not gripping():profile=after_manifest[i]
		visible_manifest[i]=profile
		Payload.apply_profile(game.ship.cargo_crates[i],game.ship,profile,Standard.strapped(profile,cargo_secured))
		game.ship.cargo_crates[i].visible=shown
		game.mission_props.collision_visibility(game.ship.cargo_crates[i],shown)
		game.mission_props.cargo_labels[i].visible=shown
		game.mission_props.cargo_labels[i].text=Standard.label_text(profile,i,game.mission.data)
	var releasing: bool=not returning and carrier.position.distance_to(homes[moving_slot].origin)<1.35
	game.mission_props.bay_art.sync(game.mission.data,visible_manifest,moving_slot if releasing else -1,int(jobs[job_index].units))

func status_text() -> String:
	var time: float=timeline(elapsed)
	var phase: String="侧仓转运" if time<4.9 else ("货梯升降" if time<6.7 else ("通过气闸" if time<8.5 else ("货舱取货" if unloading else "货舱归位")))
	if unloading and time<.7:phase="仓库入位"
	if returning:phase="空车进舱" if approaching else "搬运车返回"
	elif gripping():phase="托臂接货"
	if waiting_for_person:phase="等待通道"
	elif aligning:phase="货梯归位"
	return "%s · %d/%d" % [phase,job_index+1,jobs.size()]

func finish(keep_received: bool=false) -> void:
	var was_active:=active
	active=false;waiting_for_person=false;aligning=false;waiting_at_origin=false;returning=false;approaching=false;queued.clear()
	if is_instance_valid(carrier):carrier.visible=false
	if is_instance_valid(carrier_shape):carrier_shape.set_deferred("disabled",true)
	if is_instance_valid(carrier_body):carrier_body.collision_layer=0
	if is_instance_valid(yield_notice):yield_notice.visible=false
	if is_instance_valid(game):game.ship.doors[1].service_open=false
	if was_active:game.mission_props.sync()
	jobs.clear();job_index=0
	if is_instance_valid(game):displayed=snapshot()
	if is_instance_valid(received) and not keep_received:
		for child in received.get_children():child.free()
	if is_instance_valid(rover):rover.park();rover.set_enabled(false)

func duration() -> float:
	return DURATION+RECEIVING_TIME if unloading else DURATION

func timeline(at_elapsed: float) -> float:
	return clampf(DURATION-at_elapsed,-RECEIVING_TIME,DURATION) if unloading else clampf(at_elapsed,0,DURATION)

func receive_position() -> Vector3:
	var slot: int=jobs[job_index].slot if not jobs.is_empty() else 0
	return preload("res://src/hangar_services.gd").receiving_position(slot)

func receive_case() -> void:
	# Leave the actual transported case in the station's marked receiving bay.
	# This display lasts until the next handling cycle or departure; no save/economy write.
	var placed:=Node3D.new();received.add_child(placed);placed.transform=carrier.transform
	placed.add_child(case_visual.duplicate(0));placed.add_child(case_labels.duplicate(0))
	for label in placed.find_children("*","Label3D",true,false):label.visible=true
	var body:=StaticBody3D.new();body.collision_layer=17;body.collision_mask=0;placed.add_child(body)
	var shape: CollisionShape3D=carrier_shape.duplicate(0);shape.disabled=false;body.add_child(shape)

func gripping() -> bool:
	return unloading and not returning and elapsed==0 and grip_time<.45

func carry_height(time: float) -> float:
	return .12*minf(clampf((time+RECEIVING_TIME if unloading else time)/.5,0,1),clampf((DURATION-time)/.5,0,1))

func rover_at(time: float) -> Vector3:
	var p: Vector3=position_at(time)
	return Vector3(0,0,p.z) if time>=8.5 else p-Vector3.UP*carry_height(time)

func return_duration() -> float:
	return .55+head_duration()+absf(return_end-return_start)/1.7+rover_at(return_end).distance_to(return_tail)/2.5

func head_duration() -> float:
	return return_head.distance_to(rover_at(return_start))/2.5

func return_time(clock: float) -> float:
	return move_toward(return_start,return_end,maxf(0,clock-.55-head_duration())*1.7)

func return_position(clock: float) -> Vector3:
	if clock<.55+head_duration():return return_head.move_toward(rover_at(return_start),maxf(0,clock-.55)*2.5)
	var p: Vector3=rover_at(return_time(clock))
	var tail_clock: float=maxf(0,clock-.55-head_duration()-absf(return_end-return_start)/1.7)
	return p.move_toward(return_tail,tail_clock*2.5)

func start_return() -> void:
	if unloading:receive_case()
	var slot: int=jobs[job_index].slot
	displayed[slot]=committed[slot]
	display_manifest[slot]=after_manifest[slot].duplicate(true)
	returning=true;return_clock=0
	return_start=-RECEIVING_TIME if unloading else DURATION
	return_head=rover.position
	return_end=(.7 if job_index==jobs.size()-1 else 8.5) if unloading else 0.0
	return_tail=Vector3(28,FLOOR,0)
	if unloading and job_index<jobs.size()-1:return_tail=Vector3(0,0,homes[int(jobs[job_index+1].slot)].origin.z)
	carrier.visible=false;carrier_body.collision_layer=0;carrier_shape.set_deferred("disabled",true)
	sync_visibility()

func machinery_pose(time: float) -> void:

	# Ground transport, then a supported vertical lift, then the shared landing into the ship.
	if is_instance_valid(lift) and not lift_occupied() and not aligning:
		var height: float=lerpf(FLOOR,0,clampf((time-4.9)/1.2,0,1))
		# The empty platform returns after cargo clears it; unloading reverses this timeline.
		if time>8.0:height=lerpf(0,FLOOR,clampf((time-8.0)/.5,0,1))
		lift.position.y=height
	if is_instance_valid(transfer_gate) and not lift_occupied() and not aligning:
		var opening: float=minf(clampf((time-6.1)/.55,0,1),clampf((7.95-time)/.55,0,1))
		transfer_gate.position.y=1.3*opening
	var freight=game.ship.get_node("ShipBoarding/ShipFreight")
	if not lift_occupied() and not aligning:
		freight.entry_open=minf(smoothstep(3.8,4.25,time),1.0-smoothstep(4.9,5.4,time))
	freight.refresh_supports(1)

func pose() -> void:
	if not game.ship.get_node("ShipBoarding").is_deployed():return
	var time: float=return_time(return_clock) if returning else timeline(elapsed)
	machinery_pose(time)
	if returning:
		var base: Vector3=return_position(return_clock)
		rover.pose(base,position_at(return_start) if return_clock<.55 and not approaching else base+Vector3.UP*.02,false,clampf(1-return_clock/.55,0,1) if not approaching else 0)
		return
	carrier.position=position_at(time)
	# Omnidirectional transfer skid keeps its case orientation through the aisle.
	carrier.rotation=Vector3.ZERO
	rover.pose(rover_at(time),carrier.position,true,grip_time/.45 if gripping() else 1.0)
	try_origin()
	carrier.visible=not waiting_at_origin and not gripping()
	carrier_body.collision_layer=32 if carrier.visible else 0
	carrier_shape.set_deferred("disabled",not carrier.visible)
	sync_visibility()

func route() -> Array[Vector3]:
	var points: Array[Vector3]=PATH.duplicate()
	var slot: int=jobs[job_index].slot if not jobs.is_empty() else 0
	var target: Vector3=homes[slot].origin
	points[7]=Vector3(0,0,target.z)
	points[8]=Vector3(0,target.y,target.z)
	points[9]=target
	if unloading:
		var receipt: Vector3=receive_position()
		points[0]=Vector3(receipt.x,FLOOR,0)
		points.push_front(receipt)
	return points

func route_times() -> Array[float]:
	var times: Array[float]=TIMES.duplicate()
	if unloading:times.push_front(-RECEIVING_TIME)
	return times

func position_at(time: float) -> Vector3:
	var points: Array[Vector3]=route()
	var times: Array[float]=route_times()
	for i in range(points.size()-1):
		if time<=times[i+1] or i==points.size()-2:
			return points[i].lerp(points[i+1],clampf((time-times[i])/(times[i+1]-times[i]),0,1))+Vector3.UP*carry_height(time)
	return points.back()

func route_occupied(delta: float) -> bool:
	if returning:
		# Empty return travels the same corridor; sample all intervening bends.
		var samples: Array[Vector3]=[rover.position]
		var steps: int=maxi(1,int(ceil(delta/.08)))
		for i in range(1,steps+1):samples.append(return_position(return_clock+delta*i/steps))
		return crew_in_sweep(samples,Vector2(.75,.70))
	var next_time: float=timeline(elapsed+delta)
	var next: Vector3=position_at(next_time)
	# Sweep the actual rectangular footprint, expanded by the crew capsule.
	# A single 1.2 m circle unnecessarily blocked the off-aisle trade terminal.
	var centers: Array[Vector3]=[carrier.position,next]
	var rover_centers: Array[Vector3]=[rover_at(timeline(elapsed)),rover_at(next_time)]
	var current_time: float=timeline(elapsed)
	var points: Array[Vector3]=route()
	var times: Array[float]=route_times()
	for i in times.size():
		if times[i]>minf(current_time,next_time) and times[i]<maxf(current_time,next_time):
			centers.append(position_at(times[i]));rover_centers.append(rover_at(times[i]))
	# Forks bridge between the chassis and case; keep crew out of their sweep too.
	centers.append_array(rover_centers)
	return crew_in_sweep(centers,Vector2(.75,.70))

func crew_in_sweep(centers: Array[Vector3], half: Vector2) -> bool:
	var p: Vector3=game.player.position
	var low:=INF;var high:=-INF
	var sweep:=PackedVector2Array()
	for center in centers:
		low=minf(low,center.y);high=maxf(high,center.y)
		for offset in [Vector2(-half.x,-half.y),Vector2(half.x,-half.y),Vector2(half.x,half.y),Vector2(-half.x,half.y)]:
			sweep.append(Vector2(center.x,center.z)+offset)
	var hull: PackedVector2Array=Geometry2D.convex_hull(sweep)
	var point:=Vector2(p.x,p.z)
	var occupied:=Geometry2D.is_point_in_polygon(point,hull)
	for i in hull.size():
		occupied=occupied or Geometry2D.get_closest_point_to_segment(point,hull[i],hull[(i+1)%hull.size()]).distance_to(point)<.36
	return occupied and p.y<high+1.6 and p.y+1.8>low

func lift_occupied() -> bool:
	if not is_instance_valid(lift):return false
	var p: Vector3=lift.get_parent().get_parent().to_local(game.player.global_position)
	# Include the full crew capsule around the gate, not only its centre point.
	return p.x>5.0 and p.x<8.0 and absf(p.z)<1.75 and p.y>FLOOR-.2 and p.y<1.8

func reset_lift(delta: float) -> void:
	if is_instance_valid(transfer_gate):transfer_gate.position.y=move_toward(transfer_gate.position.y,0,delta*2.4)
	if is_instance_valid(lift) and transfer_gate.position.y<.01:lift.position.y=move_toward(lift.position.y,FLOOR,delta*1.4)
	var freight=game.ship.get_node("ShipBoarding/ShipFreight")
	freight.entry_open=move_toward(freight.entry_open,0,delta*2.4)
	freight.refresh_supports(1)

func set_waiting(value: bool) -> void:
	if value and not waiting_for_person and active:game.notify("货运让行 · 请让出通道")
	waiting_for_person=value
	if is_instance_valid(yield_notice):yield_notice.visible=value and active

func _process(delta: float) -> void:
	if is_instance_valid(game) and game.hud.menu.visible:return
	if game.flight.dock.is_empty():
		if active or received.get_child_count()>0:finish()
		rover.set_enabled(false)
		return
	if not game.ship.get_node("ShipBoarding").is_deployed():
		carrier_shape.set_deferred("disabled",true)
		carrier_body.collision_layer=0
		carrier.visible=false;rover.set_enabled(false);return
	if waiting_at_origin:
		try_origin()
		if waiting_at_origin:return
	carrier.visible=active and not returning and not gripping()
	carrier_body.collision_layer=32 if carrier.visible else 0
	carrier_shape.set_deferred("disabled",not carrier.visible)
	rover.set_enabled(active)
	# Presence interlock pauses moving machinery only if someone enters the freight lift.
	if lift_occupied():set_waiting(true);return
	if not active:
		rover.set_enabled(not crew_in_sweep([rover.position],Vector2(.75,.70)))
		set_waiting(false)
		reset_lift(delta)
		return
	if aligning:
		set_waiting(false);reset_lift(delta)
		aligning=absf(lift.position.y-FLOOR)>.001 or absf(transfer_gate.position.y)>.001
		return
	# Yield to a person in the next stretch of the shared route; never push the player.
	set_waiting(route_occupied(delta))
	if waiting_for_person:return
	if returning:
		return_clock+=delta;pose()
		if return_clock>=return_duration():
			if approaching:
				approaching=false;returning=false;elapsed=0;start_case();pose();return
			returning=false;job_index+=1
			if job_index>=jobs.size():
				var pending: Array[Dictionary]=queued.duplicate();finish(true);queued=pending
				if not queued.is_empty():start_request(queued.pop_front())
			else:elapsed=0;start_case();pose()
		return
	if gripping():grip_time=minf(.45,grip_time+delta);pose();return
	# Modal services do not create a second loading task; the visual may run behind them.
	if game.hud.menu.visible:return
	elapsed+=delta
	pose()
	if elapsed>=duration():
		start_return()
