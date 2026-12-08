extends RefCounted
## GAME-010: real CharacterBody3D travel. Ground start per independent case, no route teleports.
var t: SceneTree
var ship: Node3D
var player: CharacterBody3D
var frame_index:=0
var previous_position:=Vector3.ZERO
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
	var current: Vector3=position()
	output.frames.append({"frame":frame_index,"route":label,"mode":mode,"position":xyz(current),"actual_delta_m":xyz(current-previous_position),"physics_delta_s":player.get_physics_process_delta_time(),"physics_ticks_per_second":Engine.physics_ticks_per_second,"time_scale":Engine.time_scale,"target":xyz(target),"requested_world_direction":xyz(player.test_direction),"velocity":xyz(player.velocity),"on_floor":player.is_on_floor(),"on_wall":player.is_on_wall(),"floor_normal":xyz(player.get_floor_normal()),"contacts":contacts})
	previous_position=current
	frame_index+=1

func hold(label: String, count: int=18) -> void:
	player.test_direction=Vector3.ZERO
	for i in count:
		await t.physics_frame
		record(label,"stop",position())

func begin_case(label: String, bottom: Vector3) -> void:
	# An earlier genuine trap must not prevent a separate midpoint investigation.
	# This is the only placement for this case, on open hangar ground, never on
	# a stair, a failing point or a successful endpoint. Every approach is walked.
	player.set_physics_process(false)
	player.global_position=ship.to_global(bottom+Vector3.UP*.03)
	player.velocity=Vector3.ZERO;player.test_direction=Vector3.ZERO
	previous_position=position()
	output.initial_placements+=1
	output.initializations.append({"case":label,"frame":frame_index,"position":xyz(position()),"purpose":"independent case ground start only"})
	player.set_physics_process(true)
	await hold(label+" / initial floor settle")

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

func slope_stability(bottom: Vector3, middle: Vector3) -> void:
	await begin_case("released input slope stability",bottom)
	if not await route("slope stability actual approach",[bottom,middle]):return
	if not output.routes[-1].passed:return
	# route() already released input for 18 frames, allowing real deceleration.
	var settled: Vector3=position()
	var maximum_drift:=0.0
	for i in 60:
		player.test_direction=Vector3.ZERO
		await t.physics_frame
		record("released input slope stability","stationary_on_slope",middle)
		maximum_drift=maxf(maximum_drift,position().distance_to(settled))
	check("released input remains stable on slope after deceleration",maximum_drift<=.02 and player.is_on_floor(),JSON.stringify({"start":xyz(settled),"end":xyz(position()),"max_drift_m":maximum_drift,"frames":60}))

func solid_rail_guard(boarding: Node3D, bottom: Vector3, side: float, floor_y: float, ramp: AABB, radius: float) -> void:
	var grip: MeshInstance3D=null
	for rail in boarding.rail_sets:
		if signf(float(rail.x))==side and boarding.lower.is_ancestor_of(rail.grip):grip=rail.grip;break
	var label: String=("left" if side<0 else "right")+" actual solid handrail boundary"
	if grip==null:check(label,false,"actual lower grip missing");return
	var bounds: AABB=ship.global_transform.affine_inverse()*grip.global_transform*grip.mesh.get_aabb()
	var z: float=bounds.get_center().z-.18
	var point:=Vector3(bottom.x,lerpf(floor_y,ramp.end.y,(z-ramp.position.z)/(ramp.end.z-ramp.position.z)),z)
	await begin_case(label,bottom)
	if not await route(label+" / real approach",[bottom,point]):return
	if not output.routes[-1].passed:return
	var start: Vector3=position()
	var within_span: bool=start.z>bounds.position.z+.035 and start.z<bounds.end.z-.035
	var inner_face: float=bounds.position.x if side>0 else bounds.end.x
	var maximum_outward: float=side*(start.x-inner_face)
	var touched:=false
	for i in 45:
		player.test_direction=ship.global_basis*Vector3(side,0,0)
		await t.physics_frame
		record(label,"push_against_actual_solid_rail",point)
		maximum_outward=maxf(maximum_outward,side*(position().x-inner_face))
		for j in player.get_slide_collision_count():
			var body: Object=player.get_slide_collision(j).get_collider()
			if body is Node and grip.is_ancestor_of(body):touched=true
	await hold(label+" / release")
	check(label+" stops sustained outward movement",within_span and touched and maximum_outward<=-radius+.01,JSON.stringify({"actual_grip":str(grip.get_path()),"grip_z":[bounds.position.z,bounds.end.z],"inner_face_x":inner_face,"start":xyz(start),"end":xyz(position()),"within_real_grip_span":within_span,"actual_grip_contact":touched,"furthest_center_from_inner_face_signed":maximum_outward,"radius":radius}))
	await route(label+" / real inward withdrawal",[Vector3(bottom.x,position().y,position().z),bottom])

func fixture_box(root: Node3D, name: String, at: Vector3, size: Vector3) -> StaticBody3D:
	var body:=StaticBody3D.new();body.name=name;body.collision_layer=1;body.collision_mask=0;root.add_child(body);body.position=at
	var shape:=CollisionShape3D.new();var box:=BoxShape3D.new();box.size=size;shape.shape=box;body.add_child(shape)
	return body

