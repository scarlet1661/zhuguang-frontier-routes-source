extends RefCounted
## GAME-008: independent visual-surface / real physics comparison. Approved harness only.
var t: SceneTree
var ship: Node3D
var space: PhysicsDirectSpaceState3D
var outside_exclude: Array[RID]=[]
var fixed_only_exclude: Array[RID]=[]
var visual_faces:=PackedVector3Array()
var visual_meta: Array=[]
var bvh: TriangleMesh
var capsule: CapsuleShape3D
var report: Dictionary={"schemaVersion":1,"coordinateSpace":"ship-local","surfaces":[],"capsules":[],"movement":[],"openings":[],"inventory":[],"gpuValidated":false}

func check(title: String, ok: bool, detail: String="") -> void:
	t.check("hull collision / "+title,ok,detail)

func xyz(p: Vector3) -> Array:
	return [p.x,p.y,p.z]

func visual_role(mesh: MeshInstance3D) -> String:
	if mesh.get_meta("canopy_glass",false):return "glass"
	var node: Node=mesh
	while node!=null and node!=ship:
		if str(node.name) in ["PortDrive","StarboardDrive"]:return str(node.name)
		node=node.get_parent()
	if mesh.get_meta("pressure_shell_surface",false):return "hull"
	if mesh.get_parent().get_meta("integrated_shell",false):return "hull"
	return ""

func collect() -> bool:
	var inverse: Transform3D=ship.global_transform.affine_inverse()
	for mesh in ship.find_children("*","MeshInstance3D",true,false):
		if mesh.mesh==null or not mesh.is_visible_in_tree() or (mesh.layers&2)==0:continue
		var role:=visual_role(mesh)
		if role.is_empty() or mesh in ship.exhausts:continue
		var pose: Transform3D=inverse*mesh.global_transform
		var bounds: AABB=pose*mesh.mesh.get_aabb()
		var added:=0
		for surface in mesh.mesh.get_surface_count():
			var arrays: Array=mesh.mesh.surface_get_arrays(surface)
			var vertices: PackedVector3Array=arrays[Mesh.ARRAY_VERTEX]
			var ids: PackedInt32Array=arrays[Mesh.ARRAY_INDEX] if arrays[Mesh.ARRAY_INDEX]!=null else PackedInt32Array()
			for i in range(0,vertices.size() if ids.is_empty() else ids.size(),3):
				var a: Vector3=pose*vertices[i if ids.is_empty() else ids[i]]
				var b: Vector3=pose*vertices[i+1 if ids.is_empty() else ids[i+1]]
				var c: Vector3=pose*vertices[i+2 if ids.is_empty() else ids[i+2]]
				if (b-a).cross(c-a).length_squared()<1e-12:continue
				visual_faces.append_array(PackedVector3Array([a,b,c]))
				visual_meta.append({"path":str(mesh.get_path()),"role":role});added+=1
		report.inventory.append({"path":str(mesh.get_path()),"role":role,"triangles":added,"bounds":[xyz(bounds.position),xyz(bounds.end)]})
	bvh=TriangleMesh.new()
	return not visual_faces.is_empty() and bvh.create_from_faces(visual_faces)

func physics_ray(a: Vector3, b: Vector3, fixed_only: bool=false) -> Dictionary:
	var query:=PhysicsRayQueryParameters3D.create(ship.to_global(a),ship.to_global(b),1,fixed_only_exclude if fixed_only else outside_exclude)
	query.hit_back_faces=true
	var hit: Dictionary=space.intersect_ray(query)
	if hit.is_empty():return {"hit":false}
	return {"hit":true,"point":xyz(ship.to_local(hit.position)),"distance":ship.to_global(a).distance_to(hit.position),"path":str(hit.collider.get_path()),"fixed":hit.collider.is_in_group("exterior_hull_collision")}

func capsule_query(center: Vector3, motion: Vector3, fixed_only: bool=false) -> PhysicsShapeQueryParameters3D:
	var query:=PhysicsShapeQueryParameters3D.new()
	query.shape=capsule;query.transform=Transform3D(ship.global_basis,ship.to_global(center))
	query.motion=ship.global_basis*motion;query.collision_mask=1;query.margin=.001
	query.exclude=fixed_only_exclude if fixed_only else outside_exclude
	return query

