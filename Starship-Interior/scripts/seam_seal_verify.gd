extends "res://scripts/ship_integrity_verify.gd"
## GAME-012: preserve interior seals and freeze actual exterior exposure witnesses.
## Geometric mismatch, reachable exposure, and unlocated screenshot lines stay separate.
const EnvelopeSource=preload("res://src/interior_envelope.gd")
var exterior_collecting: bool=false
var exterior_surface_kinds: Dictionary={}
# Existing pressed-front panels each reserve .0015m (hull_surface.plate),
# making a .003m designed joint. Do not tune this bound to observed failures.
const EXTERIOR_JOINT_BAND: float=.0015*2

func role(mesh: MeshInstance3D, bounds: AABB) -> String:
	var known: String=super.role(mesh,bounds)
	# Exterior rays must include the entire visible ship, rather than an ROI
	# whose missing neighbours could turn a cropped scene into a false hole.
	return "visible_occluder" if exterior_collecting and known.is_empty() else known

func check(title: String, ok: bool, detail: String="") -> void:
	t.check("seam seal / "+title,ok,detail)

func boundary_edges(mesh: MeshInstance3D) -> Array:
	var counts: Dictionary={};var edges: Dictionary={}
	var pose: Transform3D=ship.global_transform.affine_inverse()*mesh.global_transform
	var vertices: PackedVector3Array=mesh.mesh.get_faces()
	for i in range(0,vertices.size(),3):
		for j in 3:
			var a: Vector3=pose*vertices[i+j];var b: Vector3=pose*vertices[i+(j+1)%3]
			if a.distance_to(b)<.000001:continue
			var keys: Array=[str(a.snapped(Vector3.ONE*.000001)),str(b.snapped(Vector3.ONE*.000001))];keys.sort()
			var key: String="/".join(keys)
			counts[key]=int(counts.get(key,0))+1;edges[key]=[a,b]
	var result: Array=[]
	for key in counts:
		if counts[key]==1:result.append(edges[key])
	return result

func nearest_boundary(point: Vector3, edges: Array) -> Dictionary:
	var best:=INF;var found: Array=[];var closest:=Vector3.ZERO
	for edge in edges:
		var sample: Vector3=Geometry3D.get_closest_point_to_segment(point,edge[0],edge[1])
		var distance: float=point.distance_to(sample)
		if distance<best:best=distance;found=[xyz(edge[0]),xyz(edge[1])];closest=sample
	return {"distance":best,"edge":found,"closest":xyz(closest)}

func local_corners(sampled: Dictionary) -> void:
	var skin: MeshInstance3D=ship.get_node("CockpitLowerPressureSkin")
	var skin_edges: Array=boundary_edges(skin)
	output.corners=[];output.sight_lines=[];output.front_eye_diagnostics=[]
	var views: Array=[]
	for view in sampled.accepted:
		if view.room=="cockpit" and (view.kind=="actual seated camera" or view.origin.z< -7.0):views.append(view)
	check("local sight diagnostics include connected standing and real seated eyes",views.size()>=3)
	for side in [-1,1]:
		var pane: MeshInstance3D=ship.get_node("CanopyPort" if side<0 else "CanopyStarboard")
		var rear: Array=EnvelopeSource.aperture_edge(pane,false);rear.sort_custom(func(a,b):return a.y<b.y)
		var corner: Vector3=rear[0]
		var upper_direction: Vector3=(rear[1]-corner).normalized()
		var incoming:=Vector3.ZERO
		for edge in skin_edges:
			for j in 2:
				var a: Vector3=edge[j];var b: Vector3=edge[1-j]
				if a.distance_to(corner)<.00001 and b.y<corner.y and absf(b.z-corner.z)<.00001:incoming=(b-corner).normalized()
		var wall: MeshInstance3D=ship.get_node("CockpitWindowReturnLeft" if side<0 else "CockpitWindowReturnRight")
		var edges: Array=boundary_edges(wall)
		var points: Array=[corner,corner+incoming*.002,corner+upper_direction*.002]
		var rows: Array=[];var continuous: bool=incoming.length()>.9 and not edges.is_empty()
		for point in points:
			var distance: Dictionary=nearest_boundary(point,edges)
			continuous=continuous and distance.distance<=.0005
			rows.append({"target":xyz(point),"actual_return_boundary":distance})
		var skin_match: Dictionary=nearest_boundary(corner,skin_edges)
		var corner_row: Dictionary={"side":side,"actual_aperture_corner":xyz(corner),"skin_path":str(skin.get_path()),"return_path":str(wall.get_path()),"skin_boundary":skin_match,"neighbours":rows,"continuous":continuous,"tolerance_m":.0005}
		output.corners.append(corner_row)
		check("installed lower skin and window return meet the actual aperture corner / "+str(side),continuous and skin_match.distance<=.0005,JSON.stringify(corner_row))
		var no_exposure:=true;var reached:=0
		for view in views:
			for shift in [Vector3.ZERO,Vector3(-.002,0,0),Vector3(.002,0,0)]:
				var eye: Vector3=view.origin+shift
				var reliable: Dictionary={"reliable":true,"reason":"actual seated camera"} if view.kind=="actual seated camera" else reachable(eye,sampled)
				for point in points:
					var row: Dictionary=classify(eye,(point-eye).normalized(),"closed")
					row.view=view.id;row.side=side;row.target=xyz(point);row.reachability=reliable
					output.sight_lines.append(row)
					if reliable.reliable:
						reached+=1
						no_exposure=no_exposure and not row.classification in ["actual_outward_miss","visible_shell_first"]
		check("reachable local window corner rays retain real lining or legitimate glazing / "+str(side),reached>0 and no_exposure,"reliable_rays="+str(reached))
		# A source boundary defect can be hidden from normal standing eyes. Keep
		# console-obstructed front eyes explicit; never count them as reachable leaks.
		var front_eye:=Vector3(side*1.25,1.642,-8.25)
		var reliability: Dictionary=reachable(front_eye,sampled)
		var front: Dictionary=classify(front_eye,(corner-front_eye).normalized(),"closed")
		front.reachability=reliability;front.counted_as_reachable_exposure=false
		output.front_eye_diagnostics.append(front)

func station_signs() -> void:
	var hangar: Node3D=t.game.flight.hangars.get(t.game.flight.dock)
	output.station={"screenshot_object":"station transit gate, identified by actual TRANSIT text and gate geometry","diagonal_line_source":"unresolved; label orientation or local corner repair does not prove this line fixed","signs":[]}
	if hangar==null:check("docked station hangar exists",false);return
	var count:=0
	for label in hangar.find_children("*","Label3D",true,false):
		if not label.text.contains("TRANSIT"):continue
		count+=1
		var observer: Vector3=hangar.to_global(Vector3(0,label.position.y,0))
		var inward: Vector3=(observer-label.global_position).normalized()
		var front: Vector3=label.global_basis.z.normalized()
		var facing: float=front.dot(inward)
		var row: Dictionary={"path":str(label.get_path()),"text":label.text,"hangar_position":xyz(label.position),"front_world":xyz(front),"toward_interior_world":xyz(inward),"front_dot_interior":facing,"double_sided":label.double_sided}
		output.station.signs.append(row)
		check("station transit lettering presents its front toward the hall / "+str(count),facing>.99,JSON.stringify(row))
	check("both real station transit gate signs were inspected",count==2)

