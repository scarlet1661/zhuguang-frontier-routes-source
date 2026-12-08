extends "res://scripts/interior_envelope_verify.gd"
## GAME-009: reuse actual culling / connected capsule grid, independently verify all visible faces.
const Structural=preload("res://scripts/interior_envelope_verify.gd")
var structural: RefCounted
var skipped_materials: Array=[]
var output: Dictionary={"schemaVersion":1,"coordinateSpace":"ship-local","scan":[],"known_candidates":[],"doors":[],"lift":[],"gpuValidated":false}
var physical_exclude: Array[RID]=[]

func check(title: String, ok: bool, detail: String="") -> void:
	t.check("ship integrity / "+title,ok,detail)

func role(mesh: MeshInstance3D, bounds: AABB) -> String:
	var known: String=super.role(mesh,bounds)
	if not known.is_empty():return known
	# Narrow source-derived header omitted by the legacy structural collector.
	if mesh.get_parent()==ship and bounds.get_center().distance_to(Vector3(3.20,2.8,0))<.001 and bounds.size.distance_to(Vector3(.25,.25,2.2))<.001:return "source_header"
	if not AABB(Vector3(-7,-1.5,-11),Vector3(14,6,24)).intersects(bounds):return ""
	for surface in mesh.mesh.get_surface_count():
		var info:=material_info(mesh.get_active_material(surface),false)
		if not info.supported:
			skipped_materials.append({"path":str(mesh.get_path()),"reason":"nonstructural transparent or unsupported material","material":info.type});return ""
	return "visible_occluder"

func physical_ray(a: Vector3, b: Vector3) -> Dictionary:
	var query:=PhysicsRayQueryParameters3D.create(ship.to_global(a),ship.to_global(b),1,physical_exclude)
	query.hit_back_faces=true
	var hit: Dictionary=ship.get_world_3d().direct_space_state.intersect_ray(query)
	if hit.is_empty():return {"hit":false}
	var normal: Vector3=ship.global_basis.inverse()*hit.normal
	return {"hit":true,"path":str(hit.collider.get_path()),"point":xyz(ship.to_local(hit.position)),"normal":xyz(normal.normalized()),"distance":ship.to_global(a).distance_to(hit.position)}

func actual_capsule(center: Vector3, motion: Vector3=Vector3.ZERO) -> PhysicsShapeQueryParameters3D:
	var query:=PhysicsShapeQueryParameters3D.new()
	for child in t.game.player.get_children():
		if child is CollisionShape3D and child.shape is CapsuleShape3D:query.shape=child.shape;break
	query.transform=Transform3D(ship.global_basis,ship.to_global(center));query.motion=ship.global_basis*motion
	query.collision_mask=1;query.exclude=physical_exclude;query.margin=.001
	return query

func reachable(origin: Vector3, sampled: Dictionary) -> Dictionary:
	var feet: Vector3=origin-Vector3(0,1.68,0)
	var query:=actual_capsule(feet+Vector3(0,.92,0))
	var space:=ship.get_world_3d().direct_space_state
	var hits: Array=space.intersect_shape(query,4)
	var paths: Array=[]
	for hit in hits:paths.append(str(hit.collider.get_path()))
	if not hits.is_empty():return {"reliable":false,"reason":"actual capsule obstructed","colliders":paths}
	var nearest:=INF;var neighbour: Dictionary={}
	for view in sampled.accepted:
		if view.kind=="actual seated camera":continue
		var point:=Vector3(view.feet[0],view.feet[1],view.feet[2])
		var distance: float=point.distance_to(feet)
		if distance<nearest:nearest=distance;neighbour=view
	if nearest>.76:return {"reliable":false,"reason":"not near connected standing graph","distance":nearest}
	query.motion=ship.global_basis*(Vector3(neighbour.feet[0],neighbour.feet[1],neighbour.feet[2])-feet)
	var cast: PackedFloat32Array=space.cast_motion(query)
	return {"reliable":cast.size()==2 and cast[0]>=.999,"reason":"actual capsule connected to reachable graph","neighbour":neighbour.id,"safe_fraction":cast[0] if cast.size()==2 else -1}

func classify(origin: Vector3, direction: Vector3, state: String) -> Dictionary:
	var first: Dictionary=structural.trace(origin,direction)
	var visible:=trace(origin,direction)
	var crossing: Dictionary=structural.exit_crossing(origin,direction) if state!="closed" else {}
	var kind: String="inner_surface"
	if not crossing.is_empty() and (not visible.hit or visible.distance>crossing.distance):kind="legal_opening"
	elif not visible.hit:kind="actual_outward_miss"
	elif visible.role=="glazing":kind="legal_glazing"
	elif visible.role=="shell":kind="visible_shell_first"
	elif visible.role=="source_header" and first.hit and first.role=="shell":kind="structural_collector_blind_spot"
	elif visible.role=="visible_occluder":kind="furniture_or_unclassified_occluded_shell" if first.hit and first.role=="shell" else "visible_furniture_or_unclassified_surface"
	var physics:=physical_ray(origin+direction*t.game.player.camera.near,origin+direction*MAX_RAY)
	return {"origin":xyz(origin),"direction":xyz(direction),"classification":kind,"structural_first":first,"visible_first":visible,"physics_first":physics,"portal":crossing,"iteration_limit":first.get("limit",false) or visible.get("limit",false)}