func probe(family: String, a: Vector3, b: Vector3, expected_role: String="") -> Dictionary:
	var visible: Dictionary=bvh.intersect_segment(a,b)
	if visible.is_empty():
		return {"family":family,"from":xyz(a),"to":xyz(b),"reference":false,"passed":false,"reason":"fixed guide ray misses actual exterior geometry"}
	var meta: Dictionary=visual_meta[visible.face_index]
	var point: Vector3=visible.position
	var direction: Vector3=(b-a).normalized()
	# Query a short neighbourhood of the real rendered surface. Distant interior boxes
	# or station walls cannot pass just because the long guide ray eventually hits them.
	var start: Vector3=point-direction*.65;var finish: Vector3=point+direction*.65
	var hit:=physics_ray(start,finish)
	var fixed_hit:=physics_ray(start,finish,true)
	var delta: float=absf(float(hit.get("distance",99))-.65)
	var fixed_delta: float=absf(float(fixed_hit.get("distance",99))-.65)
	var role_ok: bool=expected_role.is_empty() or meta.role==expected_role
	var result: Dictionary={"family":family,"from":xyz(a),"to":xyz(b),"reference":true,"visual":meta,"surface":xyz(point),"physics":hit,"fixed_physics":fixed_hit,"surface_error":delta,"fixed_surface_error":fixed_delta,"passed":role_ok and hit.hit and delta<=.16 and fixed_hit.hit and fixed_delta<=.16}
	# The full player capsule is swept through the surface, using the real player shape.
	# Concave triangles do not enclose a volume; checking overlap alone is insufficient.
	var approach:=1.50
	var q:=capsule_query(point-direction*approach,direction*(approach+1.50))
	var initial: Array=space.intersect_shape(q,4)
	var attempts: Array=[]
	var outward_clear:=false
	while true:
		var occupied: Array=[]
		for overlap in initial:occupied.append(str(overlap.collider.get_path()))
		var center: Vector3=point-direction*approach
		var outward_hit: Dictionary=bvh.intersect_segment(center,center-direction*32)
		outward_clear=outward_hit.is_empty()
		attempts.append({"distance":approach,"center":xyz(center),"initial_colliders":occupied,"outward_visual_clear":outward_clear})
		if (initial.is_empty() and outward_clear) or approach>=4.50:break
		# A vertical human capsule may meet a neighbouring sloping panel before its
		# centre ray. Retreat on the same line, never exclude that real obstacle.
		approach+=.50;q=capsule_query(point-direction*approach,direction*(approach+1.50))
		initial=space.intersect_shape(q,4)
	var cast: PackedFloat32Array=space.cast_motion(q)
	var target_fraction: float=approach/(approach+1.50)
	var shape_ok: bool=initial.is_empty() and outward_clear and cast.size()==2 and cast[0]<target_fraction
	var initial_paths: Array=[]
	for overlap in initial:initial_paths.append(str(overlap.collider.get_path()))
	report.capsules.append({"family":family,"surface":xyz(point),"initial_overlap":not initial.is_empty(),"initial_colliders":initial_paths,"outward_visual_clear":outward_clear,"start_attempts":attempts,"target_fraction":target_fraction,"safe_fraction":cast[0] if cast.size()==2 else -1,"unsafe_fraction":cast[1] if cast.size()==2 else -1,"passed":shape_ok})
	result.capsule_passed=shape_ok
	return result

func surface_family(name: String, guides: Array, expected_role: String="") -> void:
	var ok: bool=not guides.is_empty();var shape_ok: bool=not guides.is_empty();var rows: Array=[]
	for guide in guides:
		var result:=probe(name,guide[0],guide[1],expected_role)
		rows.append(result);report.surfaces.append(result)
		ok=ok and result.passed;shape_ok=shape_ok and result.get("capsule_passed",false)
	check("visible surface matches physics / "+name,ok,JSON.stringify(rows))
	check("player capsule cannot sweep through / "+name,shape_ok)