func lower_return_grid(sampled: Dictionary) -> void:
	output.lower_return_grid={"diagnostic_only":false,"forbidden_first_roles":["shell","no_visible_hit"],"step_m":.005,"target_abs_x":2.65,"target_y":[1.02,1.90],"target_z":[-7.95,-7.30],"groups":[]}
	for side in [-1,1]:
		var selected: Array=[]
		for view in sampled.accepted:
			if view.kind=="actual seated camera" or (view.room=="cockpit" and view.origin.z< -7.0 and signf(view.origin.x)==side):selected.append(view)
		for view in selected:
			var reliable: Dictionary={"reliable":true,"reason":"actual seated camera"} if view.kind=="actual seated camera" else reachable(view.origin,sampled)
			var group: Dictionary={"side":side,"view":view.id,"origin":xyz(view.origin),"reachability":reliable,"counts":{},"rays":0,"problem_samples":[]}
			output.lower_return_grid.groups.append(group)
			if not reliable.reliable:
				check("dense lower return grid has no visible shell or miss / "+str(side)+" / "+view.id,false,"reference eye is no longer reachable")
				continue
			for iy in 177:
				for iz in 131:
					var target:=Vector3(side*2.65,1.02+iy*.005,-7.95+iz*.005)
					var direction: Vector3=(target-view.origin).normalized()
					var hit: Dictionary=trace(view.origin,direction)
					var kind: String=hit.role if hit.hit else "no_visible_hit"
					group.counts[kind]=int(group.counts.get(kind,0))+1;group.rays+=1
					if kind in ["shell","no_visible_hit"] and group.problem_samples.size()<64:
						var row: Dictionary=classify(view.origin,direction,"closed")
						row.target=xyz(target);group.problem_samples.append(row)
			var clear: bool=group.rays==23187 and int(group.counts.get("shell",0))==0 and int(group.counts.get("no_visible_hit",0))==0
			check("dense lower return grid has no visible shell or miss / "+str(side)+" / "+view.id,clear,JSON.stringify({"rays":group.rays,"counts":group.counts}))
	check("dense lower return grid retains both standing and seated views on both sides",output.lower_return_grid.groups.size()==4)

func old_exposure_neighbourhoods(sampled: Dictionary) -> void:
	# Frozen indices of ALL 25 actual baseline2 exposures on the unchanged 5mm
	# target plane. Do not select probes from a repair's new vertices or outcomes.
	var fixtures: Array=[
		{"side":-1,"kind":"standing","indices":[Vector2i(160,35),Vector2i(161,35),Vector2i(161,36),Vector2i(162,35),Vector2i(163,35)]},
		{"side":-1,"kind":"pilot","indices":[Vector2i(167,25),Vector2i(168,25),Vector2i(169,25),Vector2i(170,25),Vector2i(171,25),Vector2i(173,24)]},
		{"side":1,"kind":"standing","indices":[Vector2i(160,35),Vector2i(161,35),Vector2i(161,36),Vector2i(162,35),Vector2i(162,36),Vector2i(163,35)]},
		{"side":1,"kind":"pilot","indices":[Vector2i(167,25),Vector2i(168,25),Vector2i(169,25),Vector2i(170,25),Vector2i(171,25),Vector2i(171,26),Vector2i(172,25),Vector2i(173,24)]}
	]
	output.old_exposure_neighbourhoods=[]
	for fixture in fixtures:
		var view: Dictionary={}
		var reference:=Vector3(fixture.side*1.25,1.64199996,-7.25)
		for candidate in sampled.accepted:
			if (fixture.kind=="pilot" and candidate.kind=="actual seated camera") or (fixture.kind=="standing" and candidate.kind!="actual seated camera" and candidate.origin.distance_to(reference)<.01):view=candidate;break
		var audit: Dictionary={"side":fixture.side,"kind":fixture.kind,"reference_count":fixture.indices.size(),"source":"actual v76 baseline2 lower grid exposures","rows":[],"passed":not view.is_empty()}
		output.old_exposure_neighbourhoods.append(audit)
		if not view.is_empty():
			for dx in [-.002,0.0,.002]:
				var eye: Vector3=view.origin+Vector3(dx,0,0)
				var reliability: Dictionary={"reliable":true,"reason":"actual seated camera with 2mm eye neighbourhood"} if fixture.kind=="pilot" else reachable(eye,sampled)
				audit.passed=audit.passed and reliability.reliable
				for index in fixture.indices:
					var base:=Vector3(fixture.side*2.65,1.02+index.x*.005,-7.95+index.y*.005)
					for dy in [-.002,0.0,.002]:
						for dz in [-.002,0.0,.002]:
							var target: Vector3=base+Vector3(0,dy,dz)
							var row: Dictionary=classify(eye,(target-eye).normalized(),"closed")
							row.reference_grid_index=[index.x,index.y];row.reference_target=xyz(base);row.target=xyz(target);row.reachability=reliability
							var clear: bool=row.visible_first.hit and not row.iteration_limit and not row.classification in ["actual_outward_miss","visible_shell_first"]
							audit.passed=audit.passed and clear
							audit.rows.append(row)
		audit.passed=audit.passed and audit.rows.size()==fixture.indices.size()*27
		check("all old lower seam exposures and 2mm neighbourhoods are covered / "+str(fixture.side)+" / "+fixture.kind,audit.passed,"references="+str(fixture.indices.size())+" rays="+str(audit.rows.size()))

func sun_geometry(hangar: Node3D, sun: DirectionalLight3D) -> Dictionary:
	var cast_faces:=PackedVector3Array();var visible_faces:=PackedVector3Array()
	var casters: Array=[];var receivers: Array=[]
	var bounds:=AABB(Vector3(-32,-4,-60),Vector3(64,34,120))
	var caster_mask: int=sun.get("shadow_caster_mask")
	for root in [ship,hangar.get_parent()]:
		for mesh in root.find_children("*","MeshInstance3D",true,false):
			if mesh.mesh==null or not mesh.is_visible_in_tree():continue
			if root!=ship and not bounds.intersects(hangar.global_transform.affine_inverse()*mesh.global_transform*mesh.mesh.get_aabb()):continue
			var pose: Transform3D=ship.global_transform.affine_inverse()*mesh.global_transform
			for surface in mesh.mesh.get_surface_count():
				var info: Dictionary=material_info(mesh.get_active_material(surface),mesh.get_meta("canopy_glass",false))
				# Transparent/unknown displaced surfaces cannot certify an opaque seal.
				if info.transparent or not info.supported:continue
				var arrays: Array=mesh.mesh.surface_get_arrays(surface)
				var vertices: PackedVector3Array=arrays[Mesh.ARRAY_VERTEX]
				var ids: PackedInt32Array=arrays[Mesh.ARRAY_INDEX] if arrays[Mesh.ARRAY_INDEX]!=null else PackedInt32Array()
				for i in range(0,vertices.size() if ids.is_empty() else ids.size(),3):
					var tri:=PackedVector3Array()
					for j in 3:tri.append(pose*vertices[i+j if ids.is_empty() else ids[i+j]])
					var cross: Vector3=(tri[1]-tri[0]).cross(tri[2]-tri[0])
					if cross.length_squared()<1e-12:continue
					var record: Dictionary={"path":str(mesh.get_path()),"surface":surface,"triangle":i/3,"cross":cross,"cull":info.cull,"cast_shadow":mesh.cast_shadow,"layers":mesh.layers}
					if mesh.cast_shadow!=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF and (mesh.layers&caster_mask)!=0:casters.append(record);cast_faces.append_array(tri)
					if mesh.cast_shadow!=GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY and (mesh.layers&t.game.player.camera.cull_mask)!=0:receivers.append(record);visible_faces.append_array(tri)
	var shadow_bvh:=TriangleMesh.new();var visible_bvh:=TriangleMesh.new()
	var built: bool=shadow_bvh.create_from_faces(cast_faces) and visible_bvh.create_from_faces(visible_faces)
	return {"built":built,"shadow_bvh":shadow_bvh,"visible_bvh":visible_bvh,"casters":casters,"receivers":receivers,"reverse_shadow_cull":sun.shadow_reverse_cull_face,"caster_mask":caster_mask}

