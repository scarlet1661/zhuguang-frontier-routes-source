extends "res://scripts/mission_verify.gd"

func run() -> void:
	var isolated:=false
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--mission-save=") and arg.contains("artifacts/") and not FileAccess.file_exists(arg.trim_prefix("--mission-save=")): isolated=true
		if arg.begins_with("--capture-output="): output_dir=arg.trim_prefix("--capture-output=")
	if not isolated or output_dir.is_empty(): quit(2);return
	output_dir=ProjectSettings.globalize_path(output_dir);DirAccess.make_dir_recursive_absolute(output_dir)
	viewport=SubViewport.new();viewport.size=Vector2i(1600,1000);viewport.own_world_3d=true
	viewport.render_target_update_mode=SubViewport.UPDATE_ALWAYS;viewport.msaa_3d=Viewport.MSAA_4X;root.add_child(viewport)
	await new_game()
	if not await route([Vector3(0,0,0),Vector3(10,0,0)],"walk outside under new header"): return finish()
	game.player.face(Vector3(3.8,2,0));await shot("01-boarding-header")
	if not await walk(Vector3(13.8,0,0)): return finish()
	game.player.face(Vector3(18,1.5,0));await shot("03-station-entrance")
	if not await walk(Vector3(5.1,0,0)): return finish()
	game.player.face(Vector3(3.8,2.2,0));await shot("02-header-close")
	if not await route([Vector3(0,0,0),Vector3(0,0,8.4)],"reboard through header and reach repair area"): return finish()
	finish()
