extends "res://scripts/mission_verify.gd"

func audit_formed_shell() -> void:
	var valid:=true;var outward:=true;var bounded:=true;var triangles:=0
	var geometry: Array=[]
	for node in game.ship.get_children():
		if not node.get_meta("integrated_shell",false): continue
		for item in node.get_children():
			if not item is MeshInstance3D: continue
			for index in item.mesh.get_surface_count():
				var arrays: Array=item.mesh.surface_get_arrays(index)
				var vertices: PackedVector3Array=arrays[Mesh.ARRAY_VERTEX]
				var normals: PackedVector3Array=arrays[Mesh.ARRAY_NORMAL]
				for i in range(0,vertices.size(),3):
					var a:=vertices[i];var b:=vertices[i+1];var c:=vertices[i+2]
					geometry.append([a,b,c])
					var cross: Vector3=(b-a).cross(c-a)
					for j in range(i,i+3):
						valid=valid and vertices[j].is_finite() and normals[j].is_finite() and normals[j].length()>.9
						bounded=bounded and absf(vertices[j].x)<6.9
					if cross.length_squared()>.00000001:
						outward=outward and cross.normalized().dot((normals[i]+normals[i+1]+normals[i+2]).normalized())<-.1
						triangles+=1
	check("formed skin contains finite vertices and usable normals",valid and triangles>100)
	check("formed skin normals agree with front face winding",outward)
	check("formed hull retains berth width clearance",bounded)
	var clear_view:=true
	for horizontal in [-.25,0.0,.25]:
		for tri in geometry:
			var hit=Geometry3D.ray_intersects_triangle(Vector3(0,1.87,-7.25),Vector3(horizontal,0,-1).normalized(),tri[0],tri[1],tri[2])
			if hit is Vector3: clear_view=false
	check("new outer skin leaves central pilot sightlines clear",clear_view)
	for side in [-1,1]:
		var origin:=Vector3(side*8.0,1.05,5.5);var direction:=Vector3(-side,0,0);var nearest:=INF
		for tri in geometry:
			var hit=Geometry3D.ray_intersects_triangle(origin,direction,tri[0],tri[1],tri[2])
			if hit is Vector3: nearest=minf(nearest,origin.distance_to(hit))
		check("broad shoulder silhouette is cut back from knife corner "+str(side),nearest>1.50 and nearest<2.0,str(nearest))

func inspect_pixel(pixel: Vector2) -> Array:
	var camera: Camera3D=game.orbit.camera
	var origin:=camera.project_ray_origin(pixel);var direction:=camera.project_ray_normal(pixel)
	var hits: Array=[]
	for mesh in game.ship.find_children("*","MeshInstance3D",true,false):
		if not mesh.is_visible_in_tree() or mesh.mesh==null: continue
		var nearest:=INF;var point:=Vector3.ZERO
		var t: Transform3D=mesh.global_transform
		var local_origin: Vector3=t.affine_inverse()*origin
		var local_direction: Vector3=(t.basis.inverse()*direction).normalized()
		for surface in mesh.mesh.get_surface_count():
			var arrays: Array=mesh.mesh.surface_get_arrays(surface)
			var vertices: PackedVector3Array=arrays[Mesh.ARRAY_VERTEX]
			var indices=arrays[Mesh.ARRAY_INDEX]
			var count: int=indices.size() if indices!=null and indices.size()>0 else vertices.size()
			for i in range(0,count,3):
				var a: int=indices[i] if indices!=null and indices.size()>0 else i
				var b: int=indices[i+1] if indices!=null and indices.size()>0 else i+1
				var c: int=indices[i+2] if indices!=null and indices.size()>0 else i+2
				var hit=Geometry3D.ray_intersects_triangle(local_origin,local_direction,vertices[a],vertices[b],vertices[c])
				if hit is Vector3 and origin.distance_to(t*hit)<nearest: nearest=origin.distance_to(t*hit);point=t*hit
		if nearest<INF: hits.append({"path":str(mesh.get_path()),"distance":nearest,"point":str(point),"material":str(mesh.material_override)})
	hits.sort_custom(func(a,b): return a.distance<b.distance)
	return hits.slice(0,6)

func run() -> void:
	var isolated:=false
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--mission-save=res://artifacts/") and not FileAccess.file_exists(arg.trim_prefix("--mission-save=")): isolated=true
		if arg.begins_with("--capture-output=res://artifacts/"): output_dir=arg.trim_prefix("--capture-output=")
	if not isolated or output_dir.is_empty(): quit(2);return
	output_dir=ProjectSettings.globalize_path(output_dir);DirAccess.make_dir_recursive_absolute(output_dir)
	viewport=SubViewport.new();viewport.size=Vector2i(1600,1000);viewport.own_world_3d=true
	viewport.render_target_update_mode=SubViewport.UPDATE_ALWAYS;viewport.msaa_3d=Viewport.MSAA_4X;root.add_child(viewport)
	await new_game();key(KEY_V);await frames()
	game.hud.hud_visible=false;game.flight_ui.visible=false
	for view in [["01-bow-quarter",Vector3(-23,14,-25),Vector3(0,1,0)],["02-shoulder",Vector3(13,10,-4),Vector3(0,1.7,2)],["03-stern",Vector3(-19,13,23),Vector3(0,1.5,4)]]:
		game.orbit.camera.position=view[1];game.orbit.camera.look_at(view[2]);await shot(view[0])
	for view in [["05-bow-close",Vector3(-8,5,-14),Vector3(0,1.4,-7.5)],["06-command-shoulder",Vector3(10,5,-7),Vector3(0,1.5,-5.5)]]:
		game.orbit.camera.position=view[1];game.orbit.camera.look_at(view[2]);await shot(view[0])
	key(KEY_V);await frames()
	await route([Vector3(0,0,-3.6),Vector3(0,0,-5.9)],"walk through command transition to pilot access")
	await frames();key(KEY_E);await frames()
	check("pilot seat entered through actual interaction",game.player.seated)
	game.hud.hud_visible=false;game.flight_ui.visible=false
	await shot("07-pilot-sightline")
	key(KEY_V);await frames();game.hud.hud_visible=false;game.flight_ui.visible=false
	if not "--baseline" in OS.get_cmdline_user_args():
		var assemblies:=0
		for node in game.ship.get_children():
			if node.has_meta("integrated_shell") and node.get_meta("integrated_shell"): assemblies+=1
		check("primary shell and drive roots use flush panel construction",assemblies==2)
		var cowls:=0
		for name in ["PortDrive","StarboardDrive"]:
			for node in game.ship.get_node(name).get_children():
				if node.get_meta("integrated_shell",false): cowls+=1
		check("both engine cowls use continuous close fitting skin",cowls==2)
		check("airlock remains separately sealed and operable",game.ship.has_node("AirlockCollar") and game.ship.doors[1].panels.size()==2)
		audit_formed_shell()
	# Diagnostic only: distinguish a geometric opening from a grazing cast-shadow artefact.
	for lamp in game.ship.find_children("*","Light3D",true,false): lamp.shadow_enabled=false
	game.orbit.camera.position=Vector3(13,10,-4);game.orbit.camera.look_at(Vector3(0,1.7,2))
	await shot("04-shoulder-shadow-diagnostic")
	finish()