func sun_trace(origin: Vector3, direction: Vector3, geometry: Dictionary, shadow: bool) -> Dictionary:
	var bvh: TriangleMesh=geometry.shadow_bvh if shadow else geometry.visible_bvh
	var ray_records: Array=geometry.casters if shadow else geometry.receivers
	var start: Vector3=origin;var rejected: Array=[]
	for attempt in 96:
		var hit: Dictionary=bvh.intersect_ray(start,direction)
		if hit.is_empty() or origin.distance_to(hit.position)>120:return {"hit":false,"rejected":rejected,"limit":false}
		var record: Dictionary=ray_records[hit.face_index]
		var dot: float=record.cross.dot(direction)*(-1 if shadow else 1)
		if shadow and geometry.reverse_shadow_cull:dot=-dot
		var accepted: bool=record.cull==2 or (dot>0 if record.cull==0 else dot<0)
		if shadow and record.cast_shadow==GeometryInstance3D.SHADOW_CASTING_SETTING_DOUBLE_SIDED:accepted=true
		var row: Dictionary={"path":record.path,"surface":record.surface,"triangle":record.triangle,"point":xyz(hit.position),"distance":origin.distance_to(hit.position),"cull":record.cull,"cast_shadow":record.cast_shadow,"layers":record.layers}
		if accepted:row.hit=true;row.rejected=rejected;row.limit=false;return row
		if rejected.size()<12:row.reason="backface for actual shadow/light viewing direction";rejected.append(row)
		start=hit.position+direction*.00001
	return {"hit":false,"rejected":rejected,"limit":true}

func sunlight_seal() -> void:
	var hangar: Node3D=t.game.flight.hangars.get(t.game.flight.dock)
	var sun: DirectionalLight3D=null
	for light in t.game.find_children("*","DirectionalLight3D",true,false):
		if light.is_visible_in_tree() and light.shadow_enabled and (light.light_cull_mask&2)!=0:sun=light;break
	check("closed transit gate and real shadow-casting directional light exist",hangar!=null and sun!=null and hangar.aperture<.001)
	if hangar==null or sun==null or hangar.aperture>=.001:return # A genuinely open gate is not a pressure-seal defect.
	var geometry: Dictionary=sun_geometry(hangar,sun)
	check("opaque receiver and actual shadow caster geometry builds",geometry.built)
	if not geometry.built:return
	var toward_light: Vector3=(ship.global_basis.inverse()*sun.global_basis.z).normalized()
	output.sunlight={"method":"actual opaque receivers, actual mesh cast_shadow/material cull/light direction; CPU occlusion model, not GPU shadow pixels","sun":str(sun.get_path()),"toward_light":xyz(toward_light),"light_cull_mask":sun.light_cull_mask,"shadow_caster_mask":geometry.caster_mask,"reverse_shadow_cull":geometry.reverse_shadow_cull,"paths":[]}
	var sealed:=true;var valid:=true
	# Fixed receivers from the old actual diagonal. Neighbours test a band, while
	# +/-30cm controls hit the outer shoulder / roof in the unfixed scene.
	for seed in [Vector2(-7.234245804,4),Vector2(-9.648491608,8),Vector2(-12.062737412,12),Vector2(-14.476983216,16),Vector2(-16.891229020,20)]:
		for dx in [-.30,-.04,0.0,.04,.30]:
			var origin: Vector3=ship.to_local(hangar.to_global(Vector3(seed.x+dx,seed.y,-44)))
			var receiver: Dictionary=sun_trace(origin,(ship.global_basis.inverse()*hangar.global_basis*Vector3.FORWARD).normalized(),geometry,false)
			var row: Dictionary={"receiver_seed_hangar":[seed.x+dx,seed.y,-44],"receiver":receiver}
			if receiver.hit:
				var point:=Vector3(receiver.point[0],receiver.point[1],receiver.point[2])
				var target_local: Vector3=hangar.to_local(ship.to_global(point))
				var is_gate: bool=str(receiver.path).begins_with(str(hangar.get_path())+"/") and target_local.z< -47.1 and (receiver.layers&sun.light_cull_mask)!=0
				row.actual_gate_receiver=is_gate;valid=valid and is_gate
				var blocker: Dictionary=sun_trace(point+toward_light*.003,toward_light,geometry,true)
				row.blocker=blocker;sealed=sealed and blocker.hit and not blocker.limit
			else:valid=false;sealed=false
			output.sunlight.paths.append(row)
	check("diagonal probes land on actual opaque transit gate surfaces",valid)
	check("closed hangar shoulder blocks real sunlight diagonal and neighbours",valid and sealed)
	captured_pixel_sunlight(hangar,sun,geometry)

func directional_contract(light: DirectionalLight3D, expected: Dictionary, direction: Vector3) -> Dictionary:
	var actual: Dictionary={};var differences: Array=[]
	for key in expected:
		var value=light.get(key)
		var wanted=expected[key]
		var matches: bool=value==wanted
		if typeof(wanted)==TYPE_FLOAT:matches=absf(float(value)-wanted)<=.00001
		elif wanted is Color:matches=value is Color and value.is_equal_approx(wanted)
		if not matches:differences.append(key)
		actual[key]=[value.r,value.g,value.b,value.a] if value is Color else value
	var toward: Vector3=(ship.global_basis.inverse()*light.global_basis.z).normalized()
	if toward.distance_to(direction)>.00001:differences.append("actual_direction")
	if not light.is_visible_in_tree():differences.append("visible")
	return {"path":str(light.get_path()),"actual_parameters":actual,"toward_light":xyz(toward),"differences":differences,"passed":differences.is_empty()}

