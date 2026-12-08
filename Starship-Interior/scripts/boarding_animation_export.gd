extends RefCounted
const SAMPLES:=90
## Capture real model poses with the headless display. No windows or save mutation.
func triangles(mesh: MeshInstance3D) -> Array:
	var out: Array=[];var color:=Color("65706c")
	var mat: Material=mesh.material_override
	if mat is ShaderMaterial:
		var tint=mat.get_shader_parameter("tint")
		if not tint is Color:tint=mat.get_shader_parameter("paint")
		if tint is Color:color=tint
	elif mat is StandardMaterial3D:
		color=mat.albedo_color
		if mat.transparency!=BaseMaterial3D.TRANSPARENCY_DISABLED:return out
	var vertices: PackedVector3Array=mesh.mesh.get_faces()
	for i in range(0,vertices.size(),3):
		var points: Array=[]
		for j in 3:
			var p: Vector3=mesh.global_transform*vertices[i+j];points.append([p.x,p.y,p.z])
		out.append([points,[color.r,color.g,color.b]])
	return out

func run(t: SceneTree) -> void:
	var g=t.game;var boarding=g.ship.get_node("ShipBoarding")
	g.flight.set_process(false);g.flight.set_physics_process(false);g.cargo_handling.set_process(false)
	g.player.position=Vector3(0,0,-3.6)
	var still: Array=[];var moving: Array[MeshInstance3D]=[]
	for m in g.find_children("*","MeshInstance3D",true,false):
		if not m.is_visible_in_tree() or not m.mesh or not m.layers&2 or m.global_position.length()>250:continue
		if boarding.is_ancestor_of(m):moving.append(m)
		else:still.append_array(triangles(m))
	FileAccess.open(t.output_dir.path_join("boarding-static.json"),FileAccess.WRITE).store_string(JSON.stringify(still))
	boarding.update_deployment(false,0,true)
	var frames: Array=[]
	for phase in [true,false]:
		for i in SAMPLES+1:
			if i>0:boarding.update_deployment(phase,boarding.DURATION/SAMPLES)
			var data: Array=[]
			for m in moving:data.append_array(triangles(m))
			frames.append({"phase":"deploy" if phase else "stow","extension":boarding.extension,"triangles":data})
	t.check("preview / actual runtime reaches both deployment endpoints",float(frames[SAMPLES].extension)>.9999 and float(frames.back().extension)<.0001)
	t.check("preview / real ship-owned mechanism captured in 182 poses",frames.size()==2*(SAMPLES+1) and moving.size()>20)
	var info={"source":"runtime ShipBoarding.update_deployment", "samples_per_direction":SAMPLES,"seconds_per_direction":boarding.DURATION,"display":"headless CPU geometry only","frames":frames}
	FileAccess.open(t.output_dir.path_join("boarding-motion.json"),FileAccess.WRITE).store_string(JSON.stringify(info))