func full_scan(sampled: Dictionary) -> void:
	var summary: Dictionary={}
	for room in ["cockpit","habitat","cargo","service"]:summary[room]={"views":0,"rays":0,"structural_misses":0,"structural_shell_first":0,"actual_outward_miss":0,"visible_shell_first":0,"physics_miss":0,"iteration_limit":0,"legal_glazing":0,"structural_collector_blind_spot":0,"furniture_or_unclassified_occluded_shell":0}
	for view in sampled.accepted:
		summary[view.room].views+=1
		for direction in structural.directions(view):
			var row:=classify(view.origin,direction,"closed");row.view=view.id;row.room=view.room
			var stats: Dictionary=summary[view.room];stats.rays+=1
			if not row.structural_first.hit:stats.structural_misses+=1
			elif row.structural_first.role=="shell":stats.structural_shell_first+=1
			if stats.has(row.classification):stats[row.classification]+=1
			if not row.physics_first.hit:stats.physics_miss+=1
			if row.iteration_limit:stats.iteration_limit+=1
			# Retain every problematic or disputed ray; normal coverage totals stay compact.
			if row.classification in ["actual_outward_miss","visible_shell_first","structural_collector_blind_spot","furniture_or_unclassified_occluded_shell"] or not row.structural_first.hit or not row.physics_first.hit or row.iteration_limit:output.scan.append(row)
	output.summary=summary
	for room in summary:
		var stats: Dictionary=summary[room]
		check("closed visible and physical envelope / "+room,stats.views>0 and stats.structural_misses==0 and stats.actual_outward_miss==0 and stats.physics_miss==0 and stats.iteration_limit==0,JSON.stringify(stats))
		# Bare shell is a local lining defect candidate, explicitly separate from a hole to space.
		check("reachable inner lining has no unoccluded shell / "+room,stats.visible_shell_first==0,JSON.stringify(stats))

func old_candidates(sampled: Dictionary) -> void:
	var fixtures: Array=[]
	var aft_closed:=true;var aft_reliable:=0
	for z in [-.25,.75]:fixtures.append(["habitat",Vector3(.25,1.64199996,z),Vector3(.93969262,.34202015,0)])
	for x in [-1.75,-1.25,-.75,-.25,.25,.75,1.25,1.75]:fixtures.append(["service",Vector3(x,1.64199996,7.75),Vector3(0,-.64278764,.76604444)])
	for x in [-1.25,-.75,-.25,.25,.75,1.25,1.75]:fixtures.append(["service",Vector3(x,1.64199996,8.75),Vector3(0,-.86602539,.5)])
	fixtures.append(["service",Vector3(1.75,1.64199996,8.75),Vector3(.81379765,-.34202015,.46984631)])
	for fixture in fixtures:
		for offset in [Vector3.ZERO,Vector3(-.002,0,-.002),Vector3(.002,0,-.002)]:
			var origin: Vector3=fixture[1]+offset
			var reliability:=reachable(origin,sampled)
			var row:=classify(origin,fixture[2].normalized(),"closed")
			row.room=fixture[0];row.reachability=reliability;row.offset=xyz(offset)
			if not reliability.reliable:row.classification="unreliable_or_unreachable_view"
			if fixture[0]=="service" and absf(fixture[2].x)<.001:
				var wall_distance: float=(9.70-origin.z)/fixture[2].normalized().z
				var first: Dictionary=row.structural_first
				var closes: bool=first.hit and first.role not in ["shell","glazing"] and first.distance<=wall_distance+.05
				row.aft_structural_closure={"closed":closes,"local_max_distance":wall_distance+.05}
				if reliability.reliable:aft_reliable+=1;aft_closed=aft_closed and closes
			output.known_candidates.append(row)
	check("known candidate views retain explicit reachability evidence",output.known_candidates.size()==54)
	check("confirmed aft seam neighbourhoods remain physically reachable",aft_reliable==45,"reliable="+str(aft_reliable))
	check("actual local aft wall closes original seam rays without furniture",aft_reliable==45 and aft_closed)

func canopy_physics_neighbourhoods() -> void:
	output.canopy_physics=[]
	var clear:=true
	var player: CharacterBody3D=t.game.player
	var direction:=Vector3(0,.342020154,-.939692616).normalized()
	for x in [-1.25,-.75,-.25,.25,.75,1.25]:
		var origin:=Vector3(x,1.64199996,-5.75)
		var rays: Array=[]
		for dx in [-.002,0.0,.002]:
			for dy in [-.002,0.0,.002]:
				var eye: Vector3=origin+Vector3(dx,dy,0)
				var row:=classify(eye,direction,"closed")
				rays.append(row);clear=clear and row.physics_first.hit
		var center: Vector3=origin-Vector3(0,.76,0)
		var initial: Array=ship.get_world_3d().direct_space_state.intersect_shape(actual_capsule(center),4)
		var occupied: Array=[]
		for hit in initial:occupied.append(str(hit.collider.get_path()))
		var collision:=KinematicCollision3D.new()
		var transform:=Transform3D(ship.global_basis,ship.to_global(origin-Vector3(0,1.68,0)))
		var motion: Vector3=ship.global_basis*direction*4.0
		var blocked: bool=player.test_move(transform,motion,collision)
		output.canopy_physics.append({"origin":xyz(origin),"neighbourhood_metres":.002,"rays":rays,"capsule_initial_colliders":occupied,"actual_capsule_blocked":blocked,"capsule_collider":str(collision.get_collider().get_path()) if blocked else "","capsule_contact":xyz(ship.to_local(collision.get_position())) if blocked else [],"capsule_travel":xyz(ship.global_basis.inverse()*collision.get_travel()) if blocked else []})
	# Keep all six original failed rays and their neighbourhoods as hard coverage.
	# Capsule evidence is diagnostic: another panel can block a human despite a thin ray hole.
	check("front canopy physics closes original rays and 2mm neighbours",clear)