func captured_pixel_sunlight(hangar: Node3D, sun: DirectionalLight3D, geometry: Dictionary) -> void:
	# Player-provided real GPU metadata, image3614x2259 / logical1440x900.
	# This audits unchanged light/geometry contracts; it cannot execute the GPU
	# shadow pancake optimization or certify disappearance of the bright pixel.
	output.captured_pixel_sun={"method":"actual GPU camera ray, opaque real mesh/material culling and actual directional light state; CPU geometry/configuration regression only","gpu_repair_validated":false,"image_size":[3614,2259],"logical_viewport":[1440,900],"paths":[],"light_contracts":[]}
	var main_direction:=Vector3(-.346188632,.573576446,.742403860)
	var rim_direction:=Vector3(.663413934,.499999994,-.556670421)
	var rim: DirectionalLight3D=null;var count:=0
	for light in t.game.find_children("*","DirectionalLight3D",true,false):
		count+=1
		if (ship.global_basis.inverse()*light.global_basis.z).normalized().distance_to(rim_direction)<.00001:rim=light
	check("real screenshot audit identifies the unchanged main sun and rim",count==2 and rim!=null and (ship.global_basis.inverse()*sun.global_basis.z).normalized().distance_to(main_direction)<.00001)
	if rim==null:return
	var common: Dictionary={"light_indirect_energy":1.0,"light_specular":1.0,"light_cull_mask":2,"shadow_caster_mask":4294967295,"shadow_bias":.1,"shadow_normal_bias":2.0,"shadow_opacity":1.0,"shadow_blur":1.0,"shadow_transmittance_bias":.05,"shadow_reverse_cull_face":false,"directional_shadow_mode":2,"directional_shadow_split_1":.1,"directional_shadow_split_2":.2,"directional_shadow_split_3":.5,"directional_shadow_fade_start":.8,"directional_shadow_blend_splits":false}
	var main_expected: Dictionary=common.duplicate(true)
	main_expected.merge({"light_energy":1.1,"light_color":Color("c3ddff"),"shadow_enabled":true,"directional_shadow_max_distance":90.0,"directional_shadow_pancake_size":0.0})
	var rim_expected: Dictionary=common.duplicate(true)
	rim_expected.merge({"light_energy":1.2,"light_color":Color("9bb5cc"),"shadow_enabled":false,"directional_shadow_max_distance":100.0,"directional_shadow_pancake_size":20.0})
	var main_row: Dictionary=directional_contract(sun,main_expected,main_direction)
	var rim_row: Dictionary=directional_contract(rim,rim_expected,rim_direction)
	output.captured_pixel_sun.light_contracts=[main_row,rim_row]
	check("main sun preserves its lighting and shadow state with only approved pancake disabled",main_row.passed,JSON.stringify(main_row))
	check("rim preserves original energy, direction, mask and shadow parameters",rim_row.passed,JSON.stringify(rim_row))
	var captured_eye:=Vector3(5.435548782,.015198946,-8.180375099)
	var captured_basis:=Basis(Vector3(.872090757,0,-.489344239),Vector3(.173295379,.935193241,.308840454),Vector3(.457631409,-.354137987,.815573394))
	var to_ship: Basis=ship.global_basis.inverse()*hangar.global_basis
	var eye: Vector3=ship.to_local(hangar.to_global(captured_eye))
	var toward_light: Vector3=(ship.global_basis.inverse()*sun.global_basis.z).normalized()
	var fixtures: Array=[
		[Vector2(1770,1003),Vector3(-17.974146509,21.968396238,-47.299999237)],
		[Vector2(1769,1003),Vector3(-18.014773736,21.977974245,-47.299999237)],
		[Vector2(1771,1003),Vector3(-17.933554068,21.958826500,-47.299999237)],
		[Vector2(1770,1002),Vector3(-17.967047915,22.0,-47.287466103)],
		[Vector2(1770,1004),Vector3(-17.973744964,21.929767711,-47.299999237)]]
	var receivers_valid:=true;var blockers_valid:=true
	for fixture in fixtures:
		var pixel: Vector2=fixture[0]
		var local_ray:=Vector3((2*(pixel.x+.5)/3614.0-1)/.799963474,(1-2*(pixel.y+.5)/2259.0)/1.279941559,-1)
		var direction: Vector3=(to_ship*captured_basis*local_ray).normalized()
		var receiver: Dictionary=sun_trace(eye,direction,geometry,false)
		var row: Dictionary={"image_pixel":[pixel.x,pixel.y],"eye":xyz(eye),"direction":xyz(direction),"receiver":receiver}
		var matches:=false
		if receiver.hit:
			var point:=Vector3(receiver.point[0],receiver.point[1],receiver.point[2])
			var expected: Vector3=ship.to_local(hangar.to_global(fixture[1]))
			matches=point.distance_to(expected)<=.002 and str(receiver.path).begins_with(str(hangar.get_path())+"/") and (receiver.layers&sun.light_cull_mask)!=0
			row.reference_point=xyz(expected);row.receiver_error_m=point.distance_to(expected)
			var blocker: Dictionary=sun_trace(point+toward_light*.003,toward_light,geometry,true)
			row.blocker=blocker
			blockers_valid=blockers_valid and blocker.hit and not blocker.limit
		else:blockers_valid=false
		receivers_valid=receivers_valid and matches and not receiver.get("limit",false)
		output.captured_pixel_sun.paths.append(row)
	check("real screenshot peak and four neighbouring pixel rays retain actual opaque receiver positions",receivers_valid and output.captured_pixel_sun.paths.size()==5)
	check("real screenshot peak and neighbouring main-sun paths retain actual-cull shadow casters",receivers_valid and blockers_valid)

func basis_rows(value: Basis) -> Array:
	return [xyz(value.x),xyz(value.y),xyz(value.z)]

func exterior_floor(x: float, z: float) -> Dictionary:
	var space:=ship.get_world_3d().direct_space_state
	var query:=PhysicsRayQueryParameters3D.create(ship.to_global(Vector3(x,.5,z)),ship.to_global(Vector3(x,-3,z)),1,[t.game.player.get_rid()])
	var hit: Dictionary=space.intersect_ray(query)
	if hit.is_empty():return {"supported":false,"capsule_free":false}
	var hangar: Node3D=t.game.flight.hangars.get(t.game.flight.dock)
	var feet: Vector3=ship.to_local(hit.position)-Vector3.UP*.028
	var capsule: PhysicsShapeQueryParameters3D=actual_capsule(feet+Vector3.UP*.92)
	# Include the station and every ship collider, excluding only the player.
	capsule.exclude=[t.game.player.get_rid()];capsule.margin=0
	var occupants: Array=[]
	for item in space.intersect_shape(capsule,8):occupants.append(str(item.collider.get_path()))
	return {"supported":hangar!=null and hangar.is_ancestor_of(hit.collider) and hit.normal.dot(ship.global_basis.y.normalized())>.99,"floor_path":str(hit.collider.get_path()),"floor_point":xyz(ship.to_local(hit.position)),"feet":xyz(feet),"eye":xyz(feet+Vector3.UP*1.68),"capsule_free":occupants.is_empty(),"occupants":occupants}