func surface_tests() -> void:
	var nose: Array=[];var stern: Array=[];var sides: Array=[];var roof: Array=[];var belly: Array=[]
	for x in [-.75,0.0,.75]:
		for y in [.10,.55]:nose.append([Vector3(x,y,-13),Vector3(x,y,-8)])
		for y in [.45,1.45]:stern.append([Vector3(x,y,14),Vector3(x,y,9.7)])
	for side in [-1,1]:
		for z in [-6.0,-2.0,4.0,7.0]:
			for y in [.65,1.65]:sides.append([Vector3(side*10,y,z),Vector3(0,y,z)])
	for z in [-8.5,-5.5,-2.0,3.5,7.0]:
		for x in [-1.0,0.0,1.0]:
			roof.append([Vector3(x,7,z),Vector3(x,-2,z)])
			belly.append([Vector3(x,-3,z),Vector3(x,5,z)])
	surface_family("bow",nose);surface_family("stern",stern)
	surface_family("port and starboard",sides);surface_family("roof",roof);surface_family("belly",belly)
	var glass: Array=[]
	for mesh in ship.find_children("*","MeshInstance3D",true,false):
		if not mesh.get_meta("canopy_glass",false):continue
		var pose: Transform3D=ship.global_transform.affine_inverse()*mesh.global_transform
		# Barycentric interior points in the actual pane, independently of collider mesh.
		var vertices: PackedVector3Array=mesh.mesh.get_faces()
		for i in range(0,vertices.size(),3):
			var a: Vector3=pose*vertices[i];var b: Vector3=pose*vertices[i+1];var c: Vector3=pose*vertices[i+2]
			if (b-a).cross(c-a).length()<.10:continue
			var point: Vector3=(a+b+c)/3
			var normal: Vector3=(b-a).cross(c-a).normalized()
			var inward: Vector3=Vector3(0,1.6,-7.8)-point
			if normal.dot(inward)>0:normal=-normal
			glass.append([point+normal*1.1,point-normal*.5])
	# A real bonded rib can be the first visible obstacle in front of a pane target.
	# Preserve that first-surface evidence, but still require direct glass coverage.
	surface_family("actual glazing",glass)
	var direct_glass:=0
	for row in report.surfaces:
		if row.family=="actual glazing" and row.get("visual",{}).get("role","")=="glass":direct_glass+=1
	check("pane targets include direct glass surfaces beyond legal ribs",direct_glass>=3,"direct_glass="+str(direct_glass))
	for name in ["PortDrive","StarboardDrive"]:
		var assembly: Node3D=ship.get_node(name)
		var bounds:=AABB();var first:=true
		for item in report.inventory:
			if item.role!=name:continue
			var lo:=Vector3(item.bounds[0][0],item.bounds[0][1],item.bounds[0][2]);var hi:=Vector3(item.bounds[1][0],item.bounds[1][1],item.bounds[1][2])
			var box:=AABB(lo,hi-lo);bounds=box if first else bounds.merge(box);first=false
		var guides: Array=[];var center:=bounds.get_center()
		for offset in [-.20,.20]:
			# The inboard X start used to lie inside the main hull. Only outboard
			# approaches are externally reachable; top/bottom can first meet fairing.
			var outer_side: float=signf(center.x)
			guides.append([Vector3(center.x+outer_side*(bounds.size.x*.5+1),center.y,center.z+offset),Vector3(center.x,center.y,center.z+offset)])
			for side in [-1,1]:
				guides.append([Vector3(center.x,center.y+side*(bounds.size.y*.5+1),center.z+offset),Vector3(center.x,center.y,center.z+offset)])
		check("actual engine visual inventory / "+name,assembly!=null and not first)
		surface_family(name,guides)
		var direct:=0
		for row in report.surfaces:
			if row.family==name and row.get("visual",{}).get("role","")==name:direct+=1
		check("external engine approaches include direct drive skin / "+name,direct>=2,"direct="+str(direct))

