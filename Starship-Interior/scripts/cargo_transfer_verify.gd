extends RefCounted
var t: SceneTree
func check(title: String, ok: bool, detail: String="") -> void:
	t.check("cargo transfer / "+title,ok,detail)

func run(harness: SceneTree) -> void:
	t=harness
	var g=t.game
	g.cargo_handling.finish()
	check("reset isolated campaign",g.mission.persist(g.mission.initial()))
	await t.new_game();g=t.game
	g.flight.set_physics_process(false);g.flight.set_process(false);g.cargo_handling.set_process(false)
	var initial_position: Vector3=g.player.position
	g.ship.get_node("ShipBoarding").update_deployment(true,0,true)
	if not g.orbit.external:t.key(KEY_V);await t.frames()
	await t.cockpit_controls()
	check("accept through dock controls",g.perform_dock_action("accept").ok)
	check("load through dock controls",g.perform_dock_action("load").ok)
	var h=g.cargo_handling
	var save_hash: String=FileAccess.get_sha256(g.mission.path)
	check("two standard contract pallets queued",h.jobs.size()==2 and h.jobs[0].slot==0 and h.jobs[1].slot==1)
	if h.jobs.size()!=2:return
	check("pending cargo absent before arrival",not g.ship.cargo_crates[0].visible and not g.ship.cargo_crates[1].visible and not g.ship.cargo_crates[2].visible)
	g.mission.changed.emit()
	check("manifest refresh does not reveal pending cargo",not g.ship.cargo_crates[0].visible and not g.ship.cargo_crates[1].visible)
	h.elapsed=2.4;h.pose();await t.frames(2)
	var hit:=KinematicCollision3D.new()
	var approach:=Transform3D(Basis.IDENTITY,h.carrier.position+Vector3(0,0,-2))
	check("crew capsule cannot walk through a waiting case",g.player.test_move(approach,Vector3(0,0,2),hit) and hit.get_collider()==h.carrier_body)
	var safe_position: Vector3=g.player.position
	g.player.position=h.carrier.position+Vector3(.81,0,.81)
	var paused_at: float=h.elapsed;h._process(.02)
	check("diagonal corner approach pauses before capsule overlap",h.elapsed==paused_at and h.waiting_for_person)
	g.player.position=safe_position
	var clear:=true;var failures: Array=[];var same_mesh:=true;var continuity:=true
	var frames: Array=[]
	var exporter=preload("res://scripts/boarding_animation_export.gd").new()
	var fixed: Array=[];var moving: Array[MeshInstance3D]=[]
	for mesh in g.find_children("*","MeshInstance3D",true,false):
		if not mesh.mesh or mesh.global_position.length()>35 or not mesh.layers&3:continue
		if h.is_ancestor_of(mesh):continue # Rebuilt for each case.
		var mobile: bool=g.ship.get_node("ShipBoarding/ShipFreight").is_ancestor_of(mesh) or g.ship.doors[1].is_ancestor_of(mesh)
		var cargo_mesh:=false
		for crate in g.ship.cargo_crates:cargo_mesh=cargo_mesh or crate.is_ancestor_of(mesh)
		if cargo_mesh:continue
		if mobile:moving.append(mesh)
		elif mesh.is_visible_in_tree():fixed.append_array(exporter.triangles(mesh))
	FileAccess.open(t.output_dir.path_join("cargo-static.json"),FileAccess.WRITE).store_string(JSON.stringify(fixed))
	for slot in 2:
		var source: Node3D=g.ship.cargo_crates[slot]
		var initial: Dictionary=h.case_visual.get_meta("payload_spec").duplicate(true)
		for step in 56:
			h.elapsed=minf(h.DURATION,step*.2);h.pose();g.flight.hangars.haven.update_gate(.2)
			g.ship.doors[1]._physics_process(.2)
			await t.frames(2)
			var q:=PhysicsShapeQueryParameters3D.new()
			q.shape=h.carrier_shape.shape;q.transform=h.carrier_shape.global_transform;q.collision_mask=17;q.margin=.001
			var hits: Array=g.get_world_3d().direct_space_state.intersect_shape(q)
			hits=hits.filter(func(hit):return not (str(hit.collider.get_path()).contains("WarehouseFloor/") and absf(h.carrier.position.y-h.FLOOR)<.0001))
			if not hits.is_empty():
				clear=false
				if failures.size()<8:failures.append([slot,h.elapsed,str(hits[0].collider.get_path()),str(hits[0].collider.global_position)])
			if slot==0 and step%2==0:
				var triangles: Array=[]
				var current: Array=moving.duplicate()
				for crate in g.ship.cargo_crates:current.append_array(crate.find_children("*","MeshInstance3D",true,false))
				for mesh in current:
					if mesh.is_visible_in_tree():triangles.append_array(exporter.triangles(mesh))
				for mesh in h.find_children("*","MeshInstance3D",true,false):
					if mesh.is_visible_in_tree():triangles.append_array(exporter.triangles(mesh))
				frames.append({"time":h.elapsed,"triangles":triangles})
		h.elapsed=h.DURATION;h.pose()
		same_mesh=same_mesh and h.case_visual.get_meta("payload_spec")==initial
		h._process(.001)
		var originals: Array=source.get_node("Payload").find_children("*","MeshInstance3D",true,false)
		var carried: Array=h.case_visual.find_children("*","MeshInstance3D",true,false)
		continuity=continuity and originals.size()==carried.size()
		for i in mini(originals.size(),carried.size()):
			continuity=continuity and originals[i].global_transform.is_equal_approx(carried[i].global_transform) and originals[i].mesh.get_aabb().is_equal_approx(carried[i].mesh.get_aabb())

		check("case %d stays in its bay after transfer" % (slot+1),g.ship.cargo_crates[slot].visible)
		if slot<1:check("next pending bay stays empty",not g.ship.cargo_crates[slot+1].visible)
		if h.returning:h._process(h.return_duration()+.01)
	check("full sized cases clear both occupied standard rack routes",clear,str(failures))
	check("same mesh and size throughout transfer",same_mesh)
	check("moving and seated cases meet with no transform jump",continuity)
	check("all cases settle without second inventory or credit write",not h.active and FileAccess.get_sha256(g.mission.path)==save_hash)
	h.begin(false,[0,0,0,0])
	for tick in 1600:
		if not h.active:break
		h._process(.05)
	check("default spawn to exterior loading completes without moving player",not h.active and not h.waiting_for_person and g.player.position.distance_to(initial_position)<.1)
	g.player.position=g.mission_props.STATIONS.contracts.point
	h.begin(false,[0,0,0,0])
	for tick in 1600:
		if not h.active:break
		h._process(.05)
	check("off-aisle trade terminal does not unnecessarily block loading",not h.active and not h.waiting_for_person)
	g.player.position=initial_position
	h.begin(false,[0,0,0,0]);h.elapsed=6.7;h.pose()
	var old_gate: float=h.transfer_gate.position.y;var old_lift: float=h.lift.position.y
	g.player.position=Vector3(5.25,0,0)
	h.begin(false,[0,0,0,0])
	check("new transaction does not snap raised lift or open gate",h.aligning and is_equal_approx(h.transfer_gate.position.y,old_gate) and is_equal_approx(h.lift.position.y,old_lift))
	h._process(.1)
	check("reset interlock includes capsule straddling gate edge",h.waiting_for_person and is_equal_approx(h.transfer_gate.position.y,old_gate) and h.elapsed==0)
	g.player.position=initial_position;h._process(.05)
	check("empty mechanism closes smoothly before lowering",h.transfer_gate.position.y<old_gate and h.transfer_gate.position.y>0 and is_equal_approx(h.lift.position.y,old_lift))
	for tick in 50:
		if not h.aligning:break
		h._process(.05)
	check("queued loading resumes automatically after reset",not h.aligning and is_equal_approx(h.lift.position.y,h.FLOOR) and h.elapsed==0)
	h.finish()
	g.player.position=Vector3(28,h.FLOOR,0);h.begin(false,[0,0,0,0]);await t.frames(2)
	check("occupied warehouse origin never spawns a solid case into crew",h.waiting_at_origin and not h.carrier.visible and h.carrier_body.collision_layer==0 and h.carrier_shape.disabled)
	g.player.position=initial_position;h._process(.05);await t.frames(2)
	check("origin clearance resumes shipment without extra input",not h.waiting_at_origin and h.carrier.visible and h.carrier_body.collision_layer==32)
	h.finish()
	var at: Vector3=h.homes[0].origin
	g.player.position=Vector3(at.x+.88,0,at.z);h.begin(true);await t.frames(2)
	check("unloading preserves stationary case until adjacent crew clears",h.waiting_at_origin and g.ship.cargo_crates[0].visible and h.carrier_body.collision_layer==0)
	g.player.position=initial_position;h._process(.5);await t.frames(2)
	check("unload body activates only after origin is clear",not h.waiting_at_origin and not g.ship.cargo_crates[0].visible and h.carrier_body.collision_layer==32)
	h.finish()
	var secured: bool=g.mission.data.secured;g.mission.data.secured=false;g.mission_props.sync();h.begin(false,[0,0,0,0])
	var no_webbing:=true
	for mesh in h.case_visual.find_children("*","MeshInstance3D",true,false):no_webbing=no_webbing and mesh.material_override!=g.ship.materials.cargo_webbing
	check("legacy unsecured straps keep visibility throughout transfer",no_webbing)
	check("case nameplates travel with the original geometry",h.case_visual.find_children("*","Label3D",true,false).size()==1 and h.manifest_notice.text.contains("8 U"))

	h.finish();g.mission.data.secured=secured;g.mission_props.sync()
	FileAccess.open(t.output_dir.path_join("cargo-motion.json"),FileAccess.WRITE).store_string(JSON.stringify({"source":"actual cargo_handling poses and scene meshes","frames":frames,"duration":h.DURATION}))
	# A new transaction supersedes only presentation. Both commits remain authoritative.
	var before: Array=h.snapshot()
	g.mission.data.economy.hold.water.units=4;g.mission_props.sync()
	h.begin(false,before)
	check("self trade queues only its own bay",h.jobs.size()==1 and h.jobs[0].slot==3 and g.ship.cargo_crates[0].visible and g.ship.cargo_crates[1].visible and not g.ship.cargo_crates[2].visible)
	h.elapsed=5.5;h.pose()
	var partial: Array=h.snapshot();g.mission.data.economy.hold.water.units=2;g.mission_props.sync();h.begin(true,partial)
	check("partial sale animates only removed quantity",h.jobs.size()==1 and h.jobs[0].units==2 and h.unloading)
	h.finish()
	check("partial sale leaves remaining cargo visible",g.ship.cargo_crates[3].visible and h.snapshot()[3]==2)
	# Real expansion uprights/trays must also clear a full sized moving case.
	for module in g.ship.upgrade_art.modules.hold:g.ship.upgrade_art.set_installed(module,true)
	var racks_clear:=true
	for slot in [0,1,3]:
		var empty: Array=h.snapshot();empty[slot]=0
		h.begin(false,empty)
		for step in 18:
			h.elapsed=8.5+step*(h.DURATION-8.5)/17.0;h.pose()
			await t.frames(2)
			var q:=PhysicsShapeQueryParameters3D.new()
			q.shape=h.carrier_shape.shape;q.transform=h.carrier_shape.global_transform;q.collision_mask=17;q.margin=.001
			var hits: Array=g.get_world_3d().direct_space_state.intersect_shape(q)
			hits=hits.filter(func(hit):return not (str(hit.collider.get_path()).contains("WarehouseFloor/") and absf(h.carrier.position.y-h.FLOOR)<.0001))
			racks_clear=racks_clear and hits.is_empty()
		h.finish()
		for module in g.ship.upgrade_art.modules.hold:g.ship.upgrade_art.set_installed(module,true)
	check("all occupied floor pallet insertions clear installed expansion racks",racks_clear)
	check("presentation never changes disk",FileAccess.get_sha256(g.mission.path)==save_hash)
	check("restore isolated campaign",g.mission.persist(g.mission.initial()))
	await t.new_game()
