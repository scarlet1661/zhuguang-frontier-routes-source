extends RefCounted
var t: SceneTree
func check(title: String, ok: bool, detail: String="") -> void:
	t.check("cargo unload / "+title,ok,detail)

func run(harness: SceneTree) -> void:
	t=harness
	var g=t.game
	g.cargo_handling.finish()
	check("isolated campaign reset",g.mission.persist(g.mission.initial()))
	check("contract loaded",g.mission.act("accept").ok and g.mission.act("load").ok)
	var dest: String=g.mission.data.destination
	var point: Vector3=g.mission.PORTS[dest].point
	check("docked arrival saved",g.mission.save_flight({"dock":dest,"pos":[point.x,point.y,point.z],"yaw":0,"pitch":0}))
	await t.new_game();g=t.game
	g.flight.set_physics_process(false);g.flight.set_process(false);g.cargo_handling.set_process(false)
	g.ship.get_node("ShipBoarding").update_deployment(true,0,true)
	g.player.position=Vector3(0,0,-3.6)
	if not g.orbit.external:t.key(KEY_V);await t.frames()
	await t.cockpit_controls()
	var h=g.cargo_handling
	var hangar=g.flight.hangars[dest]
	var credits: int=g.mission.data.credits
	var net: int=g.mission.Economy.invoice(g.mission.data).net
	t.click(g.flight_ui.delivery);await t.frames(2)
	if h.approaching:h._process(h.return_duration()+.01)
	g.cargo_handling.grip_time=.45;g.cargo_handling.pose()
	check("one actual delivery click settles and queues two standard pallets",g.mission.data.stage=="settled" and g.mission.data.credits==credits+net and h.unloading and h.jobs.size()==2)
	if h.jobs.size()!=2:return
	var hash_after: String=FileAccess.get_sha256(g.mission.path)
	check("pending bays remain until their turn",not g.ship.cargo_crates[0].visible and g.ship.cargo_crates[1].visible and not g.ship.cargo_crates[2].visible)
	check("duplicate click cannot pay or restart",not g.perform_delivery().ok and h.job_index==0 and FileAccess.get_sha256(g.mission.path)==hash_after)
	var exporter=preload("res://scripts/boarding_animation_export.gd").new()
	var fixed: Array=[];var moving: Array[MeshInstance3D]=[];var frames: Array=[]
	for mesh in g.find_children("*","MeshInstance3D",true,false):
		if not mesh.mesh or mesh.global_position.length()>35 or not mesh.layers&3:continue
		if h.is_ancestor_of(mesh):continue
		var mobile: bool=g.ship.get_node("ShipBoarding/ShipFreight").is_ancestor_of(mesh) or g.ship.doors[1].is_ancestor_of(mesh) or hangar.warehouse_door.is_ancestor_of(mesh)
		var cargo_mesh:=false
		for crate in g.ship.cargo_crates:cargo_mesh=cargo_mesh or crate.is_ancestor_of(mesh)
		if cargo_mesh:continue
		if mobile:moving.append(mesh)
		elif mesh.is_visible_in_tree():fixed.append_array(exporter.triangles(mesh))
	FileAccess.open(t.output_dir.path_join("unload-static.json"),FileAccess.WRITE).store_string(JSON.stringify(fixed))
	var clear:=true;var supported:=true;var continuity:=true;var failures: Array=[]
	for slot in 2:
		h.grip_time=.45
		for step in 66:
			h.elapsed=minf(h.duration(),step*.2);h.pose();hangar.update_gate(.2);g.ship.doors[1]._physics_process(.2)
			await t.frames(2)
			var q:=PhysicsShapeQueryParameters3D.new()
			q.shape=h.carrier_shape.shape;q.transform=h.carrier_shape.global_transform;q.collision_mask=17;q.margin=.001
			var hits: Array=g.get_world_3d().direct_space_state.intersect_shape(q)
			hits=hits.filter(func(hit):return not (str(hit.collider.get_path()).contains("WarehouseFloor/") and absf(h.carrier.position.y-h.FLOOR)<.0001))
			if not hits.is_empty():
				clear=false
				if failures.size()<6:failures.append([slot,h.elapsed,str(hits[0].collider.get_path())])
			var timeline: float=h.timeline(h.elapsed)
			if timeline>4.9 and timeline<6.1:supported=supported and is_equal_approx(h.lift.position.y,h.rover.position.y) and is_equal_approx(h.carrier.position.y-h.rover.position.y,.12)
			if slot==0 and step%2==0:
				var triangles: Array=[]
				var current: Array=moving.duplicate()
				for crate in g.ship.cargo_crates:current.append_array(crate.find_children("*","MeshInstance3D",true,false))
				for mesh in current:
					if mesh.is_visible_in_tree():triangles.append_array(exporter.triangles(mesh))
				for mesh in h.find_children("*","MeshInstance3D",true,false):
					if mesh.is_visible_in_tree():triangles.append_array(exporter.triangles(mesh))
				frames.append({"time":h.elapsed,"triangles":triangles})
		h.elapsed=h.duration();h.pose()
		var end: Transform3D=h.carrier.transform
		h._process(.001);await t.frames(2)
		check("batch %d remains in warehouse receiving bay"%(slot+1),h.received.get_child_count()==slot+1 and h.received.get_child(slot).is_visible_in_tree())
		continuity=continuity and h.received.get_child(slot).transform.is_equal_approx(end)
		check("removed ship bay stays empty",not g.ship.cargo_crates[slot].visible)
		if h.returning:h._process(h.return_duration()+.01)
	check("both routes clear actual ship lift door warehouse and prior cases",clear,str(failures))
	check("lowering case stays on lift",supported)
	check("warehouse placement preserves exact case pose",continuity)
	check("unloading finishes without second economy write",not h.active and h.received.get_child_count()==2 and FileAccess.get_sha256(g.mission.path)==hash_after)
	for tick in 12:hangar.update_gate(.1)
	check("warehouse closes after last receipt",hangar.warehouse_open==0)
	# Personnel must not be hit at warehouse receiving corners or on the freight lift.
	h.begin(true,[4,0,0,0]);h.elapsed=h.DURATION-.7;h.pose()
	var safe: Vector3=g.player.position;g.player.position=h.receive_position()
	var at: float=h.elapsed;h._process(2.7)
	check("person in receiving bay pauses cargo before insertion",h.waiting_for_person and h.elapsed==at and h.received.get_child_count()==0)
	g.player.position=safe;h._process(2.7)
	if h.returning:h._process(h.return_duration()+.01)
	check("receiving resumes automatically when clear",not h.active and h.received.get_child_count()==1)
	# Fourth bay is self trade; a partial sale must preserve the balance in the hold.
	g.mission.data.economy.hold.water.units=4;g.mission_props.sync()
	var before: Array=h.snapshot();g.mission.data.economy.hold.water.units=2;g.mission_props.sync();h.begin(true,before)
	h.elapsed=h.duration();h.pose();h._process(.001)
	if h.returning:h._process(h.return_duration()+.01)
	check("partial self trade ends in fourth receiving bay with remainder onboard",h.received.get_child_count()==1 and h.received.get_child(0).position.is_equal_approx(preload("res://src/hangar_services.gd").receiving_position(3)) and g.ship.cargo_crates[3].visible and h.snapshot()[3]==2)
	FileAccess.open(t.output_dir.path_join("unload-motion.json"),FileAccess.WRITE).store_string(JSON.stringify({"source":"actual unload scene geometry and runtime poses","frames":frames,"duration":h.duration()}))
	# Restore persisted authoritative settlement, then test interruption through real client UI.
	await t.new_game();g=t.game;h=g.cargo_handling
	g.flight.set_physics_process(false);g.flight.set_process(false);h.set_process(false)
	check("reload preserves settlement with no replay or received duplicates",g.mission.data.stage=="settled" and not h.active and h.received.get_child_count()==0 and g.mission.data.credits==credits+net)
	g.ship.get_node("ShipBoarding").update_deployment(true,0,true)
	g.player.position=Vector3(0,0,-3.6)
	if not g.orbit.external:t.key(KEY_V);await t.frames()
	await t.cockpit_controls()
	check("open actual dock market",g.open_dock_services("market"))
	var bought: Dictionary=g.perform_commerce("trade",g.mission.Economy.quote(g.mission.data,"water",4,true))
	check("real dock purchase succeeds",bought.ok,str(bought))
	h.finish();h.begin(true,h.snapshot())
	check("explicit unchanged manifest never fabricates unloading",not h.active and h.received.get_child_count()==0 and g.ship.cargo_crates[3].visible)
	check("real partial sale succeeds",g.perform_commerce("trade",g.mission.Economy.quote(g.mission.data,"water",2,false)).ok and h.active and h.jobs.size()==1 and h.jobs[0].units==2)
	if h.approaching:h._process(h.return_duration()+.01)
	h.grip_time=.45
	var sold_hash: String=FileAccess.get_sha256(g.mission.path)
	h.elapsed=.8;h.pose();await t.frames(2)
	check("partial sale remainder visible after departing case clears bay",g.ship.cargo_crates[3].visible and h.snapshot()[3]==2 and h.carrier.visible)
	g.mission.changed.emit()
	check("manifest refresh retains partial remainder and active carrier",g.ship.cargo_crates[3].visible and h.active)
	# Run actual engine process callbacks for an entire outgoing batch.
	g.flight.set_process(true);h.elapsed=0;h.pose();h.set_process(true)
	for tick in 1600:
		if not h.active:break
		g.flight.hangars[dest].update_gate(.025)
		await t.create_timer(.025).timeout
	h.set_process(false);g.flight.set_process(false)
	check("real frame callbacks complete fourth bay sale with no extra write",not h.active and h.received.get_child_count()==1 and FileAccess.get_sha256(g.mission.path)==sold_hash)
	var sold_credits: int=g.mission.data.credits
	check("second sale starts new cycle without duplicate receipts",g.perform_commerce("trade",g.mission.Economy.quote(g.mission.data,"water",1,false)).ok and h.active and h.received.get_child_count()==0)
	if h.approaching:h._process(h.return_duration()+.01)
	h.grip_time=.45
	var second_credits: int=g.mission.data.credits
	check("second sale pays only its transaction",second_credits>sold_credits and h.jobs.size()==1 and h.jobs[0].units==1 and h.snapshot()[3]==1)
	# Keep one deposited case while another is still moving, then depart.
	h.elapsed=h.duration();h.pose();h._process(.001)
	h.begin(true,[8,4,0,1,0]);h.elapsed=h.duration();h.pose();h._process(.001)
	check("received and returning rover both exist before actual departure",h.active and h.returning and h.rover.visible and h.received.get_child_count()==1)
	# The free route selector uses the normal mission transaction and launch button.
	t.key(KEY_ESCAPE);await t.frames();await t.cockpit_controls()
	t.click(g.flight_ui.route_buttons.haven);await t.frames();t.click(g.flight_ui.launch);await t.frames()
	check("one click travel clears received cargo without clawback",g.flight.cruise and not h.active and h.received.get_child_count()==0 and g.mission.data.credits==second_credits)
	check("restore isolated campaign",g.mission.persist(g.mission.initial()))
	await t.new_game()
