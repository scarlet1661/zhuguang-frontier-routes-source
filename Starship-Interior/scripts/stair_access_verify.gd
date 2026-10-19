extends RefCounted
## GAME-010: real CharacterBody3D travel. One initial placement, no route teleports.
var t: SceneTree
var ship: Node3D
var player: CharacterBody3D
var frame_index:=0
var output: Dictionary={"schemaVersion":1,"coordinateSpace":"ship-local","gpuValidated":false,"routes":[],"frames":[],"initial_placements":0}

func check(title: String, ok: bool, detail: String="") -> void:
	t.check("stair access / "+title,ok,detail)

func xyz(value: Vector3) -> Array:
	return [value.x,value.y,value.z]

func position() -> Vector3:
	return ship.to_local(player.global_position)

func record(label: String, mode: String, target: Vector3) -> void:
	var contacts: Array=[]
	for i in player.get_slide_collision_count():
		var collision: KinematicCollision3D=player.get_slide_collision(i)
		var body: Object=collision.get_collider()
		contacts.append({"path":str(body.get_path()) if body is Node else str(body),"point":xyz(ship.to_local(collision.get_position())),"normal":xyz((ship.global_basis.inverse()*collision.get_normal()).normalized()),"depth":collision.get_depth()})
	output.frames.append({"frame":frame_index,"route":label,"mode":mode,"position":xyz(position()),"target":xyz(target),"requested_world_direction":xyz(player.test_direction),"velocity":xyz(player.velocity),"on_floor":player.is_on_floor(),"on_wall":player.is_on_wall(),"floor_normal":xyz(player.get_floor_normal()),"contacts":contacts})
	frame_index+=1

func hold(label: String, count: int=18) -> void:
	player.test_direction=Vector3.ZERO
	for i in count:
		await t.physics_frame
		record(label,"stop",position())

func walk(label: String, target: Vector3, mode: String="walk") -> Dictionary:
	var window: Vector3=position();var window_frame:=0
	var first_frame: int=frame_index
	for i in 300:
		var current: Vector3=position()
		var delta: Vector3=target-current;delta.y=0
		if delta.length()<.13 and absf(current.y-target.y)<.16:
			player.test_direction=Vector3.ZERO
			return {"passed":true,"target":xyz(target),"actual":xyz(current),"first_frame":first_frame,"last_frame":frame_index-1}
		player.test_direction=(ship.global_basis*delta.normalized()).normalized()
		await t.physics_frame
		record(label,mode,target)
		current=position()
		if current.y< -3.0:
			player.test_direction=Vector3.ZERO
			return {"passed":false,"reason":"fell below usable stair/floor","target":xyz(target),"actual":xyz(current),"first_frame":first_frame,"last_frame":frame_index-1}
		if i-window_frame>=30:
			var progress: float=Vector2(current.x-window.x,current.z-window.z).length()
			if progress<.015:
				player.test_direction=Vector3.ZERO
				return {"passed":false,"reason":"less than 15mm horizontal travel across 30 physics frames","target":xyz(target),"actual":xyz(current),"first_frame":first_frame,"last_frame":frame_index-1}
			window=current;window_frame=i
	player.test_direction=Vector3.ZERO
	return {"passed":false,"reason":"segment frame budget exhausted","target":xyz(target),"actual":xyz(position()),"first_frame":first_frame,"last_frame":frame_index-1}

func route(label: String, points: Array, stop_at: int=-1) -> bool:
	var row: Dictionary={"name":label,"passed":true,"segments":[],"recovery":[]}
	output.routes.append(row)
	var reached: Array=[position()]
	for i in points.size():
		var result: Dictionary=await walk(label,points[i])
		row.segments.append(result)
		if not result.passed:
			row.passed=false
			await hold(label+" / blocked stop")
			var recovered:=true
			# Withdraw through actually reached waypoints, never move the character
			# transform or assign a successful endpoint after a blocked segment.
			for j in range(reached.size()-1,-1,-1):
				var back: Dictionary=await walk(label,reached[j],"blocked_retreat")
				row.recovery.append(back)
				if not back.passed:recovered=false;break
			row.recovered=recovered
			check(label,false,JSON.stringify(row))
			return recovered
		reached.append(position())
		if i==stop_at:await hold(label+" / deliberate mid-stair stop")
	await hold(label+" / finish")
	row.recovered=true
	check(label,true,JSON.stringify(row))
	return true

