extends "res://scripts/upgrades_ui_verify.gd"

func gear_visible() -> bool:
	for leg in game.ship.berth_art.legs:
		if leg.is_visible_in_tree(): return true
	return false

func exterior_photo(title: String, yaw_value: float=-.95, elevation_value: float=.35, distance_value: float=34) -> void:
	game.hud.hud_visible=false
	game.flight_ui.visible=false
	game.orbit.orbit_yaw=yaw_value;game.orbit.elevation=elevation_value;game.orbit.distance=distance_value;game.orbit.update_camera()
	await shot(title)
	game.flight_ui.visible=true;game.hud.hud_visible=true

func run() -> void:
	var save_path:=""
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--mission-save=") and arg.contains("artifacts/"): save_path=arg.trim_prefix("--mission-save=")
		if arg.begins_with("--capture-output="): output_dir=arg.trim_prefix("--capture-output=")
	if save_path.is_empty() or output_dir.is_empty() or FileAccess.file_exists(save_path): quit(2);return
	output_dir=ProjectSettings.globalize_path(output_dir);DirAccess.make_dir_recursive_absolute(output_dir)
	var fixture=Mission.new(save_path)
	check("leg fixture ready",fixture.select_order("bulk").ok and fixture.act("accept").ok and fixture.act("load").ok)
	viewport=SubViewport.new();viewport.size=Vector2i(1600,1000);viewport.own_world_3d=true
	viewport.render_target_update_mode=SubViewport.UPDATE_ALWAYS;viewport.msaa_3d=Viewport.MSAA_4X;root.add_child(viewport)
	await new_game();key(KEY_V);await frames()
	check("load docked has gear immediately deployed",game.ship.berth_art.deployed==1 and gear_visible())
	for leg in game.ship.berth_art.legs: check("deployed shoe meets landing apron",absf(leg.to_global(Vector3(0,-.935,0)).y+1.635)<.002)
	for door in game.ship.berth_art.doors:
		check("open cover retracts toward ship center",absf(door.position.x)<absf(door.get_meta("closed").x))
	check("load docked has connected boarding bridge",is_equal_approx(game.flight.docks.haven.get_node("TelescopicBridge").scale.x,1))
	check("unused other station has retracted bridge",is_equal_approx(game.flight.docks.relay.get_node("TelescopicBridge").scale.x,.08))
	await exterior_photo("01-docked")
	await exterior_photo("02-deployed-feet",-.95,.03,27)
	await cockpit_controls();click(game.flight_ui.launch);await frames()
	check("one button starts departure",game.flight.cruise and game.flight.dock.is_empty())
	for i in 400:
		await physics_frame
		if game.flight.space_position.length()>300 and game.ship.berth_art.deployed==0: break
	check("flight has all four legs fully stowed",game.ship.berth_art.deployed==0 and not gear_visible())
	check("origin bridge withdraws",is_equal_approx(game.flight.docks.haven.get_node("TelescopicBridge").scale.x,.08))
	for door in game.ship.berth_art.doors: check("belly cover closes flush",door.position.is_equal_approx(door.get_meta("closed")))
	await exterior_photo("03-clean-flight",-.95,.1,29)
	await exterior_photo("04-belly-doors",-.65,-.48,29)
	# Reload uses the existing saved in-flight pose and reconstructs folded equipment immediately.
	check("inflight checkpoint saves",game.flight.checkpoint());await new_game();key(KEY_V);await frames()
	check("reload in flight never flashes landing legs",game.ship.berth_art.deployed==0 and not gear_visible() and game.flight.dock.is_empty())
	await cockpit_controls();click(game.flight_ui.launch);await frames()
	var approach_seen:=false
	for i in 4000:
		await physics_frame
		if not approach_seen and game.flight.docking and game.flight.distance()<45:
			approach_seen=true
			check("approach automatically deploys hardware",game.ship.berth_art.target==1 and game.ship.berth_art.deployed>.25 and game.flight.docks.relay.get_node("TelescopicBridge").scale.x>.5)
			await exterior_photo("05-auto-approach",-.8,.3,44)
		if not game.flight.dock.is_empty(): break
	await frames(30)
	check("auto docking completes without a new command",approach_seen and game.flight.dock=="relay" and game.flight.speed==0)
	check("destination bridge connected and gear deployed",gear_visible() and game.ship.berth_art.deployed==1 and is_equal_approx(game.flight.docks.relay.get_node("TelescopicBridge").scale.x,1))
	check("berth sign shows actual port and lock state",game.flight.docks.relay.get_node("BerthStatus").text.contains("远望") and game.flight.docks.relay.get_node("BerthStatus").text.contains("已锁定"))
	await exterior_photo("06-arrival",2.35,.43,34)
	await cockpit_controls();click(game.flight_ui.delivery);await frames();check("delivery still single click",game.mission.data.stage=="settled")
	key(KEY_V);await frames()
	if not await route([Vector3(0,0,0),Vector3(10,0,0)],"disembark through automatic bridge"): return finish()
	game.player.face(Vector3(0,1,0));await shot("07-boarding")
	if not await route([Vector3(0,0,0),Vector3(0,0,8.4)],"reboard and reach repair area"): return finish()
	await new_game();check("destination dock survives reload",game.flight.dock=="relay" and gear_visible() and game.ship.berth_art.deployed==1)
	finish()
