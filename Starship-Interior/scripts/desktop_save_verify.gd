extends "res://scripts/mission_verify.gd"

func run() -> void:
	var save_path:=""
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--mission-save=res://artifacts/"): save_path=arg.trim_prefix("--mission-save=")
		if arg.begins_with("--capture-output=res://artifacts/"): output_dir=arg.trim_prefix("--capture-output=")
	if save_path.is_empty() or output_dir.is_empty() or not FileAccess.file_exists(save_path): quit(2);return
	var envelope=JSON.parse_string(FileAccess.get_file_as_string(save_path))
	if not envelope is Dictionary or not envelope.get("payload") is String: quit(2);return
	var before: Dictionary=JSON.parse_string(envelope.payload)
	output_dir=ProjectSettings.globalize_path(output_dir);DirAccess.make_dir_recursive_absolute(output_dir)
	viewport=SubViewport.new();viewport.size=Vector2i(1280,800);viewport.own_world_3d=true
	viewport.render_target_update_mode=SubViewport.UPDATE_ALWAYS;root.add_child(viewport)
	await new_game()
	check("normal desktop profile retained",ProjectSettings.get_setting("application/config/name")=="逐光：边境航线" and OS.get_user_data_dir().replace("\\","/").ends_with("/Godot/app_userdata/逐光 · 舰内漫游"))
	check("new port enabled by desktop package",ProjectSettings.get_setting("port_preview/enabled",false))
	check("copied real save loaded without recovery warning",game.mission.warning.is_empty() and not game.mission.read_only)
	for field in ["serial","stage","credits","loaded","paid","receipt","economy"]:
		check("existing save retains "+field,game.mission.data.get(field)==before.get(field))
	check("existing dock restored",game.flight.dock==before.flight.dock)
	finish()
