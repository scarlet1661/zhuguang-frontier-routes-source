extends RefCounted
## GAME-005: structural visibility investigation, not a rendered-image acceptance.
## Run only inside the approved isolated smoke harness; no furniture closes a ray.
const MAX_RAY: float=32.0
var t: SceneTree
var ship: Node3D
var faces:=PackedVector3Array()
var records: Array=[]
var inner_ids: Array[int]=[]
var all_bvh: TriangleMesh
var inner_bvh: TriangleMesh
var issues: Array=[]
var portal: Dictionary={}
var face_cells: Dictionary={}

func check(title: String, ok: bool, detail: String="") -> void:
	t.check("interior envelope / "+title,ok,detail)

func xyz(p: Vector3) -> Array:
	return [p.x,p.y,p.z]

func tags(node: Node) -> Dictionary:
	var result: Dictionary={}
	for key in node.get_meta_list():result[str(key)]=str(node.get_meta(key))
	return result

func role(mesh: MeshInstance3D, bounds: AABB) -> String:
	for door in ship.doors:
		if door.is_ancestor_of(mesh):return "door"
	if mesh.get_meta("canopy_glass",false):return "glazing"
	if mesh.get_meta("pressure_shell_surface",false):return "shell"
	var ancestor: Node=mesh.get_parent()
	while ancestor!=ship and ancestor!=null:
		if ancestor.get_meta("integrated_shell",false):
			return "window_frame" if str(mesh.name).contains("canopy_") else "shell"
		ancestor=ancestor.get_parent()
	for key in ["pressure_liner","interior_envelope","cockpit_enclosure","cockpit_headliner","cockpit_side_liner","cockpit_door"]:
		if mesh.has_meta(key):return "lining"
	if str(mesh.name).begins_with("BoardingReturn") or str(mesh.name).begins_with("BoardingJamb") or mesh.name=="BoardingThreshold":return "door_frame"
	# Narrow legacy source selectors for starter_ship.structure(): untagged floor
	# bases/tiles, side skins, ceiling slabs and transverse pressure partitions.
	# No arbitrary direct-child acceptance: most furniture is also under ship.
	if mesh.get_parent()!=ship:return ""
	var c:=bounds.get_center();var size:=bounds.size
	# starter_ship.structure() has a real low forward bulkhead, not furniture.
	if c.distance_to(Vector3(0,.5,-9))<.001 and size.distance_to(Vector3(4.5,1,.25))<.001:return "forward_bulkhead"
	if bounds.position.z< -8.81 or bounds.end.z>9.91:return ""
	if bounds.position.x< -3.41 or bounds.end.x>3.41:return ""
	if bounds.position.y>=-.36 and bounds.end.y<=.025 and size.x>.8 and size.z>.5:return "deck"
	if absf(c.x)>3.18 and size.y>2.4 and size.x<.25 and size.z>1.2:return "side_skin"
	if bounds.position.y>=2.43 and size.x>4.4 and size.z>2.8:return "ceiling"
	if size.y>2.4 and size.x>1.0 and size.z<.5:
		for z in [-4.3,2.0,7.3,9.8]:
			if absf(c.z-z)<.02:return "partition"
	if c.y>2.4 and size.y>.25 and size.x>1.8 and size.z<.5:
		for z in [2.0,7.3]:
			if absf(c.z-z)<.02:return "partition_header"
	return ""

func material_info(material: Material, glass: bool) -> Dictionary:
	var result: Dictionary={"type":"missing","cull":0,"transparent":false,"supported":false}
	if material is BaseMaterial3D:
		result.type=material.get_class();result.cull=material.cull_mode
		result.transparent=material.transparency!=BaseMaterial3D.TRANSPARENCY_DISABLED
		result.supported=glass or not result.transparent
	elif material is ShaderMaterial and material.shader!=null:
		var code: String=material.shader.code
		result.type="ShaderMaterial";result.shader_code=code
		result.cull=2 if code.contains("cull_disabled") else (1 if code.contains("cull_front") else 0)
		# Current project surface shaders are opaque. Unknown alpha/discard/vertex
		# displacement must be inspected instead of silently counting as a wall.
		result.transparent=code.contains("ALPHA =") or code.contains("ALPHA=") or code.contains("discard")
		result.supported=not result.transparent and not code.contains("VERTEX =") and not code.contains("VERTEX+=")
	return result