func wall_and_low_ceiling(radius: float) -> void:
	# Isolated synthetic geometry far above all production geometry. Only this
	# component owns it; retain the actual unchanged player and collision mask.
	var fixture:=Node3D.new();fixture.name="StairAccessCollisionFixture";t.game.add_child(fixture)
	fixture.global_transform=ship.global_transform*Transform3D(Basis.IDENTITY,Vector3(0,100,0))
	fixture_box(fixture,"Floor",Vector3(0,-.20,0),Vector3(8,.40,8))
	var wall: StaticBody3D=fixture_box(fixture,"Wall",Vector3(1.8,1,0),Vector3(.20,2,6))
	var ceiling: StaticBody3D=fixture_box(fixture,"LowCeiling",Vector3(0,1.7,-2),Vector3(2.5,.20,2))
	for spec in [{"label":"solid wall","start":Vector3(0,100,1),"direction":Vector3.RIGHT,"body":wall},{"label":"low ceiling opening","start":Vector3(0,100,.4),"direction":Vector3.FORWARD,"body":ceiling}]:
		await begin_case(spec.label,spec.start)
		var touched:=false;var maximum_x: float=-INF;var minimum_z:=INF;var minimum_y:=INF;var maximum_y: float=-INF
		for i in 90:
			player.test_direction=ship.global_basis*spec.direction
			await t.physics_frame
			record(spec.label,"sustained_input_against_real_obstacle",spec.start)
			var point: Vector3=position();maximum_x=maxf(maximum_x,point.x);minimum_z=minf(minimum_z,point.z);minimum_y=minf(minimum_y,point.y);maximum_y=maxf(maximum_y,point.y)
			for j in player.get_slide_collision_count():
				if player.get_slide_collision(j).get_collider()==spec.body:touched=true
		await hold(spec.label+" / release")
		var blocked: bool=maximum_x<=1.70-radius+.02 if spec.body==wall else minimum_z>=-1.002
		check(spec.label+" remains blocking under sustained actual movement",touched and blocked and minimum_y>=99.94 and maximum_y<=100.05,JSON.stringify({"actual_obstacle_contact":touched,"max_x":maximum_x,"min_z":minimum_z,"min_y":minimum_y,"max_y":maximum_y,"end":xyz(position())}))
		await route(spec.label+" / actual withdrawal",[spec.start])
	player.test_direction=Vector3.ZERO;player.set_physics_process(false)
	fixture.free()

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
	output.fixture={"player_radius":radius,"player_height":height,"walk_bounds_min":xyz(bounds.position),"walk_bounds_max":xyz(bounds.end),"time_scale":1.0,"physics_ticks_per_second":Engine.physics_ticks_per_second,"offset_m":.25,"legacy_center_route_already_exists":true,"initial_position":xyz(bottom+Vector3.UP*.03),"placement_policy":"one hangar ground start per independent case; no stair or endpoint teleport"}
	output.fixture.configured_physics_engine=ProjectSettings.get_setting("physics/3d/physics_engine","DEFAULT")
	output.fixture.physics_server_class=PhysicsServer3D.get_class()
	output.initializations=[]
	Engine.time_scale=1.0
	g.flight.set_process(false);g.flight.set_physics_process(false)
	g.cargo_handling.set_process(false);g.cargo_handling.set_physics_process(false)
	player.testing=true;player.active=true
	var can_continue:=true
	for offset in [0.0,-.25,.25]:
		var shift:=Vector3(offset,0,0)
		var lane: String="center" if offset==0 else ("left usable offset" if offset<0 else "right usable offset")
		await begin_case(lane,bottom)
		var recovered: bool=await route(lane+" continuous up door and down",[bottom+shift,middle+shift,upper+shift,Vector3(center,0,0),Vector3(2.4,0,0),Vector3(center,0,0),upper+shift,middle+shift,bottom+shift,bottom],1)
		can_continue=can_continue and recovered
	await begin_case("midpoint stop and reverse",bottom)
	var mid_recovered: bool=await route("midpoint stop and reverse without completing ascent",[bottom+Vector3(-.25,0,0),middle+Vector3(-.25,0,0),bottom+Vector3(-.25,0,0),bottom],1)
	can_continue=can_continue and mid_recovered
	await begin_case("diagonal cross stair",bottom)
	var diagonal_recovered: bool=await route("diagonal cross stair up and back",[bottom+Vector3(-.25,0,0),middle+Vector3(.25,0,0),upper+Vector3(-.25,0,0),middle+Vector3(.25,0,0),bottom+Vector3(-.25,0,0),bottom],1)
	can_continue=can_continue and diagonal_recovered
	# Preserve the original near-post midpoint, and independently approach the
	# actual upper/lower rail gap reported by ART at z~-1.82 from the ground.
	var gap_z: float=-1.82
	var gap:=Vector3(center,lerpf(floor_y,bounds.end.y,(gap_z-bounds.position.z)/(bounds.end.z-bounds.position.z)),gap_z)
	output.fixture.rail_gap_target=xyz(gap)
	for probe in [{"name":"midpoint near rail post","point":middle},{"name":"upper lower rail gap","point":gap}]:
		for side in [-1.0,1.0]:
			var label: String=("left " if side<0 else "right ")+probe.name
			await begin_case(label,bottom)
			var recovered: bool=await rail_contact(label,side,bottom,probe.point)
			can_continue=can_continue and recovered
	check("no unrecoverable trap prevents remaining route attempts",can_continue)
	# Additional recovery risks; keep the original route assertions above intact.
	await slope_stability(bottom,middle)
	for side in [-1.0,1.0]:await solid_rail_guard(boarding,bottom,side,floor_y,bounds,radius)
	await wall_and_low_ceiling(radius)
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
