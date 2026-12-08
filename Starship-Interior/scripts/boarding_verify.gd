extends RefCounted
## Real headless scene tests; no native windows or normal saves.
func run(t: SceneTree,exporter: RefCounted) -> void:
	var g=t.game;var boarding=g.ship.get_node("ShipBoarding");var h=g.flight.hangars.haven
	var count: int=g.find_children("ShipBoarding","",true,false).size()
	t.check("boarding / only one ship-owned assembly across three ports",count==1 and boarding.get_parent()==g.ship)
	boarding.update_deployment(false,0,true)
	var stowed:=true;var walk_off:=true
	for mesh in boarding.find_children("*","MeshInstance3D",true,false):
		var bounds: AABB=boarding.global_transform.affine_inverse()*mesh.global_transform*mesh.mesh.get_aabb()
		stowed=stowed and bounds.end.y<.001
	var hull_faces: Array=[]
	for m in g.ship.get_children()+boarding.bay.find_children("*","MeshInstance3D",true,false):
		if not m is MeshInstance3D or not m.material_override is StandardMaterial3D:continue
		if not m.material_override.albedo_color.is_equal_approx(Color("45575e")) and not m.get_meta("bay_seal",false):continue
		var vertices: PackedVector3Array=m.mesh.get_faces()
		for j in range(0,vertices.size(),3):hull_faces.append([m.global_transform*vertices[j],m.global_transform*vertices[j+1],m.global_transform*vertices[j+2]])
	var enclosed:=not hull_faces.is_empty();var exposed: Array=[]
	for m in boarding.find_children("*","MeshInstance3D",true,false):
		if boarding.bay.is_ancestor_of(m):continue # Covers are the hull boundary, not stored hardware.
		var box: AABB=m.mesh.get_aabb()
		for corner in 8:
			var p: Vector3=m.global_transform*box.get_endpoint(corner)
			var hit:=false
			for face in hull_faces:
				if Geometry3D.ray_intersects_triangle(p,Vector3.DOWN,face[0],face[1],face[2])!=null:hit=true;break
			if not hit and exposed.size()<4:exposed.append([str(m.get_path()),str(p)])
			enclosed=enclosed and hit
	t.check("boarding / every packed mechanism corner is above actual hull skin triangles",enclosed,str(exposed)+" faces="+str(hull_faces.size()))
	for body in boarding.colliders:walk_off=walk_off and not body.collision_layer&1
	t.check("boarding / packed stair remains below cabin floor within lower shell envelope",stowed)
	t.check("boarding / partial or packed stair has no stale walking ramp",walk_off)
	var closure_faces: Array=[]
	for mesh in boarding.bay.find_children("*","MeshInstance3D",true,false)+g.ship.get_children()+g.ship.get_node("HullArmor").get_children():
		if not mesh is MeshInstance3D or not mesh.visible:continue
		var vertices: PackedVector3Array=mesh.mesh.get_faces()
		for i in range(0,vertices.size(),3):closure_faces.append([mesh.global_transform*vertices[i],mesh.global_transform*vertices[i+1],mesh.global_transform*vertices[i+2]])
	var sealed: bool=boarding.bay.seam_probes.size()>20;var seam_misses: Array=[]
	for probe in boarding.bay.seam_probes:
		var p: Vector3=boarding.to_global(probe.p)
		# Cast from outside toward the bay interior, not along tiny decorative return normals.
		var n: Vector3=boarding.global_basis*Vector3(probe.p.x-1.5,probe.p.y+.15,0).normalized()
		var covered:=false
		for face in closure_faces:
			if Geometry3D.segment_intersects_triangle(p+n*.08,p-n*.08,face[0],face[1],face[2])!=null:covered=true;break
		# Exact shared triangle vertices need a sub-millimetre float tolerance.
		if not covered:
			var tangent: Vector3=n.cross(Vector3.UP if absf(n.y)<.9 else Vector3.RIGHT).normalized()*.0001
			for shift in [tangent,-tangent,n.cross(tangent),-n.cross(tangent)]:
				for face in closure_faces:
					if Geometry3D.segment_intersects_triangle(p+shift+n*.08,p+shift-n*.08,face[0],face[1],face[2])!=null:covered=true;break
		sealed=sealed and covered
		if not covered and seam_misses.size()<4:seam_misses.append([str(probe.p),str(probe.n)])
	t.check("boarding bay / closed perimeter and central running seams have real backing",sealed,str(seam_misses)+" probes="+str(boarding.bay.seam_probes.size()))
	boarding.update_deployment(false,0,true)
	t.check("boarding bay / repeated instant stow retains seated leaves and packed mechanism",is_zero_approx(boarding.bay.leaves[0].rotation.z) and is_zero_approx(boarding.bay.leaves[1].rotation.z) and boarding.freight.position.x< -4)
	exporter.export_mesh("stowed")
	# At every intermediate pose the occupied interior floor is clear; no station teleport parenting.
	var contained:=true;var tread_clear:=true;var above_floor:=true;var station_clear:=true;var posts_clear:=true
	var station_hits: Array=[]
	var mechanism_clear:=true;var mechanism_hits: Array=[]
	var supported:=true
	var flights_clear:=true;var flight_hits: Array=[]
	var covers_clear:=true;var cover_hits: Array=[];var sequenced:=true
	var bay_space_clear:=true
	var bay_space_hits: Array=[]
	var ears_pinned:=true
	t.check("boarding bay / real shell aperture and two independently formed leaves",boarding.bay.aperture_triangles>0 and boarding.bay.leaves.size()==2)
	for i in 61:
		boarding.extension=float(i)/60;boarding.pose()
		await t.frames(1)
		sequenced=sequenced and (boarding.bay.opening>.9999 or boarding.bay.mechanism_progress(boarding.extension)<.0001)
		for mesh in boarding.bay.find_children("*","MeshInstance3D",true,false):
			if mesh.get_meta("hinge_ear",false):
				var axis: Vector3=boarding.bay.to_global(boarding.bay.PIVOTS[mesh.get_meta("hinge_index")]+Vector3(0,0,mesh.get_meta("hinge_z")))
				var toe: Vector3=mesh.get_parent().to_global(Vector3(.010,0,mesh.get_meta("hinge_z")))
				ears_pinned=ears_pinned and axis.distance_to(toe)<.016
			for vertex in mesh.mesh.get_faces():
				var p: Vector3=boarding.to_local(mesh.to_global(vertex))
				bay_space_clear=bay_space_clear and p.y>=-1.62 and p.y<.001
				if (p.y< -1.62 or p.y>=.001) and bay_space_hits.size()<3:bay_space_hits.append([i,str(mesh.get_path()),str(p)])
		for mesh in boarding.find_children("*","MeshInstance3D",true,false):
			if boarding.bay.is_ancestor_of(mesh):continue
			var b: AABB=boarding.global_transform.affine_inverse()*mesh.global_transform*mesh.mesh.get_aabb()
			if b.end.x<3.45:contained=contained and b.end.y<.001
			above_floor=above_floor and b.position.y>= -1.646
			var q:=PhysicsShapeQueryParameters3D.new();var shape:=BoxShape3D.new();shape.size=mesh.mesh.get_aabb().size-Vector3.ONE*.002
			q.shape=shape;q.transform=mesh.global_transform;q.collision_mask=17;q.margin=0
			for hit in g.get_world_3d().direct_space_state.intersect_shape(q):
				if boarding.bay.is_ancestor_of(hit.collider):
					covers_clear=false
					if cover_hits.size()<6:cover_hits.append([i,str(mesh.get_path()),str(hit.collider.get_path()),str(b)])
				if not g.flight.hangars.haven.is_ancestor_of(hit.collider):continue
				if not hit.collider.get_parent() is MeshInstance3D:
					station_clear=false;continue
				var obstacle: MeshInstance3D=hit.collider.get_parent()
				var obstacle_box: AABB=boarding.global_transform.affine_inverse()*obstacle.global_transform*obstacle.mesh.get_aabb()
				var floor_seating: bool=b.position.y>=-1.646 and obstacle_box.end.y<=-1.62
				if g.flight.hangars.haven.is_ancestor_of(hit.collider) and not floor_seating:
					station_clear=false
					if station_hits.size()<3:station_hits.append([i,str(mesh.get_path()),str(hit.collider.get_path())])
		for mesh in boarding.freight.find_children("*","MeshInstance3D",true,false):
			var q:=PhysicsShapeQueryParameters3D.new();var shape:=BoxShape3D.new();shape.size=mesh.mesh.get_aabb().size-Vector3.ONE*.002
			q.shape=shape;q.transform=mesh.global_transform;q.collision_mask=16;q.margin=0
			for hit in g.get_world_3d().direct_space_state.intersect_shape(q):
				if boarding.is_ancestor_of(hit.collider) and not boarding.freight.is_ancestor_of(hit.collider):
					if mesh in boarding.freight.carriages and hit.collider.get_parent() in boarding.freight.fixed_tracks:continue
					mechanism_clear=false
					if mechanism_hits.size()<8:mechanism_hits.append([i,str(mesh.get_path()),str(hit.collider.get_path())])
		supported=supported and shoes_supported(boarding.freight)
		# Rigid flight transforms must preserve tread spacing, rail lengths and all pivot sockets.
		for flight in [boarding.upper,boarding.lower]:
			var previous: Node3D=null
			for step in flight.get_children():
				if not str(step.name).begins_with("Tread"):continue
				if previous:tread_clear=tread_clear and absf(step.global_position.distance_to(previous.global_position)-Vector2(.24,.1635).length())<.0001
				previous=step
		for rail in boarding.rail_sets:
			for pivot in rail.pivots:
				var pin: Vector3=pivot.to_global(Vector3(0,.8,0))
				var local_pin: Vector3=rail.grip.to_local(pin)
				posts_clear=posts_clear and absf(local_pin.x)<.0001 and absf(local_pin.y)<.0001 and absf(local_pin.z)<=.341
		for mesh in boarding.find_children("*","MeshInstance3D",true,false):
			posts_clear=posts_clear and mesh.scale.is_equal_approx(Vector3.ONE)
		for step in boarding.steps:
			var own_flight: Node3D=step.get_parent()
			var other_flight: Node3D=boarding.lower if own_flight==boarding.upper else boarding.upper
			for mesh in step.get_children():
				var q:=PhysicsShapeQueryParameters3D.new();var shape:=BoxShape3D.new();shape.size=mesh.mesh.get_aabb().size-Vector3.ONE*.002
				q.shape=shape;q.transform=mesh.global_transform;q.collision_mask=16;q.margin=0
				for hit in g.get_world_3d().direct_space_state.intersect_shape(q):
					if flight_of(hit.collider)==other_flight or str(hit.collider.get_parent().name)=="BoardingLanding":
						flights_clear=false
						if flight_hits.size()<4:flight_hits.append([i,str(mesh.get_path()),str(hit.collider.get_path())])
		if i==30:exporter.export_mesh("deploying")
	t.check("boarding / folding treads clear opposite flight and landing throughout sweep",flights_clear,str(flight_hits))
	t.check("boarding bay / actual cover faces clear all stair and freight hardware throughout sweep",covers_clear,str(cover_hits))
	t.check("boarding bay / covers fully clear before mechanism moves and close only after stowing",sequenced)
	t.check("boarding bay / actual cover vertices remain between hangar floor and cabin floor throughout sweep",bay_space_clear,str(bay_space_hits))
	t.check("boarding bay / all rotating hinge ears remain engaged with fixed spindle",ears_pinned)
	t.check("boarding / sixty one poses keep mechanism out of occupied cabin",contained)
	t.check("boarding / both rigid flights preserve tread spacing through the full fold",tread_clear)
	t.check("boarding / handrail links stay pinned to rigid grips and no component changes scale",posts_clear)
	t.check("boarding / all visual stair hardware stays above hangar floor",above_floor)
	t.check("boarding / ship mechanism clears actual hangar except thin floor seating",station_clear,str(station_hits))
	t.check("boarding / freight mechanism clears stairs and fixed sockets across full deployment",mechanism_clear,str(mechanism_hits))
	t.check("boarding / sliding shoes remain supported throughout all deployment poses",supported)
	boarding.update_deployment(true,0,true);await t.frames(3)
	var capsule:=CapsuleShape3D.new();capsule.radius=.28;capsule.height=1.6
	var cover_query:=PhysicsShapeQueryParameters3D.new();cover_query.shape=capsule;cover_query.collision_mask=1;cover_query.transform=Transform3D(Basis.IDENTITY,boarding.to_global(Vector3(3.5,-.82,.35)))
	var cover_blocks_player:=false
	for hit in g.get_world_3d().direct_space_state.intersect_shape(cover_query):cover_blocks_player=cover_blocks_player or boarding.bay.is_ancestor_of(hit.collider)
	t.check("boarding bay / open covers physically block player capsule on walking collision layer",cover_blocks_player)
	t.check("boarding / deployed smooth ramp supports both travel directions",boarding.is_deployed() and boarding.walk.collision_layer==1)
	var treads_supported:=true;var missing_support: Array=[]
	for step in boarding.steps:
		var pan: MeshInstance3D=step.get_child(0)
		var q:=PhysicsShapeQueryParameters3D.new();var shape:=BoxShape3D.new();shape.size=pan.mesh.get_aabb().size
		q.shape=shape;q.transform=pan.global_transform;q.collision_mask=16;q.margin=.001
		var contacted: Array=[]
		for hit in g.get_world_3d().direct_space_state.intersect_shape(q):
			var m: Node=hit.collider.get_parent()
			if str(m.name).begins_with("RigidStringer") and m.get_parent()==step.get_parent() and m not in contacted:contacted.append(m)
		treads_supported=treads_supported and contacted.size()==2
		if contacted.size()!=2:missing_support.append([str(step.get_path()),contacted.size()])
	t.check("boarding / each actual tread plate contacts both rigid stringers including bottom tread",treads_supported,str(missing_support))
	var pads_seated:=true
	for pad in boarding.lower.get_children():
		if not str(pad.name).begins_with("HeelPad"):continue
		var b: AABB=boarding.global_transform.affine_inverse()*pad.global_transform*pad.mesh.get_aabb()
		pads_seated=pads_seated and absf(b.position.y+1.635)<.001
	t.check("boarding / both heel pads seat on floor at full deployment",pads_seated)

	var lift_clear:=true;var lift_hits: Array=[];var lift_supported:=true
	for i in 101:
		boarding.freight.platform.position.y=lerpf(-1.635,0,float(i)/100)
		boarding.freight.refresh_supports(1);await t.frames(1)
		lift_supported=lift_supported and shoes_supported(boarding.freight)
		for mesh in boarding.freight.platform.find_children("*","MeshInstance3D",true,false):
			var q:=PhysicsShapeQueryParameters3D.new();var shape:=BoxShape3D.new();shape.size=mesh.mesh.get_aabb().size-Vector3.ONE*.002
			q.shape=shape;q.transform=mesh.global_transform;q.collision_mask=16;q.margin=0
			for hit in g.get_world_3d().direct_space_state.intersect_shape(q):
				if boarding.freight.is_ancestor_of(hit.collider) and not boarding.freight.platform.is_ancestor_of(hit.collider):
					if pinned_contact(boarding.freight,mesh,hit.collider.get_parent()):continue
					lift_clear=false
					if lift_hits.size()<4:lift_hits.append([i,str(mesh.get_path()),str(hit.collider.get_path())])
	t.check("boarding / full lift stroke clears own fixed runners guides and transfer gate",lift_clear,str(lift_hits))
	t.check("boarding / sliding shoes remain engaged across all lift heights",lift_supported)
	boarding.freight.platform.position.y=-1.635
	# Starting departure during the raised transfer phase must retain the physical pose.
	g.player.position=Vector3(0,0,-3.6)
	g.cargo_handling.begin();g.cargo_handling.elapsed=6.8;g.cargo_handling.pose()
	var raised: float=boarding.freight.platform.position.y
	g.cargo_handling.finish();g.flight.dock=""
	boarding.update_deployment(false,.01)
	g.cargo_handling._process(.2)
	t.check("boarding / departure captures raised lift without cargo controller snapping it",absf(boarding.freight.platform.position.y-raised)<.001 and not g.cargo_handling.active)
	boarding.update_deployment(false,boarding.DURATION)
	var packed_position: Vector3=boarding.freight.platform.global_position
	g.cargo_handling._process(1)
	t.check("boarding / transit cannot lower packed platform outside ship",boarding.freight.platform.global_position==packed_position)
	g.flight.dock="haven";boarding.update_deployment(true,0,true)
	g.cargo_handling._process(2);await t.frames(2)
	t.check("boarding / next dock restores compact gate and floor loading level",is_equal_approx(boarding.freight.platform.position.y,-1.635) and is_zero_approx(boarding.freight.gate.position.y))
	# The full raised warehouse leaf must be occluded from the floor, including upward close views.
	g.player.position=Vector3(23,-1.635,0);h.update_gate(2)
	await t.frames(3)
	exporter.export_mesh("warehouse-open")
	var space=g.get_world_3d().direct_space_state
	var concealed:=true;var pocket_clear:=true;var conflicts: Array=[]
	for z in [-2.3,0.0,2.3]:
		for y in [4.0,6.0,8.6]:
			var hit: Dictionary=space.intersect_ray(PhysicsRayQueryParameters3D.create(Vector3(23,.02,z),Vector3(24.35,y,z),17))
			concealed=concealed and not hit.is_empty() and not h.warehouse_door.is_ancestor_of(hit.collider)
	t.check("warehouse / open leaf hidden behind real pocket from close upward views",concealed)
	var own: Array[RID]=[]
	for body in h.warehouse_door.find_children("*","StaticBody3D",true,false):own.append(body.get_rid())
	for tick in 56:
		h.warehouse_door.position.y=float(tick)*.1
		await t.frames(1)
		for mesh in h.warehouse_door.get_children():
			if not mesh is MeshInstance3D:continue
			var q:=PhysicsShapeQueryParameters3D.new();var shape:=BoxShape3D.new();shape.size=mesh.mesh.get_aabb().size
			shape.size.y-=.002 # exclude intentional closed-door contact with the threshold
			q.shape=shape;q.transform=mesh.global_transform;q.collision_mask=17;q.margin=.0001;q.exclude=own
			var hits=space.intersect_shape(q)
			if not hits.is_empty() and conflicts.size()<4:conflicts.append([tick,str(hits[0].collider.get_path())])
			pocket_clear=pocket_clear and hits.is_empty()
	t.check("warehouse / all leaf details clear lintel pocket and roof through full stroke",pocket_clear,str(conflicts))
	h.update_gate(0,true)
	# True player walk through doorway and back. It is not only a ray aperture.
	t.key(KEY_V);await t.frames()
	await t.route([Vector3(21,-1.635,0),Vector3(23,-1.635,0),Vector3(26,-1.635,0),Vector3(26,-1.635,1.4),Vector3(29,-1.635,1.4),Vector3(26,-1.635,1.4),Vector3(26,-1.635,0),Vector3(21,-1.635,0)],"warehouse actual capsule entry and exit")
	g.player.position=Vector3(0,0,-3.6);h.update_gate(2)
	t.key(KEY_V);await t.frames();await t.cockpit_controls()
	sealed=true
	for z in [-2.95,-2.8,-2.61,2.61,2.8,2.95]:
		for y in [-.5,1.0,3.0]:
			sealed=sealed and not space.intersect_ray(PhysicsRayQueryParameters3D.create(Vector3(23,y,z),Vector3(25,y,z),17)).is_empty()
	t.check("warehouse / closed doorway side returns cover running seams and wall gaps",sealed)