func collect(export_closed: bool) -> bool:
	faces.clear();records.clear();inner_ids.clear();issues.clear();face_cells.clear()
	var inventory: Array=[];var excluded: Array=[];var coincident: Dictionary={}
	var to_ship: Transform3D=ship.global_transform.affine_inverse()
	var camera_mask: int=t.game.player.camera.cull_mask
	for mesh in ship.find_children("*","MeshInstance3D",true,false):
		if mesh.mesh==null:continue
		var pose: Transform3D=to_ship*mesh.global_transform
		var bounds: AABB=pose*mesh.mesh.get_aabb()
		var kind:=role(mesh,bounds)
		if kind.is_empty():
			excluded.append({"path":str(mesh.get_path()),"reason":"not structural selector","bounds":[xyz(bounds.position),xyz(bounds.size)]});continue
		var parents: Array=[];var parent: Node=mesh.get_parent()
		while parent!=null and parent!=ship:
			parents.append({"path":str(parent.get_path()),"tags":tags(parent)});parent=parent.get_parent()
		var visible: bool=mesh.is_visible_in_tree() and (mesh.layers&camera_mask)!=0
		var item: Dictionary={"path":str(mesh.get_path()),"role":kind,"layers":mesh.layers,"visible":visible,"tags":tags(mesh),"ancestor_tags":parents,"bounds":[xyz(bounds.position),xyz(bounds.size)],"surfaces":[]}
		for surface in mesh.mesh.get_surface_count():
			var material: Material=mesh.get_active_material(surface)
			var info:=material_info(material,kind=="glazing")
			if visible and not info.supported:issues.append({"path":item.path,"surface":surface,"reason":"unsupported structural material","material":info})
			var arrays: Array=mesh.mesh.surface_get_arrays(surface)
			var vertices: PackedVector3Array=arrays[Mesh.ARRAY_VERTEX]
			var normals: PackedVector3Array=arrays[Mesh.ARRAY_NORMAL] if arrays[Mesh.ARRAY_NORMAL]!=null else PackedVector3Array()
			var ids: PackedInt32Array=arrays[Mesh.ARRAY_INDEX] if arrays[Mesh.ARRAY_INDEX]!=null else PackedInt32Array()
			var row: Dictionary={"index":surface,"material":info,"triangles":[],"normals":[]}
			var normal_matrix:=pose.basis.inverse().transposed()
			for i in range(0,vertices.size() if ids.is_empty() else ids.size(),3):
				var tri: Array=[];var ns: Array=[]
				for j in 3:
					var id: int=i+j if ids.is_empty() else ids[i+j]
					tri.append(pose*vertices[id]);ns.append(xyz((normal_matrix*normals[id]).normalized()) if id<normals.size() else [])
				row.triangles.append([xyz(tri[0]),xyz(tri[1]),xyz(tri[2])]);row.normals.append(ns)
				if not visible or not info.supported:continue
				var cross: Vector3=(tri[1]-tri[0]).cross(tri[2]-tri[0])
				if cross.length_squared()<1e-12:continue
				var record: Dictionary={"path":item.path,"role":kind,"surface":surface,"triangle":i/3,"cull":info.cull,"cross":cross,"both":info.cull==2}
				var keys: Array=[]
				for p in tri:keys.append(str(p.snapped(Vector3.ONE*.000001)))
				keys.sort();var key: String=kind+":"+"/".join(keys)
				# Exactly opposed coincident faces really are visible from both sides.
				if coincident.has(key):
					var old: Dictionary=records[coincident[key]]
					if old.cull==record.cull and cross.dot(old.cross)<0:old.both=true;record.both=true
				else:coincident[key]=records.size()
				if kind!="shell":inner_ids.append(records.size())
				var face_id: int=records.size()
				records.append(record);faces.append_array(PackedVector3Array(tri))
				var box:=AABB(tri[0],Vector3.ZERO).expand(tri[1]).expand(tri[2]).grow(.00005)
				var lo:=Vector3i((box.position*2).floor());var hi:=Vector3i((box.end*2).floor())
				for x in range(lo.x,hi.x+1):
					for y in range(lo.y,hi.y+1):
						for z in range(lo.z,hi.z+1):
							var cell:=Vector3i(x,y,z)
							if not face_cells.has(cell):face_cells[cell]=[]
							face_cells[cell].append(face_id)
			item.surfaces.append(row)
		inventory.append(item)
	if export_closed:
		write_json("interior-envelope-mesh.json",{"schemaVersion":1,"coordinateSpace":"ship-local","door_state":"closed","camera_mask":camera_mask,"meshes":inventory,"excluded":excluded,"issues":issues})
	all_bvh=TriangleMesh.new();inner_bvh=TriangleMesh.new()
	var inner_faces:=PackedVector3Array()
	for id in inner_ids:inner_faces.append_array(faces.slice(id*3,id*3+3))
	return all_bvh.create_from_faces(faces) and inner_bvh.create_from_faces(inner_faces)

