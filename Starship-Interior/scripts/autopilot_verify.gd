extends "res://scripts/starter_verify.gd"
const Mission=preload("res://src/mission.gd")

func stop_and_wait() -> void:
	click(game.flight_ui.brake)
	for i in 200:
		await physics_frame
		if game.flight.speed<.01: break
	check("stop cancels cruise and docking",not game.flight.cruise and not game.flight.docking and game.flight.speed<.01)

func run() -> void:
	var save_path:=""
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--mission-save=") and arg.contains("artifacts/"): save_path=arg.trim_prefix("--mission-save=")
		if arg.begins_with("--capture-output="): output_dir=arg.trim_prefix("--capture-output=")
	if save_path.is_empty() or output_dir.is_empty() or FileAccess.file_exists(save_path): quit(2); return
	output_dir=ProjectSettings.globalize_path(output_dir)
	DirAccess.make_dir_recursive_absolute(output_dir)
	var source:="res://artifacts/starter-v8/packed-full.json"
	var source_hash:=FileAccess.get_sha256(source)
	var file:=FileAccess.open(save_path,FileAccess.WRITE)
	file.store_string(FileAccess.get_file_as_string(source)); file.close()
	viewport=SubViewport.new(); viewport.size=Vector2i(1024,720)
	viewport.own_world_3d=true; viewport.render_target_update_mode=SubViewport.UPDATE_ALWAYS
	viewport.msaa_3d=Viewport.MSAA_2X; root.add_child(viewport)
	await new_game()
	if not await route([Vector3(0,0,0),Vector3(8,0,0)],"boarding platform"): return finish()
	key(KEY_V); await frames()
	key(KEY_C); await frames()
	check("automatic departure cannot leave player on platform",game.flight.dock=="relay" and not game.flight.cruise)
	key(KEY_V); await frames()
	if not await route([Vector3(0,0,0)],"return aboard"): return finish()
	key(KEY_V); await frames()
	key(KEY_ESCAPE); await frames()
	game.flight.start_journey()
	check("paused journey command has no effect",game.flight.dock=="relay" and not game.flight.cruise)
	key(KEY_ESCAPE); await frames()
	# A real competing write on the isolated save must prevent departure.
	var other=Mission.new(save_path)
	check("competing save writes reserved spare",other.act("spare").ok)
	key(KEY_C); await frames()
	check("failed launch save leaves ship at origin",game.flight.dock=="relay" and game.flight.faulted_save and not game.flight.cruise and game.flight.speed==0 and not game.ship.doors[1].locked)
	check("failed launch cannot overwrite newer account",Mission.new(save_path).data.spare and Mission.new(save_path).data.flight.dock=="relay")
	await new_game()
	key(KEY_V); await frames()
	check("reload reads old ready cargo without resetting economy",game.mission.data.credits==530 and game.mission.data.loaded==5 and game.mission.data.economy.hold.ore.units==4)
	click(game.flight_ui.launch); await frames()
	check("one command releases lock and enables navigation",game.flight.dock.is_empty() and game.flight.cruise and game.ship.doors[1].locked)
	key(KEY_C); key(KEY_R); await frames()
	check("repeated journey shortcuts do not toggle cruise",game.flight.cruise and game.flight_ui.launch.disabled)
	for i in 140: await physics_frame
	await stop_and_wait()
	var stopped: Vector3=game.flight.space_position
	for i in 30: await physics_frame
	check("stopped vessel stays put without resuming itself",game.flight.space_position.is_equal_approx(stopped))
	check("resume button is available",not game.flight_ui.launch.disabled and game.flight_ui.launch.text.contains("继续"))
	click(game.flight_ui.launch); await frames()
	key(KEY_ESCAPE); await frames()
	var paused: Vector3=game.flight.space_position
	for i in 30: await physics_frame
	check("pause freezes active journey",game.flight.space_position.is_equal_approx(paused) and game.flight.cruise)
	key(KEY_ESCAPE); await frames()
	check("restart checkpoint saved",game.flight.checkpoint())
	var saved: Vector3=game.flight.space_position
	await new_game()
	check("midflight reload stays safe until resumed",game.flight.dock.is_empty() and game.flight.space_position.distance_to(saved)<.1 and game.flight.speed==0 and not game.flight.cruise and not game.flight.docking)
	key(KEY_V); await frames()
	click(game.flight_ui.launch); await frames()
	check("old in-flight save resumes with same one button",game.flight.cruise and game.mission.data.credits==530)
	for i in 3300:
		await physics_frame
		if game.flight.docking: break
	check("arrival enters automatic docking",game.flight.docking and game.flight.docking_port==game.mission.data.destination and game.flight_ui.launch.disabled)
	await shot("01-auto-docking")
	await stop_and_wait()
	check("stop during approach does not mark arrival",game.flight.dock.is_empty() and not game.mission.allowed("deliver") and game.ship.doors[1].locked)
	click(game.flight_ui.launch); await frames()
	check("resume approach does not need a separate docking command",game.flight.docking or game.flight.cruise)
	for i in 800:
		await physics_frame
		if game.flight.docking and game.flight.distance()<4: break
	check("docking reached final approach",game.flight.docking and game.flight.distance()<4)
	other=Mission.new(save_path)
	check("competing approach checkpoint",other.commit(other.data.duplicate(true),"Isolated concurrent checkpoint").ok)
	for i in 100:
		await physics_frame
		if game.flight.faulted_save: break
	check("failed arrival save cannot unlock or settle",game.flight.faulted_save and game.flight.dock.is_empty() and game.ship.doors[1].locked and not game.mission.allowed("deliver") and game.mission.data.credits==530)
	await new_game()
	key(KEY_V); await frames()
	click(game.flight_ui.launch)
	for i in 3300:
		await physics_frame
		if not game.flight.dock.is_empty(): break
	await frames()
	check("resumed journey docks and saves destination",game.flight.dock=="haven" and game.mission.data.flight.dock=="haven" and game.flight.speed==0 and not game.flight.cruise and not game.flight.docking)
	check("arrival opens airlock and restores services",not game.ship.doors[1].locked and game.flight_ui.services.visible and not game.flight_ui.delivery.disabled)
	check("automatic arrival does not sell or pay",game.mission.data.stage=="rendezvous" and game.mission.data.credits==530 and game.mission.data.economy.hold.ore.units==4)
	await shot("02-automatically-docked")
	key(KEY_C); key(KEY_R); await frames()
	check("repeat command after arrival cannot depart again",game.flight.dock=="haven")
	check("historical source fixture untouched",FileAccess.get_sha256(source)==source_hash)
	finish()