func leaf_gap(door: Node3D) -> float:
	var bounds: Array=[]
	for leaf in door.panels:
		for shape in leaf.find_children("*","CollisionShape3D",true,false):
			if shape.disabled or not shape.shape is BoxShape3D:continue
			var box:=AABB(-shape.shape.size*.5,shape.shape.size)
			bounds.append(door.global_transform.affine_inverse()*shape.global_transform*box);break
	if bounds.size()!=2:return -1
	return bounds[1].position.x-bounds[0].end.x

func door_states() -> void:
	var space:=ship.get_world_3d().direct_space_state
	for door in ship.doors:
		var all_ok:=true;var rows: Array=[]
		door.progress=1.0;door._physics_process(0);await t.physics_frame
		var highest_floor: float=-INF
		for z in [-1.0,0.0,1.0]:
			var floor_hit:=physical_ray(ship.to_local(door.to_global(Vector3(0,.30,z))),ship.to_local(door.to_global(Vector3(0,-.30,z))))
			if floor_hit.hit:
				var hit_point:=Vector3(floor_hit.point[0],floor_hit.point[1],floor_hit.point[2])
				highest_floor=maxf(highest_floor,door.to_local(ship.to_global(hit_point)).y)
		check("door threshold has real floor support / "+str(door.name),is_finite(highest_floor))
		if not is_finite(highest_floor):continue
		for progress in [0.0,.25,.50,.75,1.0]:
			door.progress=progress;door._physics_process(0);await t.physics_frame
			var gap:=leaf_gap(door)
			var a: Vector3=ship.to_local(door.to_global(Vector3(0,highest_floor+.892,-1.0)))
			var b: Vector3=ship.to_local(door.to_global(Vector3(0,highest_floor+.892,1.0)))
			var query:=actual_capsule(a,b-a)
			var initial: Array=space.intersect_shape(query,4);var cast: PackedFloat32Array=space.cast_motion(query)
			var expected_open: bool=gap>.66
			var clear: bool=initial.is_empty() and cast.size()==2 and cast[0]>=.999
			var physical:=physical_ray(a,b)
			var ok: bool=gap>=0 and initial.is_empty() and clear==expected_open
			rows.append({"progress":progress,"actual_leaf_gap":gap,"expected_capsule_pass":expected_open,"clear":clear,"initial_overlap":not initial.is_empty(),"safe_fraction":cast[0] if cast.size()==2 else -1,"centre_ray":physical,"passed":ok})
			all_ok=all_ok and ok
		output.doors.append({"door":str(door.get_path()),"states":rows})
		check("actual capsule follows real leaf opening / "+str(door.name),all_ok,JSON.stringify(rows))
	structural.set_doors(true);await t.physics_frame

