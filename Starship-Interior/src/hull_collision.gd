extends Node3D
## Fixed, hollow collision skin from the final authored shell, never a convex room volume.
## Build after boarding_bay has cut the fixed source meshes and moved the covers out.
# The continuous bonded canopy seal closes the gap between pane and painted frame.
# Cosmetic gasket/edge/steel streams remain excluded.
const SKIN_STREAMS: Array[String]=["Finish_blue","Finish_blue_dark","Finish_chalk","Finish_orange","Finish_transition","Finish_canopy_seal"]
var _ship: Node3D
var _sources: Array[Dictionary]=[]
var _built:=false

func setup(ship: Node3D, previous_children: Array) -> void:
	if _built or not _sources.is_empty():return
	_ship=ship;name="ExteriorHullCollision"
	for child in ship.get_children():
		if child!=self and not child in previous_children:_collect(child,"")
	call_deferred("_build")

func _collect(node: Node, inherited_role: String) -> void:
	var role: String=node.get_meta("hull_collision_role",inherited_role)
	if node is MeshInstance3D:
		var mesh: MeshInstance3D=node
		if mesh.get_meta("pressure_shell_surface",false):_sources.append({"mesh":mesh,"role":"shell"})
		elif mesh.get_meta("canopy_glass",false):_sources.append({"mesh":mesh,"role":"glazing"})
		elif mesh.has_meta("hull_collision_role") or (not role.is_empty() and str(mesh.name) in SKIN_STREAMS):
			_sources.append({"mesh":mesh,"role":role})
	for child in node.get_children():_collect(child,role)

func _face_key(a: Vector3, b: Vector3, c: Vector3) -> String:
	# Remove opposite-winding copies of identical faces; retain distinct offset layers.
	var keys:=PackedStringArray()
	for p in [a,b,c]:keys.append("%.6f,%.6f,%.6f" % [p.x,p.y,p.z])
	keys.sort()
	return ";".join(keys)

func _build() -> void:
	if _built:return
	_built=true
	var buckets: Dictionary={};var seen: Dictionary={};var sources: Array=[]
	var duplicate_faces:=0;var degenerate_faces:=0;var source_faces:=0
	var to_ship:=_ship.global_transform.affine_inverse()
	for entry in _sources:
		var mesh: MeshInstance3D=entry.mesh
		# A cut source with no fixed remnant is hidden by boarding_bay; its old mesh is stale.
		if not is_instance_valid(mesh) or not mesh.visible or mesh.mesh==null:continue
		var role: String=entry.role
		if not buckets.has(role):buckets[role]=[]
		var faces: PackedVector3Array=mesh.mesh.get_faces()
		var pose: Transform3D=to_ship*mesh.global_transform
		var accepted:=0
		for i in range(0,faces.size(),3):
			var a: Vector3=pose*faces[i];var b: Vector3=pose*faces[i+1];var c: Vector3=pose*faces[i+2]
			source_faces+=1
			if not a.is_finite() or not b.is_finite() or not c.is_finite() or (b-a).cross(c-a).length_squared()<.0000000001:
				degenerate_faces+=1;continue
			var key:=_face_key(a,b,c)
			if seen.has(key):duplicate_faces+=1;continue
			seen[key]=true
			buckets[role].append(a);buckets[role].append(b);buckets[role].append(c);accepted+=1
		sources.append({"path":str(mesh.get_path()),"role":role,"source_triangles":faces.size()/3,"accepted_triangles":accepted})
	var parts: Array=[];var total:=0
	for role in buckets:
		var points:=PackedVector3Array(buckets[role])
		if points.is_empty():continue
		var body:=StaticBody3D.new();body.name=str(role).capitalize();body.collision_layer=1;body.collision_mask=0
		body.add_to_group("exterior_hull_collision");body.set_meta("hull_collision_role",role);add_child(body)
		var skin:=ConcavePolygonShape3D.new();skin.backface_collision=true;skin.set_faces(points)
		var collider:=CollisionShape3D.new();collider.name="FixedSkin";collider.shape=skin;body.add_child(collider)
		var bounds:=AABB(points[0],Vector3.ZERO)
		for p in points:bounds=bounds.expand(p)
		var count: int=points.size()/3;total+=count
		body.set_meta("triangles",count)
		parts.append({"role":role,"triangles":count,"bounds_min":[bounds.position.x,bounds.position.y,bounds.position.z],"bounds_max":[bounds.end.x,bounds.end.y,bounds.end.z]})
	set_meta("collision_summary",{"triangles":total,"shape_count":parts.size(),"source_triangles":source_faces,"duplicate_faces_removed":duplicate_faces,"degenerate_faces_removed":degenerate_faces,"parts":parts,"sources":sources,"method":"Final cut fixed backing and primary paint streams, actual glazing and transformed drive shells; open concave skin; no convex fill","deduplication_metres":.000001})
	set_meta("collision_ready",true)
	_sources.clear()