func shoes_supported(freight: Node3D) -> bool:
	if freight.telescopes.size()!=2:return false
	for i in 2:
		var pivot: Node3D=freight.risers[i]
		var anchor: Vector3=pivot.to_global(Vector3(0,.96,0))
		var toe: Vector3=freight.to_global(Vector3(6.475,freight.platform.position.y+.08,float(pivot.get_meta("side"))*1.30))
		var segments: Array=freight.telescopes[i]
		if anchor.distance_to(segments[0].to_global(Vector3(0,0,.175)))>.0001:return false
		if toe.distance_to(segments[7].to_global(Vector3(0,0,-.175)))>.0001:return false
		for j in 7:
			if segments[j].global_position.distance_to(segments[j+1].global_position)>.30:return false
	return true

func pinned_contact(freight: Node3D,mesh: MeshInstance3D,other: Node) -> bool:
	if not (mesh.get_meta("sliding_shoe",false) or mesh.get_meta("ram_bracket",false)):return false
	for i in 2:
		if other not in freight.telescopes[i]:continue
		var end: Vector3=freight.telescopes[i][7].to_global(Vector3(0,0,-.175))
		var overlap: AABB=(mesh.global_transform*mesh.mesh.get_aabb()).intersection(other.global_transform*other.mesh.get_aabb())
		for j in 8:
			if overlap.get_endpoint(j).distance_to(end)>.12:return false
		return true
	return false

func flight_of(node: Node) -> Node:
	while node:
		if str(node.name) in ["UpperFlight","LowerFlight"]:return node
		node=node.get_parent()
	return null