func exterior_paint(first: Dictionary) -> bool:
	if not first.hit:return false
	var mesh: MeshInstance3D=ship.get_node_or_null(NodePath(first.path)) as MeshInstance3D
	if mesh==null:return false
	var material: Material=mesh.get_active_material(first.surface)
	if not material is ShaderMaterial or material.shader==null:return false
	# Material semantics, not a repair-specific node name or triangle count.
	for uniform in material.shader.get_shader_uniform_list():
		if uniform.name=="exterior_finish":return material.get_shader_parameter("exterior_finish")==true
	return false

func prepare_actual_exterior() -> void:
	exterior_surface_kinds.clear()
	for record in records:
		# The legacy collector merges opposite, coincident shell-role triangles
		# into 'both'. That is useful for old enclosure probes, but may report a
		# culled inner material instead of its actual outward paint counterpart.
		# Keep every real face; only actual CULL_DISABLED is double-sided here.
		record.both=record.cull==2
		var key: String=str(record.path)+"/"+str(record.surface)
		if not exterior_surface_kinds.has(key):
			var kind: String="not_exterior_interface"
			var first: Dictionary={"hit":true,"path":record.path,"surface":record.surface}
			var mesh: MeshInstance3D=ship.get_node(NodePath(record.path)) as MeshInstance3D
			var material: Material=mesh.get_active_material(record.surface)
			if exterior_paint(first):kind="paint"
			elif mesh.get_meta("pressure_shell_surface",false):kind="pressure_shell_base"
			elif material is StandardMaterial3D and material.transparency==BaseMaterial3D.TRANSPARENCY_DISABLED and not material.has_meta("finish_key"):
				var parent: Node=mesh.get_parent()
				while parent!=null and parent!=ship:
					if parent.get_meta("integrated_shell",false):kind="integrated_seal_or_hardware";break
					parent=parent.get_parent()
			exterior_surface_kinds[key]=kind
		record.exterior_kind=exterior_surface_kinds[key]

func point_triangle_distance(point: Vector3, a: Vector3, b: Vector3, c: Vector3) -> float:
	var normal: Vector3=(b-a).cross(c-a).normalized()
	var signed_distance: float=(point-a).dot(normal)
	var projected: Vector3=point-normal*signed_distance
	if (b-a).cross(projected-a).dot(normal)>=0 and (c-b).cross(projected-b).dot(normal)>=0 and (a-c).cross(projected-c).dot(normal)>=0:return absf(signed_distance)
	return minf(point.distance_to(Geometry3D.get_closest_point_to_segment(point,a,b)),minf(point.distance_to(Geometry3D.get_closest_point_to_segment(point,b,c)),point.distance_to(Geometry3D.get_closest_point_to_segment(point,c,a))))

func nearest_actual_paint(point: Vector3) -> float:
	# Use the complete collector's conservative triangle cells, including adjacent
	# cells at a boundary. No cropped-mesh MISS or nominal panel substitutes.
	var low:=Vector3i(((point-Vector3.ONE*EXTERIOR_JOINT_BAND)*2).floor())
	var high:=Vector3i(((point+Vector3.ONE*EXTERIOR_JOINT_BAND)*2).floor())
	var closest: float=1e9
	for x in range(low.x,high.x+1):
		for y in range(low.y,high.y+1):
			for z in range(low.z,high.z+1):
				for id in face_cells.get(Vector3i(x,y,z),[]):
					if records[id].exterior_kind!="paint":continue
					closest=minf(closest,point_triangle_distance(point,faces[id*3],faces[id*3+1],faces[id*3+2]))
	return closest

func exterior_interface(first: Dictionary, direction: Vector3) -> Dictionary:
	var row: Dictionary={"kind":"no_hit","outward_view_dot":0.0,"nearest_paint_m":-1.0,"joint_band_m":EXTERIOR_JOINT_BAND,"accepted":false}
	if not first.hit:return row
	row.kind=exterior_surface_kinds.get(str(first.path)+"/"+str(first.surface),"not_exterior_interface")
	var mesh: MeshInstance3D=ship.get_node(NodePath(first.path)) as MeshInstance3D
	var arrays: Array=mesh.mesh.surface_get_arrays(first.surface)
	var vertices: PackedVector3Array=arrays[Mesh.ARRAY_VERTEX]
	var ids=arrays[Mesh.ARRAY_INDEX]
	var tri: Array=[];var pose: Transform3D=ship.global_transform.affine_inverse()*mesh.global_transform
	for j in 3:
		var index: int=int(first.triangle)*3+j
		tri.append(pose*vertices[ids[index] if ids!=null and ids.size()>0 else index])
	# Godot's authored visible triangle front is clockwise; double-sided bases
	# require an independently outward front instead of accepting their back side.
	var front: Vector3=-(tri[1]-tri[0]).cross(tri[2]-tri[0]).normalized()
	row.outward_view_dot=front.dot(-direction)
	if row.kind=="paint":row.accepted=row.outward_view_dot>0;return row
	if row.kind in ["pressure_shell_base","integrated_seal_or_hardware"]:
		row.nearest_paint_m=nearest_actual_paint(Vector3(first.point[0],first.point[1],first.point[2]))
		row.accepted=row.outward_view_dot>0 and row.nearest_paint_m<=EXTERIOR_JOINT_BAND
	return row