func closest_surface(point: Vector3) -> Dictionary:
	var best:=INF;var result: Dictionary={}
	for i in visual_meta.size():
		var a: Vector3=visual_faces[i*3];var b: Vector3=visual_faces[i*3+1];var c: Vector3=visual_faces[i*3+2]
		var ab:=b-a;var ac:=c-a;var normal:=ab.cross(ac)
		var projected: Vector3=point-normal*normal.dot(point-a)/normal.length_squared()
		var inside: bool=normal.dot(ab.cross(projected-a))>=-1e-8 and normal.dot((c-b).cross(projected-b))>=-1e-8 and normal.dot((a-c).cross(projected-c))>=-1e-8
		var candidates: Array=[]
		if inside:candidates.append(projected)
		else:
			for edge in [[a,b],[b,c],[c,a]]:
				var span: Vector3=edge[1]-edge[0]
				candidates.append(edge[0]+span*clampf((point-edge[0]).dot(span)/span.length_squared(),0,1))
		for nearest in candidates:
			var distance: float=point.distance_to(nearest)
			if distance<best:
				best=distance;result={"distance":distance,"point":xyz(nearest),"visual":visual_meta[i]}
	return result

func actual_player_tests() -> void:
	var p: CharacterBody3D=t.game.player
	for side in [-1,1]:
		var a:=Vector3(side*7,1.2,-6);var b:=Vector3(0,1.2,-6)
		var visual: Dictionary=bvh.intersect_segment(a,b)
		if visual.is_empty():check("actual player side impact reference / "+str(side),false);continue
		var point: Vector3=visual.position;var direction:=Vector3(-side,0,0)
		p.global_transform=Transform3D(ship.global_basis,ship.to_global(point-direction*1.25-Vector3(0,.92,0)))
		p.velocity=Vector3.ZERO
		await t.physics_frame
		var before: Vector3=ship.to_local(p.global_position)
		var collision: KinematicCollision3D=p.move_and_collide(ship.global_basis*direction*2.5)
		var after: Vector3=ship.to_local(p.global_position)
		var contact_error: float=INF
		var contact: Dictionary={}
		var collider_path: String=""
		if collision!=null:
			var actual_contact: Vector3=ship.to_local(collision.get_position())
			contact=closest_surface(actual_contact);contact.actual_point=xyz(actual_contact)
			contact_error=contact.get("distance",INF)
			collider_path=str(collision.get_collider().get_path())
		var outside_distance: float=(point-(after+Vector3(0,.92,0))).dot(direction)
		var passed: bool=collision!=null and (after-before).dot(direction)<1.25 and outside_distance>.20 and contact_error<=.16
		var row: Dictionary={"side":side,"from":xyz(before),"to":xyz(after),"surface":xyz(point),"contact_error":contact_error if is_finite(contact_error) else -1,"contact":contact,"outside_distance":outside_distance,"collider":collider_path,"passed":passed}
		report.movement.append(row);check("actual player move_and_collide stops at outer side / "+str(side),passed,JSON.stringify(row))

func openings() -> void:
	# Only newly fixed exterior collision is considered here. Existing moving doors,
	# stair/ramp and lift responsibilities are checked by the retained full regressions.
	var paths: Array=[{"name":"boarding side aperture","a":Vector3(2.2,.94,0),"b":Vector3(5.2,.94,0)},
		{"name":"freight transfer aperture","a":Vector3(2.2,.94,.35),"b":Vector3(5.4,.94,.35)}]
	for path in paths:
		var query:=capsule_query(path.a,path.b-path.a,true)
		var cast: PackedFloat32Array=space.cast_motion(query)
		var passed: bool=cast.size()==2 and cast[0]>=.999
		var row: Dictionary={"name":path.name,"from":xyz(path.a),"to":xyz(path.b),"safe_fraction":cast[0] if cast.size()==2 else -1,"passed":passed}
		report.openings.append(row);check("new fixed shell preserves "+path.name,passed,JSON.stringify(row))
	# Probe the actual mechanism cut (not a virtual hull closure). Fixed-only rays
	# avoid confusing the deployed stair or the dynamic underside leaves with a plug.
	var cut_clear:=true;var cut_rows: Array=[]
	for x in [2.55,3.0,3.4]:
		for z in [-.9,0.0,.9]:
			var hit:=physics_ray(Vector3(x,-1.4,z),Vector3(x,-.10,z),true)
			cut_clear=cut_clear and not hit.hit;cut_rows.append({"x":x,"z":z,"physics":hit})
	check("fixed collision preserves bottom mechanism opening",cut_clear,JSON.stringify(cut_rows))
	report.openings.append({"name":"bottom mechanism opening","rays":cut_rows,"passed":cut_clear})
	var cavity_clear:=true;var cavity_rows: Array=[]
	for z in [-5.7,-3.6,4.0,8.0]:
		var query:=capsule_query(Vector3(0,.94,z),Vector3.ZERO,true)
		var hits: Array=space.intersect_shape(query,4)
		var paths_found: Array=[]
		for hit in hits:paths_found.append(str(hit.collider.get_path()))
		cavity_clear=cavity_clear and hits.is_empty();cavity_rows.append({"z":z,"hits":paths_found})
	check("fixed exterior preserves occupied cabin cavity",cavity_clear,JSON.stringify(cavity_rows))
	report.openings.append({"name":"occupied cabin cavity","samples":cavity_rows,"passed":cavity_clear})