func lift_states() -> void:
	var h=t.game.cargo_handling;var freight=ship.get_node("ShipBoarding/ShipFreight")
	var space:=ship.get_world_3d().direct_space_state
	var landing_mesh: MeshInstance3D=ship.get_node("ShipBoarding/BoardingCassette/BoardingLanding")
	var landing_bounds: AABB=ship.global_transform.affine_inverse()*landing_mesh.global_transform*landing_mesh.mesh.get_aabb()
	var platform_mesh: MeshInstance3D=null
	for mesh in freight.platform.find_children("*","MeshInstance3D",true,false):
		if mesh.get_meta("lift_deck",false):platform_mesh=mesh;break
	check("lift bridge references actual deck meshes",platform_mesh!=null)
	if platform_mesh==null:return
	# begin() normally binds these. This isolated fixture must use the same live
	# dependencies without starting an economic transaction or touching a real save.
	h.lift=freight.platform;h.transfer_gate=freight.gate
	check("lift timeline binds real production platform and gate",is_instance_valid(h.lift) and h.lift==freight.platform and is_instance_valid(h.transfer_gate) and h.transfer_gate==freight.gate)
	var expectations: Dictionary={4.5:Vector2(-1.635,0),5.5:Vector2(-.8175,0),6.1:Vector2(0,0),6.65:Vector2(0,1.3),7.4:Vector2(0,1.3),8.25:Vector2(-.8175,0),8.5:Vector2(-1.635,0)}
	var observed_floor:=false;var observed_middle:=false;var observed_aligned:=false;var observed_open_gate:=false
	for time in [4.5,5.5,6.1,6.65,7.4,8.25,8.5]:
		h.machinery_pose(time);await t.physics_frame
		var height: float=freight.platform.position.y
		var expected: Vector2=expectations[time]
		var pose_matches: bool=absf(height-expected.x)<.002 and absf(freight.gate.position.y-expected.y)<.002
		observed_floor=observed_floor or absf(height+1.635)<.002
		observed_middle=observed_middle or (height<-.10 and height> -1.5)
		observed_aligned=observed_aligned or absf(height)<.002
		observed_open_gate=observed_open_gate or freight.gate.position.y>1.2
		var support:=physical_ray(Vector3(6.44,height+.15,0),Vector3(6.44,height-.15,0))
		var supported_y: float=support.point[1] if support.hit else height
		var center:=Vector3(6.44,supported_y+.892,0)
		var overlap: Array=space.intersect_shape(actual_capsule(center),8)
		var paths: Array=[]
		for hit in overlap:paths.append(str(hit.collider.get_path()))
		var gate_open: bool=absf(height)<.02 and freight.gate.position.y>1.2
		var landing:=physical_ray(Vector3(4.85,.30,0),Vector3(4.85,-.30,0))
		var landing_y: float=landing.point[1] if landing.hit else 0.0
		var bridge:=actual_capsule(Vector3(4.85,maxf(landing_y,supported_y)+.892,0),Vector3(1.9,0,0))
		var cast: PackedFloat32Array=space.cast_motion(bridge)
		var clear: bool=cast.size()==2 and cast[0]>=.999
		# This is a cargo lift, with no established passenger-lift contract. Keep full
		# human clearance evidence, but do not silently introduce a new access feature.
		var ok: bool=pose_matches and support.hit and (gate_open or not clear)
		var row: Dictionary={"timeline":time,"platform_height":height,"gate_height":freight.gate.position.y,"expected_platform_height":expected.x,"expected_gate_height":expected.y,"actual_pose_matches":pose_matches,"support":support,"capsule_colliders":paths,"cargo_bridge_aligned":gate_open,"human_capsule_clear":clear,"human_clearance_passed":overlap.is_empty() and clear,"human_access_status":"diagnostic; cargo-only existing mechanism, passenger access not assumed","bridge_fraction":cast[0] if cast.size()==2 else -1,"passed":ok}
		if gate_open:
			var supports: Array=[]
			for x in [3.3,3.6,4.0,4.4,4.8,5.2,5.45,5.55,5.65,6.1,6.5]:
				# A foot-radius sphere tests bridging support without counting overhead
				# rails as a floor. Full-height head clearance is tested above separately.
				var q:=actual_capsule(Vector3(x,.35,0),Vector3(0,-.65,0))
				var foot:=SphereShape3D.new();foot.radius=q.shape.radius;q.shape=foot
				var down: PackedFloat32Array=space.cast_motion(q)
				var supported: bool=down.size()==2 and down[0]<.999
				supports.append({"x":x,"supported":supported,"safe_fraction":down[0] if down.size()==2 else -1})
			row.human_footprint_support=supports
			var wheel_rows: Array=[];var wheels_ok:=true
			var bottom_contacts_ok:=true;var critical_tires:=0
			var rover=t.game.cargo_handling.rover
			var platform_bounds: AABB=ship.global_transform.affine_inverse()*platform_mesh.global_transform*platform_mesh.mesh.get_aabb()
			var gap_mid: float=(landing_bounds.end.x+platform_bounds.position.x)*.5
			var critical_positions: Array=[4.8,5.2,gap_mid,5.9,6.3]
			for wheel in rover.wheels:
				var wheel_offset: Vector3=ship.to_local(wheel.global_position)-ship.to_local(rover.global_position)
				var target_x: float=gap_mid-wheel_offset.x
				if not target_x in critical_positions:critical_positions.append(target_x)
			var deck_step: float=absf(platform_bounds.end.y-landing_bounds.end.y)
			row.actual_bridge_gap={"landing_edge":landing_bounds.end.x,"lift_edge":platform_bounds.position.x,"width":platform_bounds.position.x-landing_bounds.end.x,"midpoint":gap_mid,"landing_top":landing_bounds.end.y,"lift_top":platform_bounds.end.y}
			for x in critical_positions:
				var offset: Vector3=Vector3(x,0,0)-ship.to_local(rover.global_position)
				var contacts: Array=[];var supported_count:=0
				var wheel_contacts:=0
				for wheel in rover.wheels:
					var point: Vector3=ship.to_local(wheel.global_position)+offset
					var hit:=physical_ray(Vector3(point.x,.20,point.z),Vector3(point.x,-.15,point.z))
					if hit.hit:supported_count+=1
					var tire: MeshInstance3D=null
					for mesh in wheel.get_children():
						if mesh is MeshInstance3D and mesh.mesh is CylinderMesh:tire=mesh;break
					var radius: float=tire.mesh.top_radius if tire!=null else -1.0
					var contact_paths: Array=[]
					if radius>0:
						# For a horizontal bridge, the circular wheel's vertical cross-section
						# is the same as this radius sphere. This is contact evidence, not
						# a claim that the cosmetic rover has simulated suspension dynamics.
						var query:=actual_capsule(point)
						var sphere:=SphereShape3D.new();sphere.radius=radius;query.shape=sphere;query.margin=.001
						for overlap_hit in space.intersect_shape(query,8):contact_paths.append(str(overlap_hit.collider.get_path()))
					if not contact_paths.is_empty():wheel_contacts+=1
					var contact_row: Dictionary={"center":xyz(point),"actual_tire_radius":radius,"wheel_bottom":point.y-radius,"support_ray":hit,"radius_contact_colliders":contact_paths,"contact":not contact_paths.is_empty()}
					if absf(point.x-gap_mid)<.002:
						critical_tires+=1
						var width: float=tire.mesh.height if tire!=null else 0.0
						var bottom_rays: Array=[];var carried: bool=radius>0 and width>0 and deck_step<=.02
						for dz in [-width*.3,0.0,width*.3]:
							var bottom: Vector3=point-Vector3(0,radius,0)+Vector3(0,0,dz)
							var floor_hit:=physical_ray(bottom+Vector3.UP*.03,bottom-Vector3.UP*.04)
							var supported: bool=false
							if floor_hit.hit:
								var support_delta: float=float(floor_hit.point[1])-bottom.y
								# Existing decks differ by 10 mm. Allow only that actual step
								# plus 2 mm precision, and require a horizontal underside support.
								supported=float(floor_hit.normal[1])>.90 and support_delta>=-.002 and support_delta<=deck_step+.002
							carried=carried and supported
							bottom_rays.append({"wheel_bottom":xyz(bottom),"physics":floor_hit,"supported":supported})
						contact_row.critical_bridge_tire=true;contact_row.actual_tire_width=width;contact_row.bottom_support_rays=bottom_rays;contact_row.bottom_carried=carried
						bottom_contacts_ok=bottom_contacts_ok and carried
					contacts.append(contact_row)
				wheels_ok=wheels_ok and supported_count>=2
				wheel_rows.append({"rover_x":x,"supported_wheels":supported_count,"contacting_tires":wheel_contacts,"all_tires_contact":wheel_contacts==rover.wheels.size(),"contacts":contacts})
			row.actual_wheel_support=wheel_rows
			row.critical_tire_count=critical_tires;row.critical_bottom_support_passed=critical_tires>=4 and bottom_contacts_ok
			check("real tire bottoms have upward bridge support at critical positions / "+str(time),critical_tires>=4 and bottom_contacts_ok)
			row.passed=ok and wheels_ok and critical_tires>=4 and bottom_contacts_ok;ok=row.passed
		output.lift.append(row)
		check("lift support gate and bridge / "+str(time),ok,JSON.stringify(row))
	check("lift actually exercises floor intermediate aligned and open gate states",observed_floor and observed_middle and observed_aligned and observed_open_gate)