func write_json(name: String, value: Variant) -> void:
	var file:=FileAccess.open(t.output_dir.path_join(name),FileAccess.WRITE)
	if file==null:check("writes "+name,false);return
	file.store_string(JSON.stringify(value));file.close()

func exact_visible(origin: Vector3, direction: Vector3, ids: Array, inner: bool, ceiling: float=MAX_RAY) -> Dictionary:
	var result: Dictionary={};var nearest: float=ceiling
	for id in ids:
		var record: Dictionary=records[id]
		if inner and record.role=="shell":continue
		var dot: float=record.cross.dot(direction)
		if not record.both and not (dot>0 if record.cull==0 else dot<0):continue
		var point=Geometry3D.ray_intersects_triangle(origin,direction,faces[id*3],faces[id*3+1],faces[id*3+2])
		if not point is Vector3:continue
		var distance: float=origin.distance_to(point)
		if distance<t.game.player.camera.near or distance>nearest:continue
		nearest=distance
		result={"hit":true,"path":record.path,"role":record.role,"surface":record.surface,"triangle":record.triangle,"distance":distance,"point":xyz(point),"cull":record.cull,"limit":false,"precise_fallback":true}
	return result

func trace(origin: Vector3, direction: Vector3, inner: bool=false) -> Dictionary:
	var bvh: TriangleMesh=inner_bvh if inner else all_bvh
	# Each ray represents looking along that direction; do not count a surface
	# clipped away by the real camera near plane as enclosing the view.
	var start: Vector3=origin+direction*t.game.player.camera.near;var rejected: Array=[]
	for attempt in 96:
		var hit: Dictionary=bvh.intersect_ray(start,direction)
		if hit.is_empty() or origin.distance_to(hit.position)>MAX_RAY:
			# Verify a miss against original triangles: BVH stepping can skip a
			# differently triangulated, coincident visible face. Never relax culling.
			var precise:=exact_visible(origin,direction,inner_ids if inner else range(records.size()),inner)
			if not precise.is_empty():precise.rejected=rejected;return precise
			return {"hit":false,"rejected":rejected,"limit":false}
		var id: int=inner_ids[hit.face_index] if inner else hit.face_index
		var record: Dictionary=records[id]
		var dot: float=record.cross.dot(direction)
		var accepted: bool=record.both or (dot>0 if record.cull==0 else dot<0)
		var detail: Dictionary={"path":record.path,"role":record.role,"surface":record.surface,"triangle":record.triangle,"distance":origin.distance_to(hit.position),"point":xyz(hit.position),"cull":record.cull}
		if accepted:
			detail.hit=true;detail.rejected=rejected;detail.limit=false;return detail
		if rejected.size()<12:
			detail.reason="backface culled";detail.vertices=[xyz(faces[id*3]),xyz(faces[id*3+1]),xyz(faces[id*3+2])];rejected.append(detail)
		# Search actual local faces before stepping across the plane. Role remains
		# intact: a visible shell counterpart cannot make an inner face double sided.
		var cell:=Vector3i((hit.position*2).floor())
		var coincident_hit:=exact_visible(origin,direction,face_cells.get(cell,[]),inner,origin.distance_to(hit.position)+.00005)
		if not coincident_hit.is_empty():coincident_hit.rejected=rejected;return coincident_hit
		start=hit.position+direction*.00001
	return {"hit":false,"rejected":rejected,"limit":true}