func exterior_window_junction() -> void:
	output.exterior={"method":"full visible ship, actual material culling and camera near; frozen opaque junction rays, not a silhouette-wide no-miss test","reachability_method":"actual floor support and full player capsule sweeps from the existing stair-test ground start; no actor walk or GPU pixels claimed","routes":[],"rays":[],"aperture_corners":[],"unresolved_hangar_spot":{"stationary_view_spot_fixed":true,"source":"user report via main","cause":"unresolved; new fixed upper-wall/roof-shoulder spot is not assumed to be the previous diagonal sun leak"}}
	for side in [-1,1]:
		var pane: MeshInstance3D=ship.get_node("CanopyPort" if side<0 else "CanopyStarboard")
		for front in [false,true]:
			var edge: Array=EnvelopeSource.aperture_edge(pane,front);edge.sort_custom(func(a,b):return a.y<b.y)
			var expected:=Vector3(side*2.75,.8,-9.2) if front else Vector3(side*3,1.9,-7.9)
			var actual: Vector3=edge[0]
			output.exterior.aperture_corners.append({"side":side,"front":front,"actual":xyz(actual),"frozen":xyz(expected)})
			check("frozen external witnesses retain actual glass aperture corner / "+str(side)+" / "+str(front),actual.distance_to(expected)<.0005)
	var boarding=ship.get_node("ShipBoarding")
	var bounds:=AABB();var found:=false
	for shape in boarding.walk.get_children():
		if not shape is CollisionShape3D or not shape.shape is ConvexPolygonShape3D:continue
		for point in shape.shape.points:
			var local: Vector3=ship.to_local(shape.to_global(point))
			if not found:bounds=AABB(local,Vector3.ZERO);found=true
			else:bounds=bounds.expand(local)
	check("exterior path starts at the deployed actual stair regression ground fixture",found and boarding.is_deployed())
	if not found or not boarding.is_deployed():return
	var anchor:=Vector2(bounds.get_center().x,bounds.position.z-.75)
	var specs: Array=[
		["stair_ground",anchor,-1], ["east",Vector2(10,anchor.y),0],
		["southeast",Vector2(10,-12),1], ["southwest",Vector2(-10,-12),2],
		["east_approach",Vector2(10,-8.4),2], ["right_front",Vector2(4.5,-8.4),4],
		["right_rear",Vector2(4.5,-7.4),5], ["west_approach",Vector2(-10,-8.4),3],
		["left_front",Vector2(-4.5,-8.4),7], ["left_rear",Vector2(-4.5,-7.4),8],
		["right_nose_approach",Vector2(10,-10.8),2], ["right_nose",Vector2(4.5,-10.8),10],
		["left_nose_approach",Vector2(-10,-10.8),3], ["left_nose",Vector2(-4.5,-10.8),12]]
	var routes: Array=[];var space:=ship.get_world_3d().direct_space_state
	for spec in specs:
		var row: Dictionary=exterior_floor(spec[1].x,spec[1].y)
		row.id=spec[0];row.parent=spec[2];row.connected=row.supported and row.capsule_free
		if row.connected and spec[2]>=0:
			var previous: Dictionary=routes[spec[2]]
			if previous.connected:
				var start:=Vector3(previous.feet[0],previous.feet[1],previous.feet[2])
				var end:=Vector3(row.feet[0],row.feet[1],row.feet[2])
				var query: PhysicsShapeQueryParameters3D=actual_capsule(start+Vector3.UP*.92,end-start)
				query.exclude=[t.game.player.get_rid()];query.margin=0
				var cast: PackedFloat32Array=space.cast_motion(query)
				row.safe_fraction=cast[0] if cast.size()==2 else -1
				row.connected=cast.size()==2 and cast[0]>=.999
				# A free sweep alone could span a floor hole. Verify support and
				# headroom along the same route, not only at its endpoints.
				row.support_samples=0
				for step in range(1,int(ceil(start.distance_to(end)/.5))+1):
					var point: Vector3=start.lerp(end,minf(step*.5/start.distance_to(end),1.0))
					var support: Dictionary=exterior_floor(point.x,point.z)
					row.support_samples+=1
					row.connected=row.connected and support.supported and support.capsule_free
					if support.has("feet"):row.connected=row.connected and absf(support.feet[1]-point.y)<.02
			else:row.connected=false
		routes.append(row);output.exterior.routes.append(row)
	var reachable_all:=true
	for index in [5,6,8,9,11,13]:reachable_all=reachable_all and routes[index].connected
	check("all six outside standing probes have floor support and connected actual capsule paths",reachable_all,JSON.stringify(routes))
	# v77 full-ship CPU witnesses: rear eyes see WindowReturn and inner_navy;
	# front eyes retain paint controls as well as known inner-surface exposure.
	# Nose witnesses independently hit LowerPressureSkin in the old full scene.
	# Targets stay below the actual low glazing corners Y.80/Y1.90. Do not assert
	# every ray in a nominal rectangle hits: many are outside the silhouette.
	for index in [5,6,8,9,11,13]:
		var view: Dictionary=routes[index]
		if not view.has("eye"):check("outside witness has actual eye / "+view.id,false);continue
		var eye:=Vector3(view.eye[0],view.eye[1],view.eye[2])
		var side: float=signf(eye.x);var passed: bool=view.connected;var count:=0;var bad:=0
		var nose: bool=str(view.id).ends_with("nose")
		var seeds: Array=[Vector2(.74,-9.2),Vector2(.76,-9.2),Vector2(.78,-9.2),Vector2(.795,-9.2),Vector2(.78,-9.18)] if nose else [Vector2(1.85,-7.89),Vector2(1.86,-7.89),Vector2(1.87,-7.90),Vector2(1.88,-7.90),Vector2(1.89,-7.90)]
		for seed in seeds:
			for dx in [-.002,0.0,.002]:
				for dy in [-.002,0.0,.002]:
					for dz in [-.002,0.0,.002]:
						var origin: Vector3=eye+Vector3(dx,0,0)
						var target:=Vector3(side*(2.75 if nose else 3.0),seed.x+dy,seed.y+dz)
						var direction: Vector3=(target-origin).normalized()
						var first: Dictionary=trace(origin,direction)
						var local_hit:=false
						if first.hit:local_hit=Vector3(first.point[0],first.point[1],first.point[2]).distance_to(target)<=.10
						var paint: bool=exterior_paint(first)
						var interface: Dictionary=exterior_interface(first,direction)
						var ok: bool=interface.accepted and local_hit and not first.get("limit",false)
						count+=1
						if not ok:bad+=1
						passed=passed and ok
						output.exterior.rays.append({"view":view.id,"eye":xyz(origin),"target":xyz(target),"seed":[seed.x,seed.y],"first":first,"actual_exterior_paint":paint,"interface":interface,"local_junction_hit":local_hit,"passed":ok})
		check("opaque exterior junction hides lining/backing in fixed 2mm witness neighbourhood / "+view.id,passed and count==135,"rays="+str(count)+", failed="+str(bad)+", capsule_connected="+str(view.connected))

