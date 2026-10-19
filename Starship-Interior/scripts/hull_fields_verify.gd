extends RefCounted
var faces: Array=[]

func roof_y(x: float, z: float) -> float:
	var nearest:=-INF
	for f in faces:
		var hit=Geometry3D.segment_intersects_triangle(Vector3(x,4.5,z),Vector3(x,2,z),f[0],f[1],f[2])
		if hit is Vector3:nearest=maxf(nearest,hit.y)
	return nearest

func run(t: SceneTree) -> void:
	var exporter=preload("res://scripts/boarding_animation_export.gd").new()
	var exterior: Array=[]
	for mesh in t.game.ship.find_children("*","MeshInstance3D",true,false):
		if not mesh.mesh or not mesh.is_visible_in_tree() or not mesh.layers&2:continue
		var center: Vector3=mesh.global_transform*mesh.mesh.get_aabb().get_center()
		if center.y> -1.3 and center.y<5 and absf(center.x)<8 and absf(center.z)<13:exterior.append_array(exporter.triangles(mesh))
		if mesh.get_parent().name!="HullArmor":continue
		var vertices: PackedVector3Array=mesh.mesh.get_faces()
		for i in range(0,vertices.size(),3):
			if minf(vertices[i].y,minf(vertices[i+1].y,vertices[i+2].y))>2.3:
				faces.append([mesh.to_global(vertices[i]),mesh.to_global(vertices[i+1]),mesh.to_global(vertices[i+2])])
	FileAccess.open(t.output_dir.path_join("hull-preview.json"),FileAccess.WRITE).store_string(JSON.stringify({"triangles":exterior}))
	var continuous:=true;var minimum_step:=INF;var largest_step:=0.0
	for z in [-1.11,1.11,2.8,5.5,8.2,9.85]:
		for x in [-1.2,0.0,1.2]:
			var a:=roof_y(x,z-.001);var b:=roof_y(x,z+.001)
			continuous=continuous and is_finite(a) and is_finite(b)
			largest_step=maxf(largest_step,absf(a-b))
			minimum_step=minf(minimum_step,roof_y(x,z))
	t.check("formed roof has no open or stepped cross-section joints",continuous and largest_step<.003 and minimum_step>3,"largest joint step "+str(largest_step))
	var depth:=roof_y(1.2,5.5)-roof_y(0,5.5)
	t.check("roof has a real shallow service channel between broad lands",depth>.05 and depth<.085,"depth "+str(depth))
	t.check("roof remains within 15 cm of original crown",roof_y(1.2,5.5)<3.93 and roof_y(1.2,5.5)>3.88)
	t.check("existing grouped jet throats remain open and supported",preload("res://scripts/cargo_bays_verify.gd").new().nozzle_walls(t.game))