func set_doors(open: bool) -> void:
	for door in ship.doors:
		door.set_physics_process(false);door.progress=1.0 if open else 0.0
		door.locked=not open;door.service_open=open;door._physics_process(0)

func portal_bounds() -> void:
	var door: Node3D=ship.doors[1]
	var bounds: Array=[]
	for leaf in door.panels:
		for mesh in leaf.get_children():
			if mesh is MeshInstance3D and not mesh.find_children("*","CollisionShape3D",true,false).is_empty():
				bounds.append((door.global_transform.affine_inverse()*mesh.global_transform)*mesh.mesh.get_aabb());break
	if bounds.size()!=2:issues.append({"reason":"cannot find two real boarding pressure leaves"});return
	var left: AABB=bounds[0];var right: AABB=bounds[1]
	portal={"to_local":door.global_transform.affine_inverse()*ship.global_transform,"x0":left.end.x,"x1":right.position.x,"y0":maxf(left.position.y,right.position.y),"y1":minf(left.end.y,right.end.y)}

func exit_crossing(origin: Vector3, direction: Vector3) -> Dictionary:
	if portal.is_empty():return {}
	var transform: Transform3D=portal.to_local
	var at: Vector3=transform*origin;var dir: Vector3=transform.basis*direction
	if absf(dir.z)<.000001:return {}
	var distance: float=-at.z/dir.z
	if distance<0 or distance>MAX_RAY:return {}
	var point: Vector3=at+dir*distance
	if point.x<=portal.x0+.005 or point.x>=portal.x1-.005 or point.y<=portal.y0+.005 or point.y>=portal.y1-.005:return {}
	return {"distance":distance,"point":xyz(origin+direction*distance),"leaf_gap":[portal.x0,portal.x1,portal.y0,portal.y1]}

func room_for(z: float) -> String:
	return "cockpit" if z< -4.3 else ("habitat" if z<2.0 else ("cargo" if z<7.3 else "service"))

func reference_boundary(origin: Vector3, direction: Vector3, room: String) -> Dictionary:
	# Source-derived nominal interior limits are DIAGNOSTICS, never virtual faces.
	# They expose a distant inner-wall hit through a local missing lining. Actual
	# folded profiles/windows must be reviewed before promoting these to assertions.
	var extents: Dictionary={"cockpit":[-2.4,2.4,-.08,2.50,-9.2,-4.3],"habitat":[-3.32,3.32,-.08,2.98,-4.3,2.0],"cargo":[-3.32,3.32,-.08,2.98,2.0,7.3],"service":[-3.32,3.32,-.08,2.98,7.3,9.82]}
	var limits: Array=extents[room];var nearest: float=MAX_RAY;var axis_hit: int=-1
	for axis in 3:
		if absf(direction[axis])<.000001:continue
		var boundary: float=limits[axis*2+(1 if direction[axis]>0 else 0)]
		var distance: float=(boundary-origin[axis])/direction[axis]
		if distance>0 and distance<nearest:nearest=distance;axis_hit=axis
	if axis_hit<0:return {}
	var point:=origin+direction*nearest
	var doorway: bool=axis_hit==2 and absf(point.x)<.9 and point.y>.0 and point.y<2.5 and (absf(point.z+4.3)<.01 or absf(point.z-2.0)<.01 or absf(point.z-7.3)<.01)
	return {"distance":nearest,"point":xyz(point),"axis":axis_hit,"room_passage":doorway,"nominal_only":true}