func export_local_scene() -> void:
	var hangar: Node3D=t.game.flight.hangars.get(t.game.flight.dock)
	var camera: Camera3D=t.game.player.camera
	var scene: Dictionary={"schemaVersion":2,"coordinateSpace":"ship-local","screenshot_camera_pose_known":false,"screenshot_2_location":"hangar upper wall/roof shoulder; user reports spot fixed while standing still; cause unresolved","fixture":"restored docked new_game scene, not the user's unknown screenshot pose","camera":{"position":xyz(ship.to_local(camera.global_position)),"basis":basis_rows(ship.global_basis.inverse()*camera.global_basis),"cull_mask":camera.cull_mask,"near":camera.near,"fov":camera.fov},"materials":{},"meshes":[],"labels":[],"hangar_ground_probes":[]}
	var near_hall:=AABB(Vector3(-32,-4,-60),Vector3(64,34,120))
	# Include nearby older station/core pieces too, since a crossing structure
	# outside FreightHangar can explain a line on the hall's wall or gate.
	for root in [ship,hangar.get_parent() if hangar!=null else null]:
		if root==null:continue
		for mesh in root.find_children("*","MeshInstance3D",true,false):
			if mesh.mesh==null or not mesh.is_visible_in_tree() or (mesh.layers&camera.cull_mask)==0:continue
			if root!=ship and not near_hall.intersects(hangar.global_transform.affine_inverse()*mesh.global_transform*mesh.mesh.get_aabb()):continue
			var pose: Transform3D=ship.global_transform.affine_inverse()*mesh.global_transform
			var normal_basis: Basis=pose.basis.inverse().transposed()
			var row: Dictionary={"path":str(mesh.get_path()),"layers":mesh.layers,"visible":mesh.is_visible_in_tree(),"cast_shadow":mesh.cast_shadow,"mesh_class":mesh.mesh.get_class(),"tags":tags(mesh),"surfaces":[]}
			for surface in mesh.mesh.get_surface_count():
				var material: Material=mesh.get_active_material(surface)
				var id: String=str(material.get_instance_id()) if material!=null else "default"
				if not scene.materials.has(id):
					var info: Dictionary=material_info(material,mesh.get_meta("canopy_glass",false))
					info.semantic_tags={}
					if material!=null:
						for key in ["finish_key","surface_finish"]:
							if material.has_meta(key):info.semantic_tags[key]=material.get_meta(key)
					if material is StandardMaterial3D:
						var color: Color=material.albedo_color
						info.tint=[color.r,color.g,color.b,color.a];info.transparency=material.transparency
					elif material is ShaderMaterial:
						for uniform in material.shader.get_shader_uniform_list() if material.shader!=null else []:
							if not uniform.name in ["tint","paint","exterior_finish","base_roughness"]:continue
							var value=material.get_shader_parameter(uniform.name)
							if value is Color:info[uniform.name]=[value.r,value.g,value.b,value.a]
							elif typeof(value) in [TYPE_BOOL,TYPE_FLOAT]:info[uniform.name]=value
					info.shadow_parameters={}
					if material!=null:
						for property in material.get_property_list():
							var key: String=property.name
							if not (key.contains("shadow") or key in ["transparency","depth_draw_mode","no_depth_test","alpha_scissor_threshold","alpha_hash_scale"]):continue
							var value=material.get(key)
							if typeof(value) in [TYPE_BOOL,TYPE_INT,TYPE_FLOAT,TYPE_STRING]:info.shadow_parameters[key]=value
					scene.materials[id]=info
				var arrays: Array=mesh.mesh.surface_get_arrays(surface)
				var vertices: Array=[];var normals: Array=[];var uv: Array=[];var colors: Array=[]
				for point in arrays[Mesh.ARRAY_VERTEX]:vertices.append(xyz(pose*point))
				if arrays[Mesh.ARRAY_NORMAL]!=null:
					for normal in arrays[Mesh.ARRAY_NORMAL]:normals.append(xyz((normal_basis*normal).normalized()))
				if arrays[Mesh.ARRAY_TEX_UV]!=null:
					for point in arrays[Mesh.ARRAY_TEX_UV]:uv.append([point.x,point.y])
				if arrays[Mesh.ARRAY_COLOR]!=null:
					for color in arrays[Mesh.ARRAY_COLOR]:colors.append([color.r,color.g,color.b,color.a])
				var indices: Array=[]
				if arrays[Mesh.ARRAY_INDEX]!=null:
					for index in arrays[Mesh.ARRAY_INDEX]:indices.append(index)
				row.surfaces.append({"material":id,"vertices":vertices,"normals":normals,"uv":uv,"colors":colors,"indices":indices})
			scene.meshes.append(row)
		for label in root.find_children("*","Label3D",true,false):
			if label.is_visible_in_tree() and (label.layers&camera.cull_mask)!=0:
				scene.labels.append({"path":str(label.get_path()),"text":label.text,"position":xyz(ship.to_local(label.global_position)),"basis":basis_rows(ship.global_basis.inverse()*label.global_basis),"layers":label.layers,"double_sided":label.double_sided})
	if hangar!=null:
		var space:=ship.get_world_3d().direct_space_state
		for end in [-1,1]:
			for x in [-10.0,0.0,10.0]:
				var query:=PhysicsRayQueryParameters3D.create(hangar.to_global(Vector3(x,.5,end*24)),hangar.to_global(Vector3(x,-2,end*24)),1,[t.game.player.get_rid()])
				var floor_hit: Dictionary=space.intersect_ray(query)
				if floor_hit.is_empty():continue
				var feet: Vector3=ship.to_local(floor_hit.position)-Vector3.UP*.028
				var capsule: PhysicsShapeQueryParameters3D=actual_capsule(feet+Vector3.UP*.92)
				capsule.exclude=[t.game.player.get_rid()];capsule.margin=0
				var occupied: Array=[]
				for hit in space.intersect_shape(capsule,8):occupied.append(str(hit.collider.get_path()))
				var targets: Array=[]
				for target in [Vector3(-12,14,end*47.65),Vector3(0,16.8,end*47.2),Vector3(-4,2,end*47.65),Vector3(10,18,end*47.65)]:targets.append(xyz(ship.to_local(hangar.to_global(target))))
				scene.hangar_ground_probes.append({"eye":xyz(feet+Vector3.UP*1.68),"nominal_eye_from_floor":xyz(ship.to_local(floor_hit.position)+Vector3.UP*1.68),"actual_floor":xyz(ship.to_local(floor_hit.position)),"floor_body":str(floor_hit.collider.get_path()),"actual_capsule_occupants":occupied,"capsule_free":occupied.is_empty(),"standing_floor_supported":true,"connectivity_to_ship_not_tested":true,"toward_actual_gate_samples":targets})
	scene.lights=[]
	for light in t.game.find_children("*","Light3D",true,false):
		if not light is DirectionalLight3D and not ship.is_ancestor_of(light) and (hangar==null or not near_hall.has_point(hangar.to_local(light.global_position))):continue
		var row: Dictionary={"path":str(light.get_path()),"class":light.get_class(),"visible":light.is_visible_in_tree(),"position":xyz(ship.to_local(light.global_position)),"basis":basis_rows(ship.global_basis.inverse()*light.global_basis),"negative_z_direction":xyz((ship.global_basis.inverse()*(-light.global_basis.z)).normalized()),"cast_shadow":light.shadow_enabled,"parameters":{}}
		# Inspect available properties, so a backend/version-specific shadow mask
		# is recorded when present without assuming an unavailable API member.
		for property in light.get_property_list():
			var key: String=property.name
			if not (key.begins_with("shadow") or key.begins_with("directional_shadow") or key in ["light_cull_mask","light_color","light_energy","light_indirect_energy","spot_range","spot_angle","spot_attenuation","omni_range"]):continue
			var value=light.get(key)
			if value is Color:row.parameters[key]=[value.r,value.g,value.b,value.a]
			elif typeof(value) in [TYPE_BOOL,TYPE_INT,TYPE_FLOAT,TYPE_STRING]:row.parameters[key]=value
		scene.lights.append(row)
	# GAME-012 bright-pixel follow-up: a MultiMesh is not a MeshInstance3D.
	# Export the actual instances and depth state; do not regenerate seeded RNG
	# positions or infer that an object absent from the old mesh list is absent.
	scene.multimeshes=[]
	for stars in t.game.find_children("*","MultiMeshInstance3D",true,false):
		var mm: MultiMesh=stars.multimesh
		if mm==null:continue
		var pose: Transform3D=ship.global_transform.affine_inverse()*stars.global_transform
		var row: Dictionary={"path":str(stars.get_path()),"name":str(stars.name),"visible":stars.is_visible_in_tree(),"layers":stars.layers,"cast_shadow":stars.cast_shadow,"instance_count":mm.instance_count,"visible_instance_count":mm.visible_instance_count,"ship_pose":{"origin":xyz(pose.origin),"basis":basis_rows(pose.basis)},"global_pose":{"origin":xyz(stars.global_position),"basis":basis_rows(stars.global_basis)},"instances":[],"materials":[]}
		if mm.mesh!=null:
			row.mesh_class=mm.mesh.get_class();row.mesh_bounds=[xyz(mm.mesh.get_aabb().position),xyz(mm.mesh.get_aabb().size)]
			if mm.mesh is SphereMesh:row.sphere={"radius":mm.mesh.radius,"height":mm.mesh.height,"radial_segments":mm.mesh.radial_segments,"rings":mm.mesh.rings}
			for surface in mm.mesh.get_surface_count():
				var material: Material=stars.material_override if stars.material_override!=null else mm.mesh.surface_get_material(surface)
				var info: Dictionary=material_info(material,false)
				info.actual_parameters={}
				if material!=null:
					for property in material.get_property_list():
						var key: String=property.name
						if not key in ["no_depth_test","depth_draw_mode","transparency","cull_mode","shading_mode","render_priority","albedo_color","emission_enabled","emission","emission_energy_multiplier"]:continue
						var value=material.get(key)
						if value is Color:info.actual_parameters[key]=[value.r,value.g,value.b,value.a]
						elif typeof(value) in [TYPE_BOOL,TYPE_INT,TYPE_FLOAT,TYPE_STRING]:info.actual_parameters[key]=value
				row.materials.append(info)
		for index in mm.instance_count:
			var local: Transform3D=mm.get_instance_transform(index)
			var global: Transform3D=stars.global_transform*local
			var installed: Transform3D=pose*local
			row.instances.append({"index":index,"ship_pose":{"origin":xyz(installed.origin),"basis":basis_rows(installed.basis)},"global_pose":{"origin":xyz(global.origin),"basis":basis_rows(global.basis)}})
		scene.multimeshes.append(row)
	scene.reflection_probes=[]
	for probe in t.game.find_children("*","ReflectionProbe",true,false):
		var pose: Transform3D=ship.global_transform.affine_inverse()*probe.global_transform
		var row: Dictionary={"path":str(probe.get_path()),"visible":probe.is_visible_in_tree(),"ship_pose":{"origin":xyz(pose.origin),"basis":basis_rows(pose.basis)},"global_pose":{"origin":xyz(probe.global_position),"basis":basis_rows(probe.global_basis)},"parameters":{}}
		for property in probe.get_property_list():
			var key: String=property.name
			if not key in ["cull_mask","reflection_mask","enable_shadows","max_distance","intensity","interior","box_projection","update_mode","size","origin_offset"]:continue
			var value=probe.get(key)
			if value is Vector3:row.parameters[key]=xyz(value)
			elif typeof(value) in [TYPE_BOOL,TYPE_INT,TYPE_FLOAT,TYPE_STRING]:row.parameters[key]=value
		scene.reflection_probes.append(row)
	FileAccess.open(t.output_dir.path_join("seam-scene.json"),FileAccess.WRITE).store_string(JSON.stringify(scene))