func boarding_states() -> void:
	var boarding=ship.get_node("ShipBoarding")
	output.boarding=[]
	for extension in [0.0,.25,.50,.75,1.0]:
		boarding.extension=extension;boarding.pose();t.game.flight.update_boarding_access()
		await t.physics_frame;await t.physics_frame
		var deployed: bool=boarding.is_deployed()
		var hit:=physical_ray(Vector3(2.9,1.2,0),Vector3(3.8,1.2,0))
		var barrier: String=str(t.game.flight.airlock_barrier.get_path())
		var guarded: bool=hit.hit and str(hit.get("path","")).begins_with(barrier+"/")
		var ok: bool=ship.doors[1].locked==(not deployed) and (guarded if not deployed else not hit.hit)
		var stale_walk: Array=[]
		if not deployed:
			for body in boarding.colliders+boarding.freight.colliders:
				if (body.collision_layer&1)!=0:stale_walk.append(str(body.get_path()))
			ok=ok and stale_walk.is_empty()
		var row: Dictionary={"extension":extension,"deployed":deployed,"door_locked":ship.doors[1].locked,"guard_ray":hit,"stale_walk_surfaces":stale_walk,"passed":ok}
		output.boarding.append(row);check("inaccessible stowed or moving mechanism remains guarded / "+str(extension),ok,JSON.stringify(row))

func clip_to_plane(points: Array, plane: Plane) -> Array:
	var result: Array=[]
	for i in points.size():
		var a: Vector3=points[i];var b: Vector3=points[(i+1)%points.size()]
		var da: float=plane.distance_to(a);var db: float=plane.distance_to(b)
		if da>=0:result.append(a)
		if da*db<0:result.append(a.lerp(b,da/(da-db)))
	return result

func threshold_shape(mesh: MeshInstance3D) -> CollisionShape3D:
	for shape in mesh.find_children("*","CollisionShape3D",true,false):
		if not shape.disabled and shape.shape is BoxShape3D:return shape
	return null

func threshold_visual_clearance(mesh: MeshInstance3D, base: CollisionShape3D, vertices: PackedVector3Array) -> Dictionary:
	var relative: Transform3D=base.global_transform.affine_inverse()*mesh.global_transform
	var half: Vector3=base.shape.size*.5
	var planes: Array=[Plane(Vector3.RIGHT,-half.x),Plane(Vector3.LEFT,-half.x),Plane(Vector3.BACK,-half.z),Plane(Vector3.FORWARD,-half.z)]
	var minimum:=INF;var maximum: float=-INF;var clipped_faces:=0
	for i in range(0,vertices.size(),3):
		var polygon: Array=[relative*vertices[i],relative*vertices[i+1],relative*vertices[i+2]]
		for plane in planes:
			polygon=clip_to_plane(polygon,plane)
			if polygon.size()<3:break
		if polygon.size()<3:continue
		clipped_faces+=1
		for point in polygon:
			minimum=minf(minimum,point.y);maximum=maxf(maximum,point.y)
	var penetrates: bool=clipped_faces>0 and minimum<half.y-.00025 and maximum> -half.y+.00025
	return {"clipped_faces":clipped_faces,"guide_bottom_local":minimum if is_finite(minimum) else null,"base_top_local":half.y,"vertical_clearance":minimum-half.y if is_finite(minimum) else null,"penetrates_beyond_tolerance":penetrates,"tolerance_m":.00025}