func capsule_query(feet: Vector3) -> PhysicsShapeQueryParameters3D:
	var query:=PhysicsShapeQueryParameters3D.new();var capsule:=CapsuleShape3D.new()
	# A 5 mm inset avoids rejecting valid resting contact; it is not added clearance.
	capsule.radius=.315;capsule.height=1.77;query.shape=capsule;query.margin=0
	query.transform=ship.global_transform*Transform3D(Basis.IDENTITY,feet+Vector3(0,.92,0))
	query.collision_mask=1;query.exclude=[t.game.player.get_rid()]
	return query

func views() -> Dictionary:
	var space: PhysicsDirectSpaceState3D=ship.get_world_3d().direct_space_state
	var candidates: Array=[];var rejected: Array=[];var lookup: Dictionary={}
	for iz in range(36):
		var z: float=-8.25+iz*.5
		for ix in range(12):
			var x: float=-2.75+ix*.5
			if z< -4.3 and absf(x)>1.75:continue
			var ray:=PhysicsRayQueryParameters3D.create(ship.to_global(Vector3(x,.25,z)),ship.to_global(Vector3(x,-.4,z)),1,[t.game.player.get_rid()])
			var floor_hit: Dictionary=space.intersect_ray(ray)
			if floor_hit.is_empty():
				rejected.append({"xz":[x,z],"reason":"no floor support"});continue
			var feet: Vector3=ship.to_local(floor_hit.position)-Vector3(0,.028,0)
			var hits: Array=space.intersect_shape(capsule_query(feet),8)
			if not hits.is_empty():
				rejected.append({"feet":xyz(feet),"reason":"capsule obstructed","body":str(hits[0].collider.get_path())});continue
			lookup[Vector2i(ix,iz)]=candidates.size()
			candidates.append({"grid":Vector2i(ix,iz),"feet":feet,"room":room_for(z)})
	var seed: int=-1;var nearest: float=1.0
	var player_feet: Vector3=ship.to_local(t.game.player.global_position)
	for i in candidates.size():
		var distance: float=player_feet.distance_to(candidates[i].feet)
		if distance<nearest:
			var query:=capsule_query(player_feet);query.motion=ship.global_basis*(candidates[i].feet-player_feet)
			var cast: PackedFloat32Array=space.cast_motion(query)
			if cast[0]>=.999:seed=i;nearest=distance
	var queue: Array[int]=[];var visited: Dictionary={}
	if seed>=0:queue.append(seed);visited[seed]=true
	var cursor:=0
	while cursor<queue.size():
		var i: int=queue[cursor];cursor+=1
		for step in [Vector2i.LEFT,Vector2i.RIGHT,Vector2i.UP,Vector2i.DOWN]:
			var key: Vector2i=candidates[i].grid+step
			if not lookup.has(key) or visited.has(lookup[key]):continue
			var next: int=lookup[key]
			var query:=capsule_query(candidates[i].feet);query.motion=ship.global_basis*(candidates[next].feet-candidates[i].feet)
			var cast: PackedFloat32Array=space.cast_motion(query)
			if cast[0]>=.999:visited[next]=true;queue.append(next)
	var result: Array=[]
	for i in candidates.size():
		var row: Dictionary=candidates[i]
		if not visited.has(i):rejected.append({"feet":xyz(row.feet),"reason":"not connected to player by sampled capsule sweeps"});continue
		# Keep all cockpit and side-edge samples; thin only the central aft grid.
		if row.room!="cockpit" and absf(row.feet.x)<1.5 and row.grid.y%2==1:continue
		result.append({"id":"standing_"+str(i),"room":row.room,"origin":row.feet+Vector3(0,1.68,0),"feet":xyz(row.feet),"kind":"connected standing grid"})
	# sit() supplies the real seated camera transform without changing campaign state.
	var p=t.game.player;var saved_transform: Transform3D=p.transform;var saved_camera: Transform3D=p.camera.transform
	var saved_return: Vector3=p.seated_return;var saved_seated: bool=p.seated
	p.sit(ship.to_global(ship.PILOT))
	result.append({"id":"pilot","room":"cockpit","origin":ship.to_local(p.camera.global_position),"kind":"actual seated camera"})
	p.seated=saved_seated;p.transform=saved_transform;p.camera.transform=saved_camera;p.seated_return=saved_return
	return {"accepted":result,"rejected":rejected,"seed":seed,"connected_count":visited.size()}