func rail_contact(label: String, side: float, bottom: Vector3, middle: Vector3) -> bool:
	if not await route(label+" / reach midpoint",[bottom,middle]):return false
	if not output.routes[-1].passed:return true # Approach failed but real withdrawal succeeded; do not pretend contact happened.
	var before: Vector3=position()
	for i in 22:
		player.test_direction=(ship.global_basis*Vector3(side,0,.25)).normalized()
		await t.physics_frame
		record(label,"diagonal_toward_handrail",middle)
	await hold(label+" / release at handrail")
	output.routes.append({"name":label+" / contact diagnostic","before":xyz(before),"after":xyz(position()),"first_contact_is_not_automatically_failure":true})
	# A rail can correctly stop outward motion; it must allow inward withdrawal
	# and travel back down the same stair without jumping or shrinking the capsule.
	return await route(label+" / withdraw and return",[middle,bottom],0)

func run(harness: SceneTree) -> void:
	t=harness;ship=t.game.ship;player=t.game.player
	var g=t.game
	if DisplayServer.get_name()!="headless" or not "--logic-only" in OS.get_cmdline_user_args() or not g.auto_mode or not g.mission.path.begins_with("res://artifacts/"):
		check("approved isolated headless fixture",false);return
	var boarding=ship.get_node("ShipBoarding")
	if player.seated or g.orbit.external or g.flight.dock.is_empty() or not boarding.is_deployed():
		check("requires docked deployed walking fixture",false);return
	var saved: Dictionary={"transform":player.transform,"camera":player.camera.transform,"velocity":player.velocity,"active":player.active,"testing":player.testing,"test_direction":player.test_direction,"phase":player.phase,"physics":player.is_physics_processing(),"flight_process":g.flight.is_processing(),"flight_physics":g.flight.is_physics_processing(),"cargo_process":g.cargo_handling.is_processing(),"cargo_physics":g.cargo_handling.is_physics_processing(),"time_scale":Engine.time_scale}
	var door_saved: Array=[]
	for door in ship.doors:
		var panels: Array=[]
		for panel in door.panels:panels.append(panel.transform)
		door_saved.append({"node":door,"progress":door.progress,"opening":door.opening,"locked":door.locked,"service_open":door.service_open,"physics":door.is_physics_processing(),"panels":panels})
	var data: Dictionary=g.mission.data.duplicate(true);var token: String=g.mission.disk_token()
	var capsule: CapsuleShape3D=null
	for child in player.get_children():
		if child is CollisionShape3D and child.shape is CapsuleShape3D:capsule=child.shape;break
	if capsule==null:check("actual player capsule exists",false);return
	var radius: float=capsule.radius;var height: float=capsule.height
	var slope: ConvexPolygonShape3D=null;var slope_node: CollisionShape3D=null
	for child in boarding.walk.get_children():
		if child is CollisionShape3D and child.shape is ConvexPolygonShape3D:slope=child.shape;slope_node=child;break
	if slope==null:check("actual stair walking surface exists",false);return
	var bounds:=AABB();var first:=true
	for point in slope.points:
		var local: Vector3=ship.to_local(slope_node.to_global(point))
		if first:bounds=AABB(local,Vector3.ZERO);first=false
		else:bounds=bounds.expand(local)
	var center: float=bounds.get_center().x
	var floor_y: float=boarding.FLOOR
	var bottom:=Vector3(center,floor_y,bounds.position.z-.75)
	var middle:=Vector3(center,(floor_y+bounds.end.y)*.5,(bounds.position.z+bounds.end.z)*.5)
	var upper:=Vector3(center,bounds.end.y,bounds.end.z+.50)
	output.fixture={"player_radius":radius,"player_height":height,"walk_bounds_min":xyz(bounds.position),"walk_bounds_max":xyz(bounds.end),"time_scale":1.0,"offset_m":.25,"legacy_center_route_already_exists":true,"initial_position":xyz(bottom+Vector3.UP*.03)}
	Engine.time_scale=1.0
	g.flight.set_process(false);g.flight.set_physics_process(false)
	g.cargo_handling.set_process(false);g.cargo_handling.set_physics_process(false)
	player.set_physics_process(false);player.global_position=ship.to_global(bottom+Vector3.UP*.03)
	output.initial_placements=1
	player.velocity=Vector3.ZERO;player.testing=true;player.active=true;player.test_direction=Vector3.ZERO;player.set_physics_process(true)
	await hold("initial floor settle")
	var can_continue:=true
	for offset in [0.0,-.25,.25]:
		if not can_continue:break
		var shift:=Vector3(offset,0,0)
		var lane: String="center" if offset==0 else ("left usable offset" if offset<0 else "right usable offset")
		can_continue=await route(lane+" continuous up door and down",[bottom+shift,middle+shift,upper+shift,Vector3(center,0,0),Vector3(2.4,0,0),Vector3(center,0,0),upper+shift,middle+shift,bottom+shift,bottom],1)
	if can_continue:
		can_continue=await route("midpoint stop and reverse without completing ascent",[bottom+Vector3(-.25,0,0),middle+Vector3(-.25,0,0),bottom+Vector3(-.25,0,0),bottom],1)
	if can_continue:
		can_continue=await route("diagonal cross stair up and back",[bottom+Vector3(-.25,0,0),middle+Vector3(.25,0,0),upper+Vector3(-.25,0,0),middle+Vector3(.25,0,0),bottom+Vector3(-.25,0,0),bottom],1)
	if can_continue:can_continue=await rail_contact("left rail diagonal contact",-1,bottom,middle)
	if can_continue:can_continue=await rail_contact("right rail diagonal contact",1,bottom,middle)
	check("no unrecoverable trap prevents remaining route attempts",can_continue)
	player.test_direction=Vector3.ZERO;player.set_physics_process(false)
	player.transform=saved.transform;player.camera.transform=saved.camera;player.velocity=saved.velocity;player.active=saved.active;player.testing=saved.testing;player.test_direction=saved.test_direction;player.phase=saved.phase;player.set_physics_process(saved.physics)
	var doors_restored:=true
	for item in door_saved:
		var door: Node3D=item.node
		door.progress=item.progress;door.opening=item.opening;door.locked=item.locked;door.service_open=item.service_open;door.set_physics_process(item.physics)
		for i in door.panels.size():
			door.panels[i].transform=item.panels[i]
			doors_restored=doors_restored and door.panels[i].transform.is_equal_approx(item.panels[i])
	g.flight.set_process(saved.flight_process);g.flight.set_physics_process(saved.flight_physics)
	g.cargo_handling.set_process(saved.cargo_process);g.cargo_handling.set_physics_process(saved.cargo_physics)
	Engine.time_scale=saved.time_scale
	check("capsule and synthetic campaign are unchanged",is_equal_approx(capsule.radius,radius) and is_equal_approx(capsule.height,height) and g.mission.data==data and g.mission.disk_token()==token)
	check("player transform and original time scale are restored",player.transform.is_equal_approx(saved.transform) and is_equal_approx(Engine.time_scale,saved.time_scale))
	check("automatic pressure door state and panel poses are restored",doors_restored)
	output.frame_count=frame_index
	FileAccess.open(t.output_dir.path_join("stair-access.json"),FileAccess.WRITE).store_string(JSON.stringify(output,"\t"))
