extends "res://scripts/mission_verify.gd"

func look(target: Vector3) -> void:
	game.player.face(target)
	game.player.camera.look_at(target)

func run() -> void:
	var save_path:=""
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--mission-save=") and arg.contains("artifacts/"): save_path=arg.trim_prefix("--mission-save=")
		if arg.begins_with("--capture-output="): output_dir=arg.trim_prefix("--capture-output=")
	if save_path.is_empty() or output_dir.is_empty() or FileAccess.file_exists(save_path): quit(2); return
	output_dir=ProjectSettings.globalize_path(output_dir)
	DirAccess.make_dir_recursive_absolute(output_dir)
	var fixture:="res://artifacts/starter-v8/packed-full.json"
	var original_hash:=FileAccess.get_sha256(fixture)
	var f:=FileAccess.open(save_path,FileAccess.WRITE)
	f.store_string(FileAccess.get_file_as_string(fixture))
	f.close()
	viewport=SubViewport.new()
	viewport.size=Vector2i(1600,1000)
	viewport.own_world_3d=true
	viewport.render_target_update_mode=SubViewport.UPDATE_ALWAYS
	viewport.msaa_3d=Viewport.MSAA_4X
	root.add_child(viewport)
	await new_game()
	game.hud.hud_visible=false
	check("old mixed full load restored",game.mission.data.loaded==5 and game.mission.Economy.units(game.mission.data.economy)==4 and game.ship.cargo_crates.all(func(item): return item.visible))
	if not await route([Vector3(0,0,0),Vector3(0,0,2.85)],"enter loaded cargo deck"): return finish()
	look(Vector3(0,1.0,5.4))
	await shot("01-cargo-forward")
	if not await open_station("cargo"): return finish()
	await close_station()
	if not await route([Vector3(.65,0,4.7)],"pass starboard restraint edge"): return finish()
	look(Vector3(2.22,1,4.1))
	await shot("02-cargo-locks")
	if not await route([Vector3(-.65,0,4.7)],"cross aisle between full racks"): return finish()
	look(Vector3(-2.8,1.6,4.8))
	await shot("03-thermal-feed")
	if not await route([Vector3(0,0,6.55)],"reach aft comms with full load"): return finish()
	look(Vector3(-1.4,1.1,4.2))
	await shot("04-cargo-aft")
	if not await open_station("observation"): return finish()
	await close_station()
	if not await route([Vector3(0,0,7.6)],"cross service pressure frame"): return finish()
	look(Vector3(-1.25,1.3,8.9))
	await shot("05-service-overview")
	if not await route([game.mission_props.STATIONS.pump.point],"approach rebuilt pump"): return finish()
	look(Vector3(-1.95,1.15,8.6))
	await shot("06-pump-close")
	if not await open_station("pump"): return finish()
	await close_station()
	if not await route([Vector3(0,0,8.35),game.mission_props.STATIONS.engineering.point],"approach diagnostic equipment"): return finish()
	look(Vector3(2.1,1.2,8.75))
	await shot("07-engineering-close")
	if not await open_station("engineering"): return finish()
	await close_station()
	look(Vector3(-1.4,1.25,8.8))
	await shot("10-service-quarter")
	# Lighting-only probe, on isolated data: check the alarm palette remains readable.
	var normal_color: Color=game.ship.room_lights[0].light_color
	game.ship.set_emergency(true)
	await shot("11-emergency-lighting")
	check("alarm lighting changes working compartment palette",game.ship.room_lights[0].light_color!=normal_color)
	game.ship.set_emergency(false)
	check("normal work lighting restores after alarm",game.ship.room_lights[0].light_color==normal_color)
	if not await route([Vector3(0,0,8.8)],"reach rear service covers"): return finish()
	look(Vector3(0,1.45,9.6))
	await shot("08-rear-tools")
	# Detached visual probe checks unload ownership, restoring before leaving this isolated run.
	var loaded: Dictionary=game.mission.data
	game.mission.data=loaded.duplicate(true)
	game.mission.data.loaded=0
	game.mission.data.stage="settled"
	for good in game.mission.data.economy.hold: game.mission.data.economy.hold[good].units=0
	game.mission_props.sync()
	await frames()
	check("empty deck removes crates and their attached restraints",game.ship.cargo_crates.all(func(item): return not item.visible) and game.ship.workbay.restraints.all(func(item): return not item.is_visible_in_tree()))
	if not await route([Vector3(0,0,3.1)],"return through unloaded deck"): return finish()
	look(Vector3(-2.2,.5,4.8))
	await shot("09-empty-rails")
	game.mission.data=loaded
	game.mission_props.sync()
	await frames()
	check("loaded restraint state restores",game.ship.workbay.restraints.all(func(item): return item.is_visible_in_tree()))
	if not await route([Vector3(0,0,0),Vector3(8,0,0)],"return to boarding dock"): return finish()
	check("original fixture unchanged",FileAccess.get_sha256(fixture)==original_hash)
	finish()