func directions(view: Dictionary) -> Array:
	var result: Array=[Vector3.UP,Vector3.DOWN]
	var step: int=15 if view.room=="cockpit" else 30
	for elevation in [-80,-60,-40,-20,0,20,40,60,80]:
		var pitch:=deg_to_rad(float(elevation))
		for azimuth in range(0,360,step):
			var yaw:=deg_to_rad(float(azimuth));result.append(Vector3(cos(pitch)*sin(yaw),sin(pitch),-cos(pitch)*cos(yaw)))
	if view.room=="cockpit":
		# Joint/door-corner rays complement the angular lattice. Targets are not
		# geometry and never count as a hit or an exemption.
		for x in [-2.25,-1.75,-.91,0.0,.91,1.75,2.25]:
			for y in [.03,1.1,2.4255,2.49]:
				for z in [-7.5,-4.60,-4.515]:
					var delta: Vector3=Vector3(x,y,z)-view.origin
					if delta.length()>.1:result.append(delta.normalized())
	return result

func audit_known_cavities() -> Dictionary:
	# Fixed observations from v69 baseline2, not the repair's mesh control points.
	# Distance limits stop at the original cabin boundary, before the recorded
	# remote hull/backing. A distant wall cannot rescue a missing local lining.
	var families: Array=[
		{"name":"below front glazing","limit":2.30,"rays":[[Vector3(0,1.87,-7.25),Vector3(0,-.342020154,-.939692616)],[Vector3(0,1.87,-7.25),Vector3(-.243210346,-.342020154,-.907673359)],[Vector3(0,1.87,-7.25),Vector3(.243210346,-.342020154,-.907673359)]]},
		{"name":"side window return","limit":1.83,"rays":[[Vector3(-1.25,1.642,-7.25),Vector3(-.965925813,0,-.258819044)],[Vector3(1.25,1.642,-7.25),Vector3(.965925813,0,-.258819044)]]},
		{"name":"lower side lining","limit":3.10,"rays":[[Vector3(-1.25,1.642,-7.25),Vector3(-.54167521,-.642787635,.54167521)],[Vector3(1.25,1.642,-7.25),Vector3(.54167521,-.642787635,.54167521)]]},
		{"name":"upper window return","limit":2.06,"rays":[[Vector3(0,1.87,-7.25),Vector3(.907673359,.342020154,-.243210346)],[Vector3(0,1.87,-7.25),Vector3(-.907673359,.342020154,-.243210346)]]},
		{"name":"rear roof centre seam neighborhood","limit":1.0,"rays":[]}
	]
	# The original edge ray alone is numerically ambiguous. Three nearby rays
	# 2 mm forward exposed a real wedge to the y=2.9 habitat ceiling in candidate1.
	for x in [-.252,-.25,-.248]:families.back().rays.append([Vector3(x,1.642,-4.752),Vector3(.299048156,.937216818,.17942901)])
	var report: Dictionary={}
	for family in families:
		var ok:=true;var evidence: Array=[]
		for ray in family.rays:
			var direction: Vector3=ray[1].normalized()
			var hit:=exact_visible(ray[0],direction,range(records.size()),false)
			var passed: bool=not hit.is_empty() and hit.role!="shell" and hit.distance<=family.limit
			ok=ok and passed
			evidence.append({"origin":xyz(ray[0]),"direction":xyz(direction),"max_distance":family.limit,"passed":passed,"first_surface":hit})
		report[family.name]=evidence
		check("confirmed cavity closes locally / "+family.name,ok,JSON.stringify(evidence))
	return report