func guard_progress(target: float) -> float:
	# Invert the smooth guard interval only to request a pose. Verify the observed
	# production guard_fold below, so a no-op fixture cannot report successful coverage.
	var low:=0.0;var high:=1.0
	for i in 24:
		var middle: float=(low+high)*.5
		if smoothstep(0,1,middle)<target:low=middle
		else:high=middle
	return lerpf(.93,1.0,(low+high)*.5)

func boarding_extension(progress: float) -> float:
	var boarding=ship.get_node("ShipBoarding")
	var low:=0.0;var high:=1.0
	for i in 24:
		var middle: float=(low+high)*.5
		if boarding.bay.mechanism_progress(middle)<progress:low=middle
		else:high=middle
	return (low+high)*.5

func threshold_load_width(plate: MeshInstance3D) -> Dictionary:
	var rover=t.game.cargo_handling.rover
	var low:=INF;var high: float=-INF;var wheels: Array=[]
	for wheel in rover.wheels:
		for mesh in wheel.get_children():
			if not mesh is MeshInstance3D or not mesh.mesh is CylinderMesh:continue
			var center: Vector3=rover.to_local(wheel.global_position)
			var half_width: float=mesh.mesh.height*.5
			low=minf(low,center.z-half_width);high=maxf(high,center.z+half_width)
			wheels.append({"center_z":center.z,"actual_tire_width":mesh.mesh.height,"actual_radius":mesh.mesh.top_radius})
	var chassis_bounds: Array=[]
	for shape in rover.chassis.find_children("*","CollisionShape3D",true,false):
		if not shape.shape is BoxShape3D:continue
		var bounds: AABB=rover.global_transform.affine_inverse()*shape.global_transform*AABB(-shape.shape.size*.5,shape.shape.size)
		low=minf(low,bounds.position.z);high=maxf(high,bounds.end.z)
		chassis_bounds.append([bounds.position.z,bounds.end.z])
	var visual_bounds: Array=[]
	for mesh in rover.chassis.find_children("*","MeshInstance3D",true,false):
		if mesh.mesh==null:continue
		var bounds: AABB=rover.global_transform.affine_inverse()*mesh.global_transform*mesh.mesh.get_aabb()
		low=minf(low,bounds.position.z);high=maxf(high,bounds.end.z)
		visual_bounds.append([bounds.position.z,bounds.end.z])
	var cargo: BoxShape3D=t.game.cargo_handling.carrier_shape.shape
	low=minf(low,-cargo.size.z*.5);high=maxf(high,cargo.size.z*.5)
	var bounds: AABB=ship.global_transform.affine_inverse()*plate.global_transform*plate.mesh.get_aabb()
	return {"wheel_dimensions":wheels,"actual_chassis_z_bounds":chassis_bounds,"actual_chassis_visible_z_bounds":visual_bounds,"actual_cargo_width":cargo.size.z,"required_z":[low,high],"plate_z":[bounds.position.z,bounds.end.z],"passed":not wheels.is_empty() and bounds.position.z<=low-.002 and bounds.end.z>=high+.002}

