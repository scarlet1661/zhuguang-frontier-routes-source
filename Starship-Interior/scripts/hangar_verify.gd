extends RefCounted
const H=preload("res://src/station_hangar.gd")
var t: SceneTree

func check(title: String, ok: bool, detail: String="") -> void:
	t.check("hangar / "+title,ok,detail)

func actual_lift_support() -> Dictionary:
	var g=t.game;var handling=g.cargo_handling
	var deck: MeshInstance3D=null
	for mesh in handling.lift.find_children("*","MeshInstance3D",true,false):
		if mesh.get_meta("lift_deck",false):deck=mesh;break
	if deck==null:return {"passed":false,"reason":"actual lift_deck missing"}
	var bounds: AABB=g.ship.global_transform.affine_inverse()*deck.global_transform*deck.mesh.get_aabb()
	var carrier: Vector3=g.ship.to_local(handling.carrier.global_position)
	var cargo: BoxShape3D=handling.carrier_shape.shape
	var centered: bool=absf(carrier.x-bounds.get_center().x)<.001
	var contained: bool=carrier.x-cargo.size.x*.5>=bounds.position.x and carrier.x+cargo.size.x*.5<=bounds.end.x and carrier.z-cargo.size.z*.5>=bounds.position.z and carrier.z+cargo.size.z*.5<=bounds.end.z
	var wheels: Array=[];var supported:=true
	for wheel in handling.rover.wheels:
		var tire: CylinderMesh=null
		for mesh in wheel.get_children():
			if mesh is MeshInstance3D and mesh.mesh is CylinderMesh:tire=mesh.mesh;break
		if tire==null:supported=false;continue
		var bottom: Vector3=g.ship.to_local(wheel.global_position)-Vector3.UP*tire.top_radius
		var query:=PhysicsRayQueryParameters3D.create(g.ship.to_global(bottom+Vector3.UP*.04),g.ship.to_global(bottom-Vector3.UP*.04),1)
		var hit: Dictionary=g.get_world_3d().direct_space_state.intersect_ray(query)
		var carries: bool=false;var path: String=""
		if not hit.is_empty():
			path=str(hit.collider.get_path())
			var delta: float=g.ship.to_local(hit.position).y-bottom.y
			var normal: Vector3=g.ship.global_basis.inverse()*hit.normal
			carries=deck.is_ancestor_of(hit.collider) and normal.y>.90 and delta>=-.002 and delta<=bounds.size.y+.002
		supported=supported and carries
		wheels.append({"bottom":str(bottom),"actual_radius":tire.top_radius,"hit":path,"supported_by_actual_deck":carries})
	return {"passed":centered and contained and supported and wheels.size()==handling.rover.wheels.size() and not wheels.is_empty(),"deck":str(deck.get_path()),"actual_deck_center_x":bounds.get_center().x,"carrier_x":carrier.x,"carrier_within_deck":contained,"wheels":wheels}

func export_mesh(tag: String) -> void:
	var rows: Array=[]
	for m in t.game.find_children("*","MeshInstance3D",true,false):
		if not m.is_visible_in_tree() or not m.mesh or not m.layers&2:continue
		if m.global_position.length()>250:continue
		var color:=Color("65706c")
		var mat: Material=m.material_override
		if mat is ShaderMaterial:
			var tint=mat.get_shader_parameter("tint")
			if tint is Color:color=tint
		elif mat is StandardMaterial3D:
			color=mat.albedo_color
			if mat.transparency!=BaseMaterial3D.TRANSPARENCY_DISABLED:continue
		for si in m.mesh.get_surface_count():
			var array: Array=m.mesh.surface_get_arrays(si)
			var verts: PackedVector3Array=array[Mesh.ARRAY_VERTEX]
			var ids: PackedInt32Array=array[Mesh.ARRAY_INDEX] if array[Mesh.ARRAY_INDEX]!=null else PackedInt32Array()
			var count: int=verts.size() if ids.is_empty() else ids.size()
			for i in range(0,count,3):
				var points: Array=[]
				for j in 3:
					var p: Vector3=m.global_transform*verts[i+j if ids.is_empty() else ids[i+j]]
					points.append([p.x,p.y,p.z])
				rows.append([points,[color.r,color.g,color.b]])
	FileAccess.open(t.output_dir.path_join("hangar-"+tag+".json"),FileAccess.WRITE).store_string(JSON.stringify(rows))