func audit_new_surface_arrays() -> Dictionary:
	var evidence: Array=[]
	for mesh in ship.find_children("*","MeshInstance3D",true,false):
		if not mesh.get_meta("interior_envelope",false) or mesh.mesh==null:continue
		var finite:=true;var uv_ok:=true;var normals_ok:=true;var tangents_ok:=true;var count:=0
		for surface in mesh.mesh.get_surface_count():
			var arrays: Array=mesh.mesh.surface_get_arrays(surface)
			var vertices: PackedVector3Array=arrays[Mesh.ARRAY_VERTEX]
			var uv: PackedVector2Array=arrays[Mesh.ARRAY_TEX_UV] if arrays[Mesh.ARRAY_TEX_UV]!=null else PackedVector2Array()
			var normals: PackedVector3Array=arrays[Mesh.ARRAY_NORMAL] if arrays[Mesh.ARRAY_NORMAL]!=null else PackedVector3Array()
			var tangents: PackedFloat32Array=arrays[Mesh.ARRAY_TANGENT] if arrays[Mesh.ARRAY_TANGENT]!=null else PackedFloat32Array()
			var ids: PackedInt32Array=arrays[Mesh.ARRAY_INDEX] if arrays[Mesh.ARRAY_INDEX]!=null else PackedInt32Array()
			uv_ok=uv_ok and uv.size()==vertices.size();normals_ok=normals_ok and normals.size()==vertices.size()
			tangents_ok=tangents_ok and tangents.size()==vertices.size()*4
			for point in vertices:finite=finite and point.is_finite()
			for point in uv:uv_ok=uv_ok and point.is_finite()
			for normal in normals:normals_ok=normals_ok and normal.is_finite() and absf(normal.length()-1)<.01
			for value in tangents:tangents_ok=tangents_ok and is_finite(value)
			for i in vertices.size():
				if tangents.size()!=vertices.size()*4 or normals.size()!=vertices.size():break
				var tangent:=Vector3(tangents[i*4],tangents[i*4+1],tangents[i*4+2])
				tangents_ok=tangents_ok and absf(tangent.length()-1)<.02 and absf(tangent.dot(normals[i]))<.02 and absf(absf(tangents[i*4+3])-1)<.001
			for i in range(0,vertices.size() if ids.is_empty() else ids.size(),3):
				var a: int=i if ids.is_empty() else ids[i];var b: int=i+1 if ids.is_empty() else ids[i+1];var c: int=i+2 if ids.is_empty() else ids[i+2]
				var cross: Vector3=(vertices[b]-vertices[a]).cross(vertices[c]-vertices[a])
				finite=finite and cross.is_finite() and cross.length_squared()>1e-12
				if uv.size()==vertices.size():uv_ok=uv_ok and absf((uv[b]-uv[a]).cross(uv[c]-uv[a]))>1e-10
				if normals.size()==vertices.size():
					for id in [a,b,c]:normals_ok=normals_ok and normals[id].dot(-cross.normalized())>.99
				count+=1
		var row: Dictionary={"path":str(mesh.get_path()),"triangles":count,"finite_vertices":finite,"finite_nondegenerate_uv":uv_ok,"normals_match_clockwise_front":normals_ok,"finite_orthogonal_tangents":tangents_ok}
		evidence.append(row)
		check("new lining arrays / "+str(mesh.name),count>0 and finite and uv_ok and normals_ok and tangents_ok,JSON.stringify(row))
	# Baseline has no new skin: record absence without manufacturing a passing test.
	return {"status":"no new lining in baseline" if evidence.is_empty() else "inspected actual arrays","meshes":evidence}

