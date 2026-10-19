extends "res://scripts/starter_verify.gd"

func run() -> void:
	var save_path:=""
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--mission-save=") and arg.contains("artifacts/"): save_path=arg.trim_prefix("--mission-save=")
		if arg.begins_with("--capture-output="): output_dir=arg.trim_prefix("--capture-output=")
	if save_path.is_empty() or output_dir.is_empty() or FileAccess.file_exists(save_path): quit(2); return
	var source:="res://artifacts/player-save-copy.json"
	var before:=FileAccess.get_sha256(source)
	var original: Dictionary=JSON.parse_string(JSON.parse_string(FileAccess.get_file_as_string(source)).payload)
	var f:=FileAccess.open(save_path,FileAccess.WRITE)
	f.store_string(FileAccess.get_file_as_string(source)); f.close()
	output_dir=ProjectSettings.globalize_path(output_dir)
	DirAccess.make_dir_recursive_absolute(output_dir)
	viewport=SubViewport.new(); viewport.size=Vector2i(1280,800)
	viewport.own_world_3d=true; viewport.render_target_update_mode=SubViewport.UPDATE_ALWAYS
	viewport.msaa_3d=Viewport.MSAA_2X; root.add_child(viewport)
	await new_game()
	check("existing routine-check save immediately permits departure",game.flight.can_launch() and game.mission.data.stage=="rendezvous")
	check("existing cargo wallet and event plan preserved",game.mission.data.loaded==original.loaded and game.mission.data.credits==original.credits and game.mission.data.economy==original.economy and game.mission.data.voyage.plan==original.voyage.plan)
	if not await visit("contracts"): return finish()
	await shot("01-resumed-order")
	await close_station()
	if not await route([Vector3(0,0,0),game.ship.PILOT_ACCESS],"existing save reaches cockpit directly"): return finish()
	key(KEY_E); await frames()
	check("existing save pilot seat accessible",game.player.seated)
	click(game.flight_ui.launch); await frames()
	check("existing save launches without any terminal checklist",game.flight.dock.is_empty())
	click(game.flight_ui.cruise); await frames()
	check("existing save cruise starts",game.flight.cruise)
	await shot("02-resumed-departure")
	check("source save copy remains unchanged",FileAccess.get_sha256(source)==before)
	finish()
