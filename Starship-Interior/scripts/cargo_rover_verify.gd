extends RefCounted
var t: SceneTree
var failures: Array=[]

func check(title: String, ok: bool, detail: String="") -> void:
	t.check("cargo rover / "+title,ok,detail)

func clear_geometry(h: Node3D, contact: Node3D=null) -> bool:
	var ok:=true
	for body in h.rover.bodies:
		var shape: CollisionShape3D=body.get_child(0)
		var q:=PhysicsShapeQueryParameters3D.new();q.shape=shape.shape;q.transform=shape.global_transform;q.collision_mask=17;q.margin=.001
		for hit in t.game.get_world_3d().direct_space_state.intersect_shape(q):
			# Forks are engaged in pockets when picking/releasing; the existing
			# case collider is a solid box and has no pocket-shaped cutouts.
			if contact!=null and contact.is_ancestor_of(hit.collider) and not h.rover.chassis.is_ancestor_of(body):continue
			ok=false
			if failures.size()<12:failures.append([h.unloading,h.job_index,h.elapsed,h.return_clock,str(body.get_path()),str(hit.collider.get_path()),str(hit.collider.global_position)])
	return ok

func run(harness: SceneTree) -> void:
	t=harness;var g=t.game
	g.cargo_handling.finish();check("isolated fixture",g.mission.persist(g.mission.initial()))
	check("contract fixture",g.mission.act("accept").ok and g.mission.act("load").ok)
	await t.new_game();g=t.game
	g.flight.set_process(false);g.flight.set_physics_process(false);g.cargo_handling.set_process(false)
	g.ship.get_node("ShipBoarding").update_deployment(true,0,true)
	g.player.position=Vector3(0,0,-3.6)
	var h=g.cargo_handling;var hangar=g.flight.hangars[g.flight.dock]
	g.mission.data.economy.hold.water.units=4;g.mission_props.sync()
	var clear:=true;var grounded:=true;var supported:=true;var wheels_turn:=false
	var returned:=true;var cycles:=0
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
	FileAccess.open(t.output_dir.path_join("rover-static.json"),FileAccess.WRITE).store_string(JSON.stringify(fixed))
	for reverse in [false,true]:
		h.begin(reverse,[] if reverse else [0,0,0,0]);h.aligning=false
		if reverse:
			h.start_request({"outbound":true,"before":h.snapshot(),"after":[0,0,0,0]});h.aligning=false
			var length: float=h.return_duration()
			var last: Vector3=h.rover.position;var continuous:=true
			for step in 61:
				h.return_clock=length*step/60.0;h.pose();hangar.update_gate(.2);g.ship.doors[1]._physics_process(.2)
				await t.frames(2)
				clear=clear_geometry(h) and clear
				continuous=continuous and h.rover.position.distance_to(last)<1.25;last=h.rover.position
				if step%5==0:frames.append(capture(h,moving,exporter,true,"approach",h.return_clock))
			h._process(.001)
			check("first unloading rover drives continuously from warehouse into ship",continuous and not h.approaching and h.gripping())
		for slot in 3:
			var bay: int=h.jobs[h.job_index].slot
			if reverse:
				for step in 16:
					h.grip_time=.45*step/15.0;h.pose();await t.frames(2)
					clear=clear_geometry(h,g.ship.cargo_crates[bay]) and clear
					if slot==0 and step%3==0:frames.append(capture(h,moving,exporter,true,"grip",h.grip_time))
			h.grip_time=.45
			for step in 36:
				h.elapsed=h.duration()*step/35.0;h.pose();hangar.update_gate(.2);g.ship.doors[1]._physics_process(.2)
				await t.frames(2)
				clear=clear_geometry(h) and clear
				var time: float=h.timeline(h.elapsed)
				if time>=8.5:grounded=grounded and absf(h.rover.position.y)<.001 and absf(h.rover.position.x)<.001
				if time>4.9 and time<6.1:grounded=grounded and absf(h.rover.position.y-h.lift.position.y)<.001
				supported=supported and h.rover.tool.global_position.distance_to(h.carrier.global_position)<.001
				wheels_turn=wheels_turn or h.rover.travel>1
				if slot==0 and step%2==0:frames.append(capture(h,moving,exporter,reverse,"loaded",h.elapsed))
			h._process(.001)
			var contact: Node3D=h.received.get_child(h.received.get_child_count()-1) if reverse else g.ship.cargo_crates[bay]
			var length: float=h.return_duration()
			for step in 24:
				h.return_clock=length*step/23.0;h.pose();hangar.update_gate(.2);g.ship.doors[1]._physics_process(.2)
				await t.frames(2)
				clear=clear_geometry(h,contact if h.return_clock<.56 else null) and clear
				returned=returned and not h.carrier.visible and h.rover.visible
				if slot==0 and step%2==0:frames.append(capture(h,moving,exporter,reverse,"empty",h.return_clock))
			var old_height: float=h.lift.position.y
			h._process(.001);cycles+=1
			grounded=grounded and absf(h.lift.position.y-old_height)<.001
		check("three standard pallets complete with automatic empty returns / "+str(reverse),not h.active and h.rover.position.is_equal_approx(Vector3(28,h.FLOOR,0)))
	check("all actual chassis guides forks and empty returns clear structures",clear,str(failures))
	check("wheelbase stays on floor or cargo lift while rack arms extend",grounded)
	check("load stays registered to lifting carriage throughout transport",supported)
	check("wheels roll with travel and empty vehicle returns visibly",wheels_turn and returned and cycles==6)
	# A person ahead of an empty rover pauses its return and wheel animation.
	h.begin(false,[0,0,0,0]);h.elapsed=h.duration();h.pose();h._process(.001)
	var previous_clock: float=h.return_clock;var wheel_rotation: float=h.rover.travel
	g.player.position=h.rover.position;h._process(.1)
	check("empty return yields to crew without wheel spin",h.waiting_for_person and h.return_clock==previous_clock and h.rover.travel==wheel_rotation)
	g.player.position=Vector3(0,0,-3.6);h._process(.1)
	check("empty return resumes without new operation",h.return_clock>previous_clock)
	h.finish();g.player.position=Vector3(28,h.FLOOR,0);h._process(.1)
	check("idle parking never creates a solid vehicle inside crew",not h.rover.visible and h.rover.bodies.all(func(b):return b.collision_layer==0))
	g.player.position=Vector3(0,0,-3.6);h._process(.1)
	check("idle rover remains at warehouse after traffic clears",h.rover.visible)
	# A new committed transaction queues presentation without moving the active rover.
	h.request(false,[0,0,0,0]);h.aligning=false;h.elapsed=3;h.pose()
	var location: Vector3=h.rover.position
	var disk: String=FileAccess.get_sha256(g.mission.path)
	h.request(true,[8,4,0,5,0])
	check("continuous transactions queue without teleporting active equipment",h.queued.size()==1 and h.rover.position==location and not h.unloading)
	for tick in 40:
		if not h.active:break
		h._process(h.return_duration()+.01 if h.returning else h.duration()+.01)
	check("queued shipment automatically completes without another economic write",not h.active and h.queued.is_empty() and FileAccess.get_sha256(g.mission.path)==disk)
	FileAccess.open(t.output_dir.path_join("rover-motion.json"),FileAccess.WRITE).store_string(JSON.stringify({"source":"actual rover load and empty return geometry","frames":frames}))
	check("restore isolated fixture",g.mission.persist(g.mission.initial()));await t.new_game()

func capture(h: Node3D, moving: Array[MeshInstance3D], exporter: RefCounted, reverse: bool, phase: String, clock: float) -> Dictionary:
	var triangles: Array=[]
	var current: Array=moving.duplicate()
	for crate in h.game.ship.cargo_crates:current.append_array(crate.find_children("*","MeshInstance3D",true,false))
	for mesh in current:
		if mesh.is_visible_in_tree():triangles.append_array(exporter.triangles(mesh))
	for mesh in h.find_children("*","MeshInstance3D",true,false):
		if mesh.is_visible_in_tree():triangles.append_array(exporter.triangles(mesh))
	return {"unload":reverse,"phase":phase,"time":clock,"rover":[h.rover.position.x,h.rover.position.y,h.rover.position.z],"triangles":triangles}