func audit_state(state: String, sampled: Dictionary) -> Dictionary:
	var rows: Array=[];var summary: Dictionary={}
	for room in ["cockpit","habitat","cargo","service"]:summary[room]={"views":0,"rays":0,"misses":0,"exposed_shell":0,"glazing":0,"legal_exit":0,"iteration_limit":0,"lining_gap_candidates":0}
	for view in sampled.accepted:
		summary[view.room].views+=1
		for direction in directions(view):
			var first:=trace(view.origin,direction);var inner:=trace(view.origin,direction,true)
			var crossing: Dictionary=exit_crossing(view.origin,direction) if state=="open" else {}
			var kind: String="lining"
			if not crossing.is_empty() and (not first.hit or first.distance>crossing.distance):kind="legal_exit"
			elif not first.hit:kind="misses"
			elif first.role=="glazing":kind="glazing"
			elif first.role=="shell":kind="exposed_shell"
			var boundary:=reference_boundary(view.origin,direction,view.room)
			var gap: bool=not boundary.is_empty() and not boundary.room_passage and kind!="legal_exit" and kind!="glazing" and (not inner.hit or inner.distance>boundary.distance+.015)
			if gap:summary[view.room].lining_gap_candidates+=1
			if first.limit or inner.limit:summary[view.room].iteration_limit+=1
			summary[view.room].rays+=1
			if summary[view.room].has(kind):summary[view.room][kind]+=1
			rows.append({"view":view.id,"room":view.room,"origin":xyz(view.origin),"direction":xyz(direction),"endpoint":xyz(view.origin+direction*MAX_RAY),"classification":kind,"first_surface":first,"first_inner_surface":inner,"exit":crossing,"reference_boundary":boundary,"lining_gap_candidate":gap})
	for room in summary:
		var stats: Dictionary=summary[room]
		check(state+" real structural envelope / "+room,stats.views>0 and stats.misses==0 and stats.iteration_limit==0,JSON.stringify(stats))
	return {"summary":summary,"rays":rows,"note":"exposed_shell is an unresolved lining/cavity candidate, never proof of a closed inner lining; inspect first_surface versus first_inner_surface paths and distances"}

func run(harness: SceneTree) -> void:
	t=harness;ship=t.game.ship
	var g=t.game
	if DisplayServer.get_name()!="headless" or not "--logic-only" in OS.get_cmdline_user_args() or not g.auto_mode or not g.mission.path.begins_with("res://artifacts/"):
		check("requires approved isolated headless fixture",false);return
	if g.player.seated or g.orbit.external or g.flight.dock.is_empty():check("requires docked walking fixture",false);return
	var data: Dictionary=g.mission.data.duplicate(true);var token: String=g.mission.disk_token()
	var doors: Array=[]
	for door in ship.doors:
		var transforms: Array=[]
		for leaf in door.panels:transforms.append(leaf.transform)
		doors.append({"node":door,"processing":door.is_physics_processing(),"progress":door.progress,"locked":door.locked,"service_open":door.service_open,"opening":door.opening,"transforms":transforms})
	var p=g.player;var active: bool=p.active;var direction: Vector3=p.test_direction;var velocity: Vector3=p.velocity
	var player_transform: Transform3D=p.transform;var camera_transform: Transform3D=p.camera.transform;var phase: float=p.phase
	p.active=false;p.test_direction=Vector3.ZERO;p.velocity=Vector3.ZERO
	set_doors(true);await t.frames(2)
	var sampled:=views();portal_bounds()
	check("open exit bounds come from two real pressure leaves",not portal.is_empty() and portal.x0<portal.x1)
	check("standing grid has a physically connected seed",sampled.seed>=0,"connected="+str(sampled.connected_count))
	var output: Dictionary={"schemaVersion":1,"method":"actual structural triangles; real cull and camera mask; connected ground grid plus actual seated camera; no virtual closure","camera_near":p.camera.near,"states":{},"views":[],"rejected_views":sampled.rejected}
	for view in sampled.accepted:
		var row: Dictionary=view.duplicate();row.origin=xyz(view.origin);output.views.append(row)
	for state in ["closed","open"]:
		set_doors(state=="open");await t.frames(2)
		var built:=collect(state=="closed")
		check(state+" structural BVHs and supported materials",built and issues.is_empty(),JSON.stringify(issues))
		if built:
			output.states[state]=audit_state(state,sampled)
			if state=="closed":
				output.confirmed_cavities=audit_known_cavities()
				output.new_surface_arrays=audit_new_surface_arrays()
	write_json("interior-envelope-rays.json",output)
	for saved in doors:
		var door: Node3D=saved.node
		door.progress=saved.progress;door.locked=saved.locked;door.service_open=saved.service_open;door.opening=saved.opening
		for i in door.panels.size():door.panels[i].transform=saved.transforms[i]
		door.set_physics_process(saved.processing)
	p.transform=player_transform;p.camera.transform=camera_transform;p.active=active;p.test_direction=direction;p.velocity=velocity;p.phase=phase
	check("inspection preserves mission data and isolated save",g.mission.data==data and g.mission.disk_token()==token)
