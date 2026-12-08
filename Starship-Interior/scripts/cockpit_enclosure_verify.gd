extends RefCounted
## Enclosure joints and luminaire openings; called only by the approved smoke harness.
const Form=preload("res://scripts/cockpit_form_verify.gd")
var geometry:=Form.new()
var t: SceneTree

func check(title: String, ok: bool, detail: String="") -> void:
	t.check("cockpit enclosure / "+title,ok,detail)

func triangles(mesh: MeshInstance3D, to_ship: Transform3D) -> Array:
	var faces: Array=[]
	var transform: Transform3D=to_ship*mesh.global_transform
	for s in mesh.mesh.get_surface_count():
		var data: Array=mesh.mesh.surface_get_arrays(s)
		var points: PackedVector3Array=data[Mesh.ARRAY_VERTEX]
		var indices: PackedInt32Array=data[Mesh.ARRAY_INDEX] if data[Mesh.ARRAY_INDEX]!=null else PackedInt32Array()
		var count: int=points.size() if indices.is_empty() else indices.size()
		for i in range(0,count,3):
			var face: Array=[]
			for j in 3:face.append(transform*points[i+j if indices.is_empty() else indices[i+j]])
			faces.append(face)
	return faces

func vertical_interval(faces: Array, x: float, z: float) -> Vector2:
	var low:=INF;var high:=-INF
	for f in faces:
		var p=Geometry3D.segment_intersects_triangle(Vector3(x,2.7,z),Vector3(x,.5,z),f[0],f[1],f[2])
		if p is Vector3:low=minf(low,p.y);high=maxf(high,p.y)
	return Vector2(low,high)

func signed_volume(faces: Array) -> float:
	# Translate near the body before summing to avoid cancellation at ship coordinates.
	var origin: Vector3=faces[0][0];var volume:=0.0
	for f in faces:volume+=(f[0]-origin).dot((f[1]-origin).cross(f[2]-origin))/6.0
	return volume

func normals_match_clockwise_front(mesh: MeshInstance3D) -> bool:
	# Godot's clockwise front has the opposite geometric cross product to its outward NORMAL.
	for s in mesh.mesh.get_surface_count():
		var data: Array=mesh.mesh.surface_get_arrays(s)
		var vertices: PackedVector3Array=data[Mesh.ARRAY_VERTEX]
		var normals: PackedVector3Array=data[Mesh.ARRAY_NORMAL]
		var indices: PackedInt32Array=data[Mesh.ARRAY_INDEX] if data[Mesh.ARRAY_INDEX]!=null else PackedInt32Array()
		if normals.size()!=vertices.size():return false
		var count: int=vertices.size() if indices.is_empty() else indices.size()
		for i in range(0,count,3):
			var ids: Array=[i,i+1,i+2] if indices.is_empty() else [indices[i],indices[i+1],indices[i+2]]
			var cross: Vector3=(vertices[ids[1]]-vertices[ids[0]]).cross(vertices[ids[2]]-vertices[ids[0]]).normalized()
			for id in ids:
				if not normals[id].is_finite() or absf(normals[id].length()-1.0)>.001 or cross.dot(normals[id])>-.999:return false
	return true