func run(harness: SceneTree) -> void:
	t=harness;ship=t.game.ship;space=ship.get_world_3d().direct_space_state
	var g=t.game;var p: CharacterBody3D=g.player
	if DisplayServer.get_name()!="headless" or not "--logic-only" in OS.get_cmdline_user_args() or not g.auto_mode or not g.mission.path.begins_with("res://artifacts/"):
		check("approved isolated headless context",false);return
	if p.seated or g.orbit.external or g.flight.dock.is_empty():check("requires docked walking fixture",false);return
	var saved: Dictionary={"transform":p.global_transform,"velocity":p.velocity,"physics":p.is_physics_processing(),"layer":p.collision_layer,"mask":p.collision_mask,"ship":ship.global_transform}
	var data: Dictionary=g.mission.data.duplicate(true);var token: String=g.mission.disk_token()
	# Allow deferred hull generation and physics-server registration to complete.
	await t.process_frame;await t.physics_frame;await t.physics_frame
	for body in g.find_children("*","CollisionObject3D",true,false):
		if not ship.is_ancestor_of(body):outside_exclude.append(body.get_rid())
		if not body.is_in_group("exterior_hull_collision"):fixed_only_exclude.append(body.get_rid())
	var contract_ok:=true;var bodies: Array=[]
	for body in t.get_nodes_in_group("exterior_hull_collision"):
		if not ship.is_ancestor_of(body):continue
		contract_ok=contract_ok and body is StaticBody3D and body.collision_layer==1 and body.collision_mask==0
		bodies.append({"path":str(body.get_path()),"layer":body.collision_layer,"mask":body.collision_mask})
	report.fixed_bodies=bodies
	report.collision_summary=[]
	for node in [ship]+ship.find_children("*","",true,false):
		if node.has_meta("collision_summary"):report.collision_summary.append({"path":str(node.get_path()),"summary":node.get_meta("collision_summary")})
	check("fixed hull uses layer 1 mask 0 without camera layer 16",contract_ok and not bodies.is_empty(),JSON.stringify(bodies))
	var shape_node: CollisionShape3D=null
	for child in p.get_children():
		if child is CollisionShape3D and child.shape is CapsuleShape3D:shape_node=child;break
	if shape_node==null:check("actual player capsule exists",false);return
	capsule=shape_node.shape.duplicate()
	check("test uses actual player capsule dimensions",absf(capsule.radius-.32)<.001 and absf(capsule.height-1.78)<.001 and absf(shape_node.position.y-.92)<.001)
	p.set_physics_process(false)
	var collected:=collect();check("reference BVH comes from visible hull glass and transformed engines",collected)
	if collected:
		surface_tests();openings()
		await actual_player_tests()
	p.global_transform=saved.transform;p.velocity=saved.velocity;p.collision_layer=saved.layer;p.collision_mask=saved.mask;p.set_physics_process(saved.physics)
	check("inspection preserves stationary ship and synthetic save",ship.global_transform.is_equal_approx(saved.ship) and g.mission.data==data and g.mission.disk_token()==token)
	var file:=FileAccess.open(t.output_dir.path_join("hull-collision.json"),FileAccess.WRITE)
	check("evidence file writes",file!=null)
	if file!=null:file.store_string(JSON.stringify(report,"\t"))
