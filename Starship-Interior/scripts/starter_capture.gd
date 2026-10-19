extends "res://scripts/mission_verify.gd"

func run() -> void:
	var isolated:=false
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--capture-output="): output_dir=arg.trim_prefix("--capture-output=")
		if arg.begins_with("--mission-save=") and arg.contains("artifacts/"): isolated=true
	if not isolated or output_dir.is_empty(): quit(2); return
	output_dir=ProjectSettings.globalize_path(output_dir)
	DirAccess.make_dir_recursive_absolute(output_dir)
	viewport=SubViewport.new()
	viewport.size=Vector2i(1600,1000)
	viewport.own_world_3d=true
	viewport.render_target_update_mode=SubViewport.UPDATE_ALWAYS
	viewport.msaa_3d=Viewport.MSAA_2X
	root.add_child(viewport)
	await new_game()
	Engine.time_scale=1
	game.hud.hud_visible=false
	key(KEY_V)
	await frames()
	check("external key selects orbit camera",game.orbit.external and viewport.get_camera_3d()==game.orbit.camera)
	await shot("01-exterior")
	game.orbit.orbit_yaw=2.4
	game.orbit.update_camera()
	await shot("02-aft")
	key(KEY_V)
	await frames()
	check("first person restored",not game.orbit.external and viewport.get_camera_3d()==game.player.camera)
	game.player.face(Vector3(-2.5,1.5,-1.8))
	await shot("03-habitat")
	if not await route([Vector3(0,0,0),Vector3(0,0,-5.9)],"walk through cockpit door"): return finish()
	game.player.face(Vector3(0,0,-10))
	await shot("04-cockpit")
	if not await route([Vector3(0,0,0),Vector3(0,0,5.2)],"walk to cargo"): return finish()
	game.player.face(Vector3(0,0,9.8))
	await shot("05-service")
	game.hud.hud_visible=true
	key(KEY_M)
	await frames()
	await shot("06-map")
	finish()