func run(harness: SceneTree) -> void:
	t=harness
	if DisplayServer.get_name()!="headless" or not "--logic-only" in OS.get_cmdline_user_args():
		check("requires headless logic context",false);return
	var g: Node3D=t.game
	var before: String=JSON.stringify(g.mission.data);var saved: String=FileAccess.get_sha256(g.mission.path)
	var to_ship: Transform3D=g.ship.global_transform.affine_inverse()
	var parts: Dictionary={};var supports: Dictionary={};var diffusers: Array=[];var evidence: Array=[]
	var door_clear:=true;var triangle_count:=0
	for mesh in g.ship.find_children("*","MeshInstance3D",true,false):
		if mesh.has_meta("cockpit_enclosure_support"):supports[int(mesh.get_meta("cockpit_enclosure_support"))]=triangles(mesh,to_ship)
		if mesh.has_meta("cockpit_enclosure_diffuser"):diffusers.append(mesh)
		if not mesh.has_meta("cockpit_enclosure"):continue
		var faces:=triangles(mesh,to_ship);parts[str(mesh.name)]=faces;triangle_count+=faces.size()
		var bounds: AABB=(to_ship*mesh.global_transform)*mesh.mesh.get_aabb()
		door_clear=door_clear and bounds.end.z<=-4.525
		check(str(mesh.name)+" is closed and consistently wound",geometry.closed_single_shell(faces))
		var volume:=signed_volume(faces)
		check(str(mesh.name)+" has outward clockwise fronts and matching normals",volume<-.000001 and normals_match_clockwise_front(mesh),"signed_volume="+str(volume))
		check(str(mesh.name)+" adds no collision",mesh.find_children("*","CollisionShape3D",true,false).is_empty())
		var finite:=true
		for s in mesh.mesh.get_surface_count():
			var tangents: PackedFloat32Array=mesh.mesh.surface_get_arrays(s)[Mesh.ARRAY_TANGENT]
			finite=finite and not tangents.is_empty()
			for value in tangents:finite=finite and is_finite(value)
		check(str(mesh.name)+" has finite surface tangents",finite)
		evidence.append({"name":str(mesh.name),"triangles":faces.size(),"signed_volume":volume,"bounds_min":[bounds.position.x,bounds.position.y,bounds.position.z],"bounds_max":[bounds.end.x,bounds.end.y,bounds.end.z]})
	var present: bool=parts.has("CockpitWallReturnLeft") and parts.has("CockpitWallReturnRight") and parts.has("CockpitRoofLeft") and parts.has("CockpitRoofRight") and parts.has("CockpitRoofBacking") and supports.has(-1) and supports.has(1)
	check("wall returns and roof bearings are present",present)
	if not present:return
	var landings:=true;var coves:=true;var backing:=true;var contacts: Array=[]
	for side in [-1,1]:
		var suffix: String="Left" if side<0 else "Right"
		for z in [-7.32,-6.5,-5.5]:
			var wall:=vertical_interval(parts["CockpitWallReturn"+suffix],side*2.14,z)
			var cabinet:=vertical_interval(supports[side],side*2.14,z)
			var gap: float=wall.x-cabinet.y
			landings=landings and is_finite(gap) and gap<=.001 and gap>=-.04
			contacts.append({"joint":"cabinet/wall","side":side,"z":z,"gap":gap})
		for z in [-6.95,-6.1,-4.85]:
			var wall:=vertical_interval(parts["CockpitWallReturn"+suffix],side*1.65,z)
			var roof:=vertical_interval(parts["CockpitRoof"+suffix],side*1.65,z)
			var overlap: float=minf(wall.y,roof.y)-maxf(wall.x,roof.x)
			coves=coves and is_finite(overlap) and overlap>=.015 and overlap<=.05
			contacts.append({"joint":"wall/roof","side":side,"z":z,"overlap":overlap})
		for x in [.4,1.3]:
			var roof:=vertical_interval(parts["CockpitRoof"+suffix],side*x,-6.1)
			var cover:=vertical_interval(parts.CockpitRoofBacking,side*x,-6.1)
			var gap: float=cover.x-roof.y
			backing=backing and is_finite(gap) and gap<=.001 and gap>=-.006
	check("formed wall feet seat into actual cabinet tops",landings)
	check("both ceiling edges bear into the formed coves",coves)
	check("headliners seat into their continuous roof backing",backing)
	check("actual enclosure bounds remain ahead of door pocket and swept leaves",door_clear)
	var clear:=diffusers.size()==2;var rays:=0
	for diffuser in diffusers:
		var bounds: AABB=(to_ship*diffuser.global_transform)*diffuser.mesh.get_aabb()
		for dx in [-.014,0.0,.014]:
			for dz in [-.75,0.0,.75]:
				var start:=bounds.get_center()+Vector3(dx,-bounds.size.y*.5-.001,dz)
				for faces in parts.values():clear=clear and geometry.first_hit(faces,start,start+Vector3.DOWN*.6)==null
				rays+=1
	check("existing diffuser emission faces remain open below the new lining",clear,"rays="+str(rays))
	check("enclosure stays within modest geometry cost",triangle_count<500,"triangles="+str(triangle_count))
	check("inspection preserves mission data and isolated save",before==JSON.stringify(g.mission.data) and saved==FileAccess.get_sha256(g.mission.path))
	FileAccess.open(t.output_dir.path_join("cockpit-enclosure.json"),FileAccess.WRITE).store_string(JSON.stringify({"parts":evidence,"contacts":contacts,"diffuser_rays":rays,"triangles":triangle_count,"gpu_validation":false}))