func run(harness: SceneTree) -> void:
	t=harness;ship=t.game.ship
	var g=t.game;var p=g.player
	output={"schemaVersion":2,"task":"GAME-012","coordinateSpace":"ship-local","gpuValidated":false,"screenshot_camera_pose_known":false}
	if DisplayServer.get_name()!="headless" or not "--logic-only" in OS.get_cmdline_user_args() or not g.auto_mode or not g.mission.path.begins_with("res://artifacts/"):
		check("approved isolated headless fixture",false);return
	if p.seated or g.orbit.external or g.flight.dock.is_empty():check("requires docked walking fixture",false);return
	var saved: Dictionary={"transform":p.transform,"camera":p.camera.transform,"physics":p.is_physics_processing(),"flight":g.flight.is_processing(),"flight_physics":g.flight.is_physics_processing(),"cargo":g.cargo_handling.is_processing(),"cargo_physics":g.cargo_handling.is_physics_processing()}
	var data: Dictionary=g.mission.data.duplicate(true);var token: String=g.mission.disk_token()
	var doors: Array=[]
	for door in ship.doors:
		var panels: Array=[]
		for panel in door.panels:panels.append(panel.transform)
		doors.append({"node":door,"progress":door.progress,"locked":door.locked,"opening":door.opening,"service_open":door.service_open,"physics":door.is_physics_processing(),"panels":panels})
	p.set_physics_process(false);g.flight.set_process(false);g.flight.set_physics_process(false);g.cargo_handling.set_process(false);g.cargo_handling.set_physics_process(false)
	for body in g.find_children("*","CollisionObject3D",true,false):
		if not ship.is_ancestor_of(body):physical_exclude.append(body.get_rid())
	structural=Structural.new();structural.t=t;structural.ship=ship
	structural.set_doors(true);await t.physics_frame;await t.physics_frame
	var sampled: Dictionary=structural.views()
	check("local eyes use the physically connected standing graph",sampled.seed>=0)
	output.connected_views=sampled.connected_count
	structural.set_doors(false);await t.physics_frame;await t.physics_frame
	var built: bool=structural.collect(false) and collect(false)
	check("local real-cull structural and full-visible collectors build",built and structural.issues.is_empty() and issues.is_empty())
	if built:local_corners(sampled);lower_return_grid(sampled);old_exposure_neighbourhoods(sampled)
	exterior_collecting=true
	var exterior_built: bool=collect(false)
	check("complete visible ship collector supports actual exterior rays",exterior_built and issues.is_empty(),JSON.stringify(issues))
	if exterior_built and issues.is_empty():prepare_actual_exterior();exterior_window_junction()
	exterior_collecting=false
	output.ship_door=[]
	for opened in [false,true]:
		structural.set_doors(opened);await t.physics_frame;await t.physics_frame
		structural.collect(false);collect(false);structural.portal_bounds()
		var row: Dictionary=classify(Vector3(2.7,1.4,0),Vector3.RIGHT,"open" if opened else "closed")
		row.opened=opened;output.ship_door.append(row)
		check("actual ship doorway remains a legal opening only when open / "+str(opened),row.classification=="legal_opening" if opened else row.visible_first.hit and str(row.visible_first.path).begins_with(str(ship.doors[1].get_path())+"/"))
	station_signs()
	sunlight_seal()
	for item in doors:
		var door: Node3D=item.node
		door.progress=item.progress;door.locked=item.locked;door.opening=item.opening;door.service_open=item.service_open;door.set_physics_process(item.physics)
		for i in door.panels.size():door.panels[i].transform=item.panels[i]
	p.transform=saved.transform;p.camera.transform=saved.camera;p.set_physics_process(saved.physics)
	g.flight.set_process(saved.flight);g.flight.set_physics_process(saved.flight_physics);g.cargo_handling.set_process(saved.cargo);g.cargo_handling.set_physics_process(saved.cargo_physics)
	check("seam inspection preserves synthetic campaign and player pose",g.mission.data==data and g.mission.disk_token()==token and p.transform.is_equal_approx(saved.transform) and p.camera.transform.is_equal_approx(saved.camera))
	write_json("seam-seal.json",output)
	if "--seams-only" in OS.get_cmdline_user_args() or "--hull-only" in OS.get_cmdline_user_args():export_local_scene()
