extends "res://scripts/mission_verify.gd"

func run() -> void:
	var save_path:=""
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--mission-save=") and arg.contains("artifacts/"): save_path=arg.trim_prefix("--mission-save=")
		if arg.begins_with("--capture-output="): output_dir=arg.trim_prefix("--capture-output=")
	if save_path.is_empty() or output_dir.is_empty() or FileAccess.file_exists(save_path): quit(2);return
	output_dir=ProjectSettings.globalize_path(output_dir);DirAccess.make_dir_recursive_absolute(output_dir)
	viewport=SubViewport.new();viewport.size=Vector2i(1600,1000);viewport.own_world_3d=true
	viewport.render_target_update_mode=SubViewport.UPDATE_ALWAYS;viewport.msaa_3d=Viewport.MSAA_4X;root.add_child(viewport)
	await new_game();key(KEY_V);await frames()
	var dock: Node3D=game.flight.docks.haven
	var bridge: Node3D=dock.get_node("TelescopicBridge")
	var overlap_area: float=walking_overlap(dock,bridge)
	check("bridge and platform have no coplanar walking overlap",overlap_area<.0001,"square metres="+str(overlap_area))
	# Test collision support on both sides of the mating line.
	var supported:=true
	for x in [8.8,8.98,9.0,9.02,9.2]:
		var hit: Dictionary=game.get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(Vector3(x,.3,0),Vector3(x,-.3,0)))
		supported=supported and not hit.is_empty() and absf(hit.position.y+.01)<.005
	check("bridge mating line has continuous level collision support",supported)
	var swept_clear:=true
	var deployed_scale: Vector3=bridge.scale
	for scale_x in [.08,.2,.4,.6,.8,1.0]:
		bridge.scale.x=scale_x
		swept_clear=swept_clear and walking_overlap(dock,bridge)<.0001
	bridge.scale=deployed_scale
	check("bridge deployment sweep has no coplanar mesh overlap",swept_clear)
	game.hud.hud_visible=false;game.flight_ui.visible=false
	var camera: Camera3D=game.orbit.camera
	for i in 5:
		camera.position=Vector3(10.4+i*.035,1.65,-.12+i*.06);camera.look_at(Vector3(5.6,.15,0))
		await shot("bridge-moving-"+str(i))
	camera.position=Vector3(-2,9,48);camera.look_at(Vector3(32,1,26));await shot("wall-maintenance")
	finish()

func walking_overlap(dock: Node3D,bridge: Node3D) -> float:
	var overlap_area:=0.0
	for item in bridge.find_children("*","MeshInstance3D",true,false):
		var size: Vector3=item.mesh.get_aabb().size
		if size.y>.04 or size.x<.5 or size.z<.5: continue
		var b: AABB=item.global_transform*item.mesh.get_aabb()
		for fixed in dock.get_children():
			if not fixed is MeshInstance3D: continue
			var fs: Vector3=fixed.mesh.get_aabb().size
			if fs.y>.04 or fs.x<.5 or fs.z<.5: continue
			var f: AABB=fixed.global_transform*fixed.mesh.get_aabb()
			if absf(b.end.y-f.end.y)>.0001: continue
			overlap_area+=maxf(0,minf(b.end.x,f.end.x)-maxf(b.position.x,f.position.x))*maxf(0,minf(b.end.z,f.end.z)-maxf(b.position.z,f.position.z))
	return overlap_area