func threshold_states() -> void:
	var boarding=ship.get_node("ShipBoarding");var freight=boarding.freight
	var selected: MeshInstance3D=freight.gate_base
	for property in freight.get_property_list():
		if property.name=="threshold" and freight.get("threshold") is MeshInstance3D:selected=freight.get("threshold")
	var meshes: Array=[freight.gate_base]
	if selected!=freight.gate_base:meshes.append(selected)
	var audit: Dictionary={"method":"actual guide triangles and collision shapes against original beam and selected threshold; selected threshold against all other ship/boarding/freight bodies, including original beam","selected_threshold":str(selected.get_path()),"legacy_fallback":selected==freight.gate_base,"surface_contact_tolerance_m":.00025,"states":[]}
	output.threshold=audit
	var all_bodies: Array=t.game.find_children("*","CollisionObject3D",true,false)
	var targets: Array=[]
	for mesh in meshes:
		var shape: CollisionShape3D=threshold_shape(mesh)
		check("threshold beam or plate has actual collision shape / "+str(mesh.get_path()),shape!=null)
		if shape==null:return
		var excluded: Array[RID]=[]
		for body in all_bodies:
			if body!=shape.get_parent():excluded.append(body.get_rid())
		targets.append({"mesh":mesh,"shape":shape,"exclude":excluded})
	var external_exclude: Array[RID]=[]
	var selected_shape: CollisionShape3D=threshold_shape(selected)
	for body in all_bodies:
		if not ship.is_ancestor_of(body) or body==selected_shape.get_parent():external_exclude.append(body.get_rid())
	var guides: Array=[]
	for mesh in freight.guides:
		var shape: CollisionShape3D=threshold_shape(mesh)
		check("guide supplies actual box and visible triangles / "+str(mesh.get_path()),shape!=null and mesh.mesh!=null)
		if shape!=null:guides.append({"mesh":mesh,"shape":shape,"faces":mesh.mesh.get_faces()})
	if guides.size()!=freight.guides.size():return
	var poses: Array=[]
	for i in 101:poses.append({"phase":"whole_boarding_pose","extension":i/100.0,"guard_target":-1.0})
	for i in 101:poses.append({"phase":"guard_fold","extension":boarding_extension(guard_progress(i/100.0)),"guard_target":i/100.0})
	freight.packing=false;freight.platform.position.y=-1.635;freight.gate.position.y=0;boarding.extension=1;boarding.pose()
	var load_width:=threshold_load_width(selected);audit.load_width=load_width
	check("threshold spans actual tires chassis and cargo footprint",load_width.passed,JSON.stringify(load_width))
	var physical_ok:=true;var visual_ok:=true;var actual_poses:=true;var external_ok:=true;var beam_plate_ok:=true
	var minimum_guard:=INF;var maximum_guard: float=-INF
	var space:=ship.get_world_3d().direct_space_state
	for pose in poses:
		boarding.extension=pose.extension;boarding.pose();t.game.flight.update_boarding_access();await t.physics_frame
		var observed: float=freight.guard_fold
		minimum_guard=minf(minimum_guard,observed);maximum_guard=maxf(maximum_guard,observed)
		var matches: bool=pose.guard_target<0 or absf(observed-pose.guard_target)<.001
		actual_poses=actual_poses and matches
		var rows: Array=[]
		for target in targets:
			for guide in guides:
				var query:=PhysicsShapeQueryParameters3D.new()
				var shape: BoxShape3D=guide.shape.shape.duplicate();shape.size-=Vector3.ONE*.00050
				query.shape=shape;query.transform=guide.shape.global_transform;query.margin=0;query.collision_mask=17;query.exclude=target.exclude
				var hits: Array=space.intersect_shape(query,8)
				var paths: Array=[]
				for hit in hits:paths.append(str(hit.collider.get_path()))
				var geometry:=threshold_visual_clearance(guide.mesh,target.shape,guide.faces)
				physical_ok=physical_ok and hits.is_empty();visual_ok=visual_ok and not geometry.penetrates_beyond_tolerance
				rows.append({"target":str(target.mesh.get_path()),"guide":str(guide.mesh.get_path()),"stage":guide.mesh.get_meta("stage",-1),"visible_geometry":geometry,"inset_collision_hits":paths,"physics_clear":hits.is_empty()})
		var external: Array=[]
		var beam_plate: Dictionary={}
		if selected!=freight.gate_base:
			beam_plate=threshold_visual_clearance(freight.gate_base,selected_shape,freight.gate_base.mesh.get_faces())
			beam_plate_ok=beam_plate_ok and not beam_plate.penetrates_beyond_tolerance
		for target in targets:
			if target.mesh!=selected:continue
			var query:=PhysicsShapeQueryParameters3D.new()
			var shape: BoxShape3D=target.shape.shape.duplicate();shape.size-=Vector3.ONE*.00050
			query.shape=shape;query.transform=target.shape.global_transform;query.margin=0;query.collision_mask=17;query.exclude=external_exclude
			for hit in space.intersect_shape(query,16):external.append(str(hit.collider.get_path()))
		external_ok=external_ok and external.is_empty()
		audit.states.append({"phase":pose.phase,"boarding_extension":pose.extension,"guard_target":pose.guard_target,"guard_observed":observed,"pose_matches":matches,"guides":rows,"beam_against_plate_visible_geometry":beam_plate,"all_other_shape_hits":external})
	audit.pose_count=poses.size();audit.guard_min=minimum_guard;audit.guard_max=maximum_guard
	check("threshold sweep observes full production guard interval and both ends",actual_poses and minimum_guard<.001 and maximum_guard>.999,"poses="+str(poses.size()))
	check("guide visible triangles do not pass through threshold beyond surface seating",visual_ok)
	check("guide collision envelopes do not penetrate threshold beyond surface seating",physical_ok)
	check("new threshold does not penetrate original beam beyond surface seating",beam_plate_ok)
	check("selected threshold clears all other ship boarding and freight bodies across deployment",external_ok)