func run(harness: SceneTree) -> void:
	t=harness
	var g=t.game
	g.flight.set_physics_process(false)
	g.cargo_handling.set_process(false)
	g.player.position=Vector3(0,0,-3.6)
	t.key(KEY_V);await t.frames();await t.cockpit_controls()
	check("three stations each have enclosed hangar and gates",g.flight.hangars.size()==3 and g.flight.hangars.haven.leaves.size()==4)
	var hangar=g.flight.hangars.haven
	var legacy:=false
	for name in ["TelescopicBridge","BerthFoundation","ConcoursePlinth","DockShoulder","AftQuay"]:
		legacy=legacy or not g.find_children(name,"",true,false).is_empty()
	check("old outdoor apron concourse and long bridge are absent",not legacy)
	check("ship owns stairs and cargo lift; station has no freestanding gantry",g.ship.has_node("ShipBoarding/ShipFreight/CargoLift/Platform") and g.find_children("FreightDock","",true,false).is_empty())
	hangar.update_gate(0,true)
	check("parked gates close",hangar.aperture==0)
	var ray: PhysicsDirectSpaceState3D=g.get_world_3d().direct_space_state
	var enclosure:=true
	for direction in [Vector3.UP,Vector3.LEFT,Vector3.RIGHT,Vector3.FORWARD,Vector3.BACK]:
		var from:=Vector3(0,9,0)
		var hit: Dictionary=ray.intersect_ray(PhysicsRayQueryParameters3D.create(from,from+direction*100))
		enclosure=enclosure and not hit.is_empty()
	check("roof walls and closed gates enclose the berth",enclosure)
	var cameras_ok:=true
	var camera_clear:=true
	for azimuth in range(0,360,30):
		for height in [-1.25,.36,.69,1.25]:
			g.orbit.orbit_yaw=deg_to_rad(azimuth);g.orbit.elevation=height;g.orbit.distance=160;g.orbit.update_camera()
			var p: Vector3=g.orbit.camera.position
			cameras_ok=cameras_ok and absf(p.x)<=21.01 and absf(p.z)<=45.01 and p.y>=-.401 and p.y<=19.01
			var query:=PhysicsShapeQueryParameters3D.new();var sphere:=SphereShape3D.new();sphere.radius=.18
			query.shape=sphere;query.transform=Transform3D(Basis.IDENTITY,p);query.collision_mask=16
			camera_clear=camera_clear and ray.intersect_shape(query).is_empty()
	check("orbit camera remains inside hangar at all allowed angles",cameras_ok)
	check("orbit camera clears actual berth and hangar geometry",camera_clear)
	g.orbit.orbit_yaw=PI*.5;g.orbit.elevation=.69;g.orbit.distance=160;g.orbit.update_camera()
	var shoulder_point: Vector3=Geometry3D.get_closest_point_to_segment(g.orbit.camera.position,Vector3(23.7,17.8,0),Vector3(17.8,21.7,0))
	check("corner orbit clears folded shoulder beam",g.orbit.camera.position.distance_to(shoulder_point)>.45)
	g.orbit.orbit_yaw=-.68;g.orbit.elevation=.36;g.orbit.distance=31;g.orbit.update_camera()
	export_mesh("closed")
	g.flight.set_process(false)
	g.flight.dock="";g.flight.docking=true;g.flight.docking_port="haven";g.flight.space_position=Vector3(0,0,-20)
	g.flight.update_berths(g.ship.get_node("ShipBoarding").DURATION)
	check("stairs remain withdrawn while ship is still approaching",g.ship.get_node("ShipBoarding").extension==0 and g.ship.doors[1].locked)
	g.flight.dock="haven";g.flight.docking=false;g.flight.space_position=Vector3.ZERO
	g.flight.update_berths(.1)
	check("airlock remains locked until landing is in place",g.ship.doors[1].locked and not g.ship.get_node("ShipBoarding").is_deployed())
	g.flight.update_berths(g.ship.get_node("ShipBoarding").DURATION)
	check("stopped ship receives landing and unlocks airlock automatically",not g.ship.doors[1].locked and g.ship.get_node("ShipBoarding").is_deployed())
	await preload("res://scripts/boarding_verify.gd").new().run(t,self)
	g.player.position=Vector3(26,-1.635,0);hangar.update_gate(1)
	check("warehouse presence sensor opens without a transaction",hangar.warehouse_open==1)
	hangar.update_gate(3)
	check("warehouse stays open while occupied without cargo animation",hangar.warehouse_open==1)
	g.player.position=Vector3(23.8,-1.635,0);hangar.update_gate(1)
	check("warehouse threshold sensor prevents closing on player",hangar.warehouse_open==1)
	g.player.position=Vector3(0,0,-3.6);hangar.update_gate(1)
	check("empty warehouse closes after visitor leaves",hangar.warehouse_open==0)
	await t.frames(3)
	check("closed lift gate protects platform edge",not g.get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(Vector3(4.8,1,0),Vector3(6,1,0),1)).is_empty())
	# Actual GUI commit, then inspect the cosmetic animation without touching OS input.
	t.click(g.flight_ui.orders);await t.frames()
	await t.action("accept");await t.action("load");await t.frames()
	check("loading closes remote menu and starts carrier",not g.mission_ui.panel.visible and g.cargo_handling.active and g.cargo_handling.carrier.visible)
	check("committed load is valid before animation ends",g.mission.data.stage=="rendezvous" and g.mission.valid(g.mission.data))
	var before: String=FileAccess.get_sha256(g.mission.path)
	g.player.position=Vector3(-12,-1.635,8);g.flight.start_journey()
	check("cannot launch while player is outside on hangar floor",g.flight.dock=="haven" and not g.flight.cruise)
	g.player.position=Vector3(3.2,0,0);g.flight.start_journey()
	check("cannot depart with player capsule straddling airlock",g.flight.dock=="haven" and not g.flight.cruise)
	g.player.position=Vector3(0,0,-3.6)
	g.cargo_handling.elapsed=2.4;g.cargo_handling.pose()
	hangar.update_gate(1)
	check("carrier leaves side warehouse along floor",g.cargo_handling.carrier.position.x>7.3 and g.cargo_handling.carrier.position.x<24 and is_equal_approx(g.cargo_handling.rover.position.y,-1.635) and hangar.warehouse_open==1)
	await t.frames(3)
	check("open warehouse aperture has no leftover structural pillar",g.get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(Vector3(22,0,0),Vector3(29,0,0),17)).is_empty())
	g.cargo_handling.elapsed=5.5;g.cargo_handling.pose()
	await t.frames(2)
	var lift_support: Dictionary=actual_lift_support()
	check("cargo lift physically supports the vertical transfer",lift_support.passed and absf(g.cargo_handling.rover.position.y-g.cargo_handling.lift.position.y)<.001 and g.cargo_handling.lift.position.y> -1.635 and g.cargo_handling.lift.position.y<0,JSON.stringify(lift_support))
	for i in 15:g.ship.doors[1]._physics_process(.1)
	check("loading opens actual boarding door",g.ship.doors[1].progress>.99)
	g.player.position=Vector3(6.35,-1.635,0)
	var paused_at: float=g.cargo_handling.elapsed
	g.cargo_handling._process(.2)
	check("freight lift presence interlock pauses motion",g.cargo_handling.elapsed==paused_at)
	g.player.position=Vector3(0,0,-3.6)
	export_mesh("loading")
	var cargo_clear:=true;var cargo_hits: Array=[]
	for tick in range(0,56):
		g.cargo_handling.elapsed=tick*.2;g.cargo_handling.pose();hangar.update_gate(.2)
		await t.frames(2)
		var query:=PhysicsShapeQueryParameters3D.new();var cargo_shape:=BoxShape3D.new();cargo_shape.size=Vector3(.95,1.07,1.1)
		query.shape=cargo_shape;query.collision_mask=17;query.margin=.001
		query.transform=g.cargo_handling.carrier.global_transform*Transform3D(Basis.IDENTITY,Vector3(0,.5575,0))
		var hits: Array=g.get_world_3d().direct_space_state.intersect_shape(query)
		if not hits.is_empty() and cargo_hits.size()<6:cargo_hits.append([tick*.2,str(hits[0].collider.get_path()),str(hits[0].collider.global_position)])
		cargo_clear=cargo_clear and hits.is_empty()
	check("warehouse lift and airlock cargo route clears physical structure",cargo_clear,str(cargo_hits))
	var gate_clear:=true;var guard_clear:=true
	for reverse in [false,true]:
		g.cargo_handling.unloading=reverse
		for tick in 106:
			var timeline: float=6.0+tick*.02
			g.cargo_handling.elapsed=g.cargo_handling.DURATION-timeline if reverse else timeline
			g.cargo_handling.pose();hangar.update_gate(.02);await t.frames(2)
			var q:=PhysicsShapeQueryParameters3D.new();var box:=BoxShape3D.new();box.size=Vector3(.95,1.07,1.1)
			q.shape=box;q.collision_mask=17;q.margin=.001
			q.transform=g.cargo_handling.carrier.global_transform*Transform3D(Basis.IDENTITY,Vector3(0,.5575,0))
			gate_clear=gate_clear and g.get_world_3d().direct_space_state.intersect_shape(q).is_empty()
			for guard in g.cargo_handling.lift.find_children("*","MeshInstance3D",true,false):
				if not guard.get_meta("lift_guard",false) and not guard.get_meta("lift_deck",false):continue
				var guard_query:=PhysicsShapeQueryParameters3D.new()
				guard_query.shape=guard.get_child(0).get_child(0).shape;guard_query.transform=guard.global_transform;guard_query.collision_mask=17
				for hit in g.get_world_3d().direct_space_state.intersect_shape(guard_query):
					if g.cargo_handling.transfer_gate.is_ancestor_of(hit.collider):guard_clear=false

	g.cargo_handling.unloading=false
	check("vertical transfer gate clears cargo at 20ms intervals in both directions",gate_clear)
	check("moving lift deck and side rails clear transfer gate throughout opening and return",guard_clear)
	g.cargo_handling.elapsed=7.2;g.cargo_handling.pose()
	g.player.position=Vector3(4.2,0,0)
	g.cargo_handling._process(.1)
	check("carrier yields to player on shared landing without changing committed save",g.cargo_handling.elapsed==7.2 and FileAccess.get_sha256(g.mission.path)==before and g.cargo_handling.yield_notice.visible and g.message=="货运让行 · 请让出通道")
	g.player.position=Vector3(0,0,-3.6);g.cargo_handling._process(.1)
	check("carrier resumes automatically when walking route clears",g.cargo_handling.elapsed>7.2 and not g.cargo_handling.waiting_for_person)
	g.cargo_handling.elapsed=8.3;g.cargo_handling.pose()
	var descending_height: float=g.cargo_handling.lift.position.y
	g.cargo_handling.elapsed=8.9;g.cargo_handling.pose()
	check("empty lift lowers progressively before presentation ends",descending_height<0 and descending_height>g.cargo_handling.lift.position.y and is_equal_approx(g.cargo_handling.lift.position.y,-1.635))
	g.cargo_handling._process(10)
	for remaining in 8:
		if g.cargo_handling.active:g.cargo_handling._process(g.cargo_handling.return_duration()+.1 if g.cargo_handling.returning else g.cargo_handling.duration()+.1)
	check("animation completes without another economic write",not g.cargo_handling.active and not g.cargo_handling.carrier.visible and FileAccess.get_sha256(g.mission.path)==before and not g.ship.doors[1].service_open)
	check("completed cargo is visible in racks",g.ship.cargo_crates[0].visible)
	check("lift returns to ground after handling",is_equal_approx(g.cargo_handling.lift.position.y,-1.635))
	check("duplicate load neither bills nor restarts carrier",not g.perform_dock_action("load").ok and not g.cargo_handling.active and FileAccess.get_sha256(g.mission.path)==before)
	g.cargo_handling.begin(true)
	g.cargo_handling.grip_time=.45
	var unload_clear:=true
	for tick in range(0,56):
		g.cargo_handling.elapsed=tick*.2;g.cargo_handling.pose();hangar.update_gate(.2)
		await t.frames(2)
		var q:=PhysicsShapeQueryParameters3D.new();var box:=BoxShape3D.new();box.size=Vector3(.95,1.07,1.1)
		q.shape=box;q.collision_mask=17;q.margin=.001
		q.transform=g.cargo_handling.carrier.global_transform*Transform3D(Basis.IDENTITY,Vector3(0,.5575,0))
		unload_clear=unload_clear and g.get_world_3d().direct_space_state.intersect_shape(q).is_empty()
	check("reverse unloading route including rack and transfer gate clears structure",unload_clear)
	g.cargo_handling.begin()
	await t.new_game();g=t.game;hangar=g.flight.hangars.haven
	g.flight.set_physics_process(false)
	check("reload during animation preserves cargo without replay",g.mission.data.loaded==3 and not g.cargo_handling.active and g.ship.cargo_crates[0].visible and FileAccess.get_sha256(g.mission.path)==before)
	check("reload restores manifest labels from cargo data",g.mission_props.cargo_labels[0].visible and g.mission_props.trade_label.visible==(g.mission.Economy.units(g.mission.data.economy)>0))
	var camera_counts: Array=[]
	for id in g.flight.hangars:
		var count:=0
		for body in g.flight.hangars[id].find_children("*","StaticBody3D",true,false):
			if body.collision_layer&16:count+=1
		camera_counts.append(count)
	check("three stations have consistent camera obstacle sets",camera_counts[0]>0 and camera_counts[0]==camera_counts[1] and camera_counts[1]==camera_counts[2],str(camera_counts))
	g.player.position=Vector3(0,0,-3.6);t.key(KEY_V);await t.frames()
	g.cargo_handling.begin();await t.cockpit_controls();t.click(g.flight_ui.launch);await t.frames()
	check("one click departure finishes presentation without waiting",g.flight.cruise and not g.cargo_handling.active and not g.ship.doors[1].service_open)
	var departure_origin: Vector3=g.flight.space_position
	g.flight.set_process(false)
	g.ship.get_node("ShipBoarding").extension=.5;g.ship.get_node("ShipBoarding").pose()
	g.flight._physics_process(.1)
	check("automatic departure waits for packed stair before moving or thrust",g.flight.space_position==departure_origin and g.flight.speed==0 and g.flight.throttle==0 and g.flight.cruise)
	g.flight.update_berths(g.ship.get_node("ShipBoarding").DURATION)
	g.flight.set_process(true)
	var camera_bodies:=0;var camera_enabled:=true
	for body in hangar.find_children("*","StaticBody3D",true,false):
		if body.collision_layer&16:
			camera_bodies+=1;camera_enabled=camera_enabled and not body.get_child(0).disabled
	check("camera walls remain enabled during departure",camera_bodies>0 and camera_enabled)
	check("all destinations use nose-first departure before turning outside hall",g.flight.departure_point().z==g.mission.PORTS[g.mission.data.economy.market.last_port].point.z-300)
	var exit_ok:=true
	var sampled:=0
	for i in 80:
		g.flight._physics_process(.1)
		if absf(g.flight.space_position.z)>30 and absf(g.flight.space_position.z)<64:
			exit_ok=exit_ok and hangar.aperture>.99;sampled+=1
	check("gate fully open before hull reaches exit",exit_ok and sampled>0 and absf(g.flight.space_position.z)>60 and g.flight.cruise,"gate-region frames="+str(sampled))
	g.flight.update_berths(g.ship.get_node("ShipBoarding").DURATION)
	check("boarding steps move clear of departing ship",g.ship.get_node("ShipBoarding").extension==0)
	check("navigation rejects fixed hangar shell",H.obstructs(Vector3(20,0,0)) and H.obstructs(Vector3(0,18,0)) and not H.obstructs(Vector3(0,0,48)))
	g.flight.space_position=Vector3(0,0,-46);g.flight.speed=0;g.flight.cruise=false
	check("save parked midway through gate",g.flight.checkpoint())
	await t.new_game();g=t.game
	check("gate reload is open immediately without crossing hull",g.flight.hangars.haven.aperture==1.0 and g.flight.space_position.z== -46)
	var gate_camera_clear:=true
	for azimuth in [PI*.5,PI*1.5]:
		g.orbit.orbit_yaw=azimuth;g.orbit.elevation=.36;g.orbit.distance=26;g.orbit.update_camera()
		var q:=PhysicsShapeQueryParameters3D.new();var sphere:=SphereShape3D.new();sphere.radius=.18
		q.shape=sphere;q.transform=Transform3D(Basis.IDENTITY,g.orbit.camera.position);q.collision_mask=16
		gate_camera_clear=gate_camera_clear and g.get_world_3d().direct_space_state.intersect_shape(q).is_empty() and absf(g.orbit.camera.position.x)<24
	check("doorway orbit retreats before both side walls",gate_camera_clear)
	var shoulder_clear:=true
	for end in [-1,1]:
		g.flight.space_position=Vector3(0,0,end*46);g.flight.update_world()
		await t.frames()
		for azimuth in [PI*.5,PI*1.5,PI*(2.0/3 if end<0 else 1.0/3),-PI*(2.0/3 if end<0 else 1.0/3)]:
			for height in [.69,.8]:
				g.orbit.orbit_yaw=azimuth;g.orbit.elevation=height;g.orbit.distance=160;g.orbit.update_camera()
				var p: Vector3=g.orbit.camera.position
				shoulder_clear=shoulder_clear and absf(p.x)<24 and p.y<22
	check("both doorways high and oblique orbit rays hit shoulder shell",shoulder_clear)
	var detailed_clear:=true
	var intersected: Array=[]
	for end in [-1,1]:
		g.flight.space_position=Vector3(0,0,end*46);g.flight.update_world();await t.frames()
		for degrees in range(0,360,3):
			for height in [.69,.75,.8]:
				g.orbit.orbit_yaw=deg_to_rad(degrees);g.orbit.elevation=height;g.orbit.distance=160;g.orbit.update_camera()
				var q:=PhysicsShapeQueryParameters3D.new();var sphere:=SphereShape3D.new();sphere.radius=.18
				q.shape=sphere;q.transform=Transform3D(Basis.IDENTITY,g.orbit.camera.position);q.collision_mask=16
				var clear: bool=g.get_world_3d().direct_space_state.intersect_shape(q).is_empty()
				if not clear and intersected.size()<5:intersected.append([end,degrees,height])
				detailed_clear=detailed_clear and clear
	check("doorway camera sphere clears structural beams across720 views",detailed_clear,str(intersected))
	# Restart a clean isolated campaign, preserving all normal user files.
	g.flight.set_physics_process(false)
	check("restore isolated test campaign",g.mission.persist(g.mission.initial()))
	await t.new_game()
