extends RefCounted
## Real solid contacts and surface integrity; run only in the existing headless harness.
const Form=preload("res://scripts/cockpit_form_verify.gd")
const Enclosure=preload("res://scripts/cockpit_enclosure_verify.gd")
var t: SceneTree
var form:=Form.new()
var enclosure:=Enclosure.new()

func check(title: String, ok: bool, detail: String="") -> void:
	t.check("cockpit junction / "+title,ok,detail)

func run(harness: SceneTree) -> void:
	t=harness
	if DisplayServer.get_name()!="headless" or not "--logic-only" in OS.get_cmdline_user_args():
		check("requires headless logic context",false);return
	var ship: Node3D=t.game.ship;var cabin: Node3D=ship.cabin
	var pose: Transform3D=ship.global_transform.affine_inverse()
	var data_before: String=JSON.stringify(t.game.mission.data)
	var saved: String=FileAccess.get_sha256(t.game.mission.path)
	var parts: Dictionary={};var supports: Dictionary={};var report: Array=[]
	for mesh in cabin.find_children("*","MeshInstance3D",true,false):
		if mesh.has_meta("cockpit_enclosure_support"):supports[int(mesh.get_meta("cockpit_enclosure_support"))]=enclosure.triangles(mesh,pose)
		if not mesh.has_meta("cockpit_junction"):continue
		var faces:=enclosure.triangles(mesh,pose);parts[str(mesh.name)]=faces
		check(str(mesh.name)+" is a closed solid with outward fronts",form.closed_single_shell(faces) and enclosure.signed_volume(faces)<-.000001 and enclosure.normals_match_clockwise_front(mesh))
		var arrays_ok:=true
		for surface in mesh.mesh.get_surface_count():
			var arrays: Array=mesh.mesh.surface_get_arrays(surface)
			var vertices: PackedVector3Array=arrays[Mesh.ARRAY_VERTEX]
			var uv: PackedVector2Array=arrays[Mesh.ARRAY_TEX_UV]
			var normals: PackedVector3Array=arrays[Mesh.ARRAY_NORMAL]
			var tangents: PackedFloat32Array=arrays[Mesh.ARRAY_TANGENT]
			arrays_ok=arrays_ok and uv.size()==vertices.size() and tangents.size()==vertices.size()*4
			for i in vertices.size():
				arrays_ok=arrays_ok and vertices[i].is_finite() and uv[i].is_finite()
				if tangents.size()!=vertices.size()*4:continue
				var tangent:=Vector3(tangents[i*4],tangents[i*4+1],tangents[i*4+2])
				arrays_ok=arrays_ok and tangent.is_finite() and tangent.length()>.9 and absf(tangent.dot(normals[i]))<.01 and is_finite(tangents[i*4+3])
			for i in range(0,vertices.size(),3):arrays_ok=arrays_ok and absf((uv[i+1]-uv[i]).cross(uv[i+2]-uv[i]))>.00000001
		check(str(mesh.name)+" has finite nondegenerate UVs and orthogonal tangents",arrays_ok)
		check(str(mesh.name)+" retains cockpit material and adds no collider",mesh.get_meta("cockpit_finish",false) and mesh.material_override is ShaderMaterial and mesh.find_children("*","CollisionShape3D",true,false).is_empty())
		report.append({"mesh":str(mesh.name),"triangles":faces.size(),"signed_volume":enclosure.signed_volume(faces)})
	var complete: bool=parts.has("CockpitJunctionRibLeft") and parts.has("CockpitJunctionRibRight") and parts.has("ConsoleReturnLeft") and parts.has("ConsoleReturnRight") and supports.has(-1) and supports.has(1)
	check("both installed ribs and shoulders are present",complete)
	if not complete:return
	var bridge: Array=enclosure.triangles(cabin.get_node("ConsoleBridge"),pose)
	for side in [-1,1]:
		var suffix: String="Left" if side<0 else "Right"
		var shoulder: Array=parts["ConsoleReturn"+suffix];var rib: Array=parts["CockpitJunctionRib"+suffix]
		var wing:=enclosure.vertical_interval(bridge,side*1.78,-7.69)
		var wing_return:=enclosure.vertical_interval(shoulder,side*1.78,-7.69)
		var cabinet:=enclosure.vertical_interval(supports[side],side*2.03,-7.40)
		var cabinet_return:=enclosure.vertical_interval(shoulder,side*2.03,-7.40)
		var surfaces: bool=is_finite(wing_return.y) and is_finite(cabinet_return.y) and wing_return.y>=wing.y-.001 and wing_return.y-wing.y<=.008 and cabinet_return.y>=cabinet.y-.001 and cabinet_return.y-cabinet.y<=.008
		check(suffix+" shoulder has continuous low step at actual wing and cabinet",surfaces,"wing delta="+str(wing_return.y-wing.y)+" cabinet delta="+str(cabinet_return.y-cabinet.y))
		var foot:=enclosure.vertical_interval(rib,side*2.075,-7.52)
		var seat:=enclosure.vertical_interval(shoulder,side*2.075,-7.52)
		var roof: Array=enclosure.triangles(cabin.get_node("CockpitRoof"+suffix),pose)
		var head:=enclosure.vertical_interval(rib,side*1.65,-7.00)
		var roof_seat:=enclosure.vertical_interval(roof,side*1.65,-7.00)
		check(suffix+" rib foot and head overlap actual supporting solids",foot.x<seat.y and foot.y>seat.x and head.x<roof_seat.y and head.y>roof_seat.x,"foot="+str(foot)+" seat="+str(seat)+" head="+str(head)+" roof="+str(roof_seat))
	check("inspection preserves mission and isolated save",data_before==JSON.stringify(t.game.mission.data) and saved==FileAccess.get_sha256(t.game.mission.path))
	FileAccess.open(t.output_dir.path_join("cockpit-junction.json"),FileAccess.WRITE).store_string(JSON.stringify({"parts":report,"gpu_validation":false}))