func run(harness: SceneTree) -> void:
	t=harness;ship=t.game.ship
	var g=t.game;var p=g.player
	if DisplayServer.get_name()!="headless" or not "--logic-only" in OS.get_cmdline_user_args() or not g.auto_mode or not g.mission.path.begins_with("res://artifacts/"):
		check("approved isolated headless context",false);return
	if p.seated or g.orbit.external or g.flight.dock.is_empty():check("requires docked walking fixture",false);return
	var data: Dictionary=g.mission.data.duplicate(true);var token: String=g.mission.disk_token()
	var saved: Dictionary={"transform":p.transform,"camera":p.camera.transform,"active":p.active,"testing":p.testing,"direction":p.test_direction,"velocity":p.velocity,"phase":p.phase,"physics":p.is_physics_processing(),"cargo_process":g.cargo_handling.is_processing(),"cargo_physics":g.cargo_handling.is_physics_processing(),"aligning":g.cargo_handling.aligning,"cargo_lift":g.cargo_handling.lift,"cargo_gate":g.cargo_handling.transfer_gate,"flight_process":g.flight.is_processing(),"flight_physics":g.flight.is_physics_processing()}
	var door_saved: Array=[]
	for door in ship.doors:
		var poses: Array=[]
		for leaf in door.panels:poses.append(leaf.transform)
		door_saved.append({"node":door,"progress":door.progress,"locked":door.locked,"service_open":door.service_open,"opening":door.opening,"processing":door.is_physics_processing(),"poses":poses})
	var boarding=ship.get_node("ShipBoarding");var freight=boarding.freight
	var saved_extension: float=boarding.extension
	var saved_threshold: MeshInstance3D=null
	for property in freight.get_property_list():
		if property.name=="threshold":saved_threshold=freight.get("threshold")
	var mechanism: Array=[]
	for node in [boarding]+boarding.find_children("*","Node3D",true,false):mechanism.append([node,node.transform])
	var collision_state: Array=[];var shape_state: Array=[]
	for node in ship.find_children("*","CollisionObject3D",true,false):collision_state.append([node,node.collision_layer,node.collision_mask])
	for node in ship.find_children("*","CollisionShape3D",true,false):shape_state.append([node,node.disabled])
	var fields: Dictionary={}
	for key in ["entry_open","packing","captured_height","captured_gate","reach","mast_fold","guard_fold"]:fields[key]=freight.get(key)
	p.set_physics_process(false);p.active=false;p.test_direction=Vector3.ZERO;p.velocity=Vector3.ZERO
	g.cargo_handling.set_process(false);g.cargo_handling.set_physics_process(false);g.cargo_handling.aligning=false
	g.flight.set_process(false);g.flight.set_physics_process(false)
	for body in g.find_children("*","CollisionObject3D",true,false):
		if not ship.is_ancestor_of(body):physical_exclude.append(body.get_rid())
	var threshold_only: bool="--threshold-only" in OS.get_cmdline_user_args()
	output.mode="threshold_only" if threshold_only else "full_integrity"
	if not threshold_only:
		structural=Structural.new();structural.t=t;structural.ship=ship
		structural.set_doors(true);await t.physics_frame;await t.physics_frame
		var sampled: Dictionary=structural.views();output.rejected_views=sampled.rejected;output.connected_count=sampled.connected_count
		output.views=[]
		for view in sampled.accepted:
			var row: Dictionary=view.duplicate();row.origin=xyz(view.origin);output.views.append(row)
		check("sampling uses physically connected standing graph",sampled.seed>=0)
		structural.set_doors(false);await t.physics_frame;await t.physics_frame
		var built: bool=structural.collect(false) and collect(false)
		check("structural and all-visible real-cull BVHs build",built and structural.issues.is_empty() and issues.is_empty(),JSON.stringify({"structural":structural.issues,"visible":issues}))
		if built:full_scan(sampled);old_candidates(sampled);canopy_physics_neighbourhoods()
		await door_states()
		# Walk the real character through all four rooms; no system input or save changes.
		p.set_physics_process(true);p.testing=true;p.active=true
		var walked: bool=await t.route([Vector3(0,0,-5.7),Vector3(0,0,-3.6),Vector3(0,0,2.8),Vector3(0,0,7.8),Vector3(0,0,8.8)],"ship integrity / real character reaches four cabin cores")
		output.real_character_route_passed=walked
		p.set_physics_process(false);p.transform=saved.transform;p.test_direction=Vector3.ZERO;p.velocity=Vector3.ZERO
		await boarding_states()
		await lift_states()
	await threshold_states()
	boarding.extension=saved_extension
	for pair in mechanism:pair[0].transform=pair[1]
	for key in fields:freight.set(key,fields[key])
	for item in collision_state:item[0].collision_layer=item[1];item[0].collision_mask=item[2]
	for item in shape_state:item[0].set_deferred("disabled",item[1])
	for item in door_saved:
		var door: Node3D=item.node
		door.progress=item.progress;door.locked=item.locked;door.service_open=item.service_open;door.opening=item.opening
		for i in door.panels.size():door.panels[i].transform=item.poses[i]
		door.set_physics_process(item.processing)
	p.transform=saved.transform;p.camera.transform=saved.camera;p.active=saved.active;p.testing=saved.testing;p.test_direction=saved.direction;p.velocity=saved.velocity;p.phase=saved.phase;p.set_physics_process(saved.physics)
	g.cargo_handling.aligning=saved.aligning;g.cargo_handling.set_process(saved.cargo_process);g.cargo_handling.set_physics_process(saved.cargo_physics)
	g.cargo_handling.lift=saved.cargo_lift;g.cargo_handling.transfer_gate=saved.cargo_gate
	g.flight.set_process(saved.flight_process);g.flight.set_physics_process(saved.flight_physics)
	var restored: bool=is_equal_approx(boarding.extension,saved_extension)
	for pair in mechanism:restored=restored and pair[0].transform.is_equal_approx(pair[1])
	if saved_threshold!=null:restored=restored and freight.get("threshold")==saved_threshold
	output.mechanism_restoration={"node_transforms":mechanism.size(),"threshold_reference_preserved":saved_threshold==null or freight.get("threshold")==saved_threshold,"passed":restored}
	check("inspection restores all boarding transforms and new threshold reference",restored)
	output.skipped_visual_materials=skipped_materials
	check("inspection preserves synthetic campaign and save",g.mission.data==data and g.mission.disk_token()==token)
	write_json("ship-integrity.json",output)
