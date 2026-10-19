extends "res://scripts/mission_verify.gd"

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
	var f:=FileAccess.open(save_path,FileAccess.WRITE)
	f.store_string(FileAccess.get_file_as_string(source))
	f.close()
	viewport=SubViewport.new()
	viewport.size=Vector2i(1024,720)
	viewport.own_world_3d=true
	viewport.render_target_update_mode=SubViewport.UPDATE_ALWAYS
	viewport.msaa_3d=Viewport.MSAA_2X
	root.add_child(viewport)
	game=load("res://src/main.tscn").instantiate()
	game.auto_mode=true
	viewport.add_child(game)
	game.player.testing=true
	await frames(12)
	check("new process reads existing account cargo and permit",game.mission.data.credits==530 and game.mission.data.loaded==5 and game.mission.data.economy.hold.ore.units==4 and game.mission.data.stage=="rendezvous" and game.flight.dock=="relay")
	check("start menu uses orbit without mouse capture",game.orbit.external and game.hud.menu.visible)
	check("720p start menu fits",Rect2(0,0,1024,720).encloses(game.hud.menu.get_global_rect()),str(game.hud.menu.get_global_rect()))
	await shot("01-start-menu")
	click(game.hud.start_button)
	await frames()
	check("start enters interior",game.player.active and not game.orbit.external)
	Engine.time_scale=4
	if not await route([Vector3(0,0,0),Vector3(0,0,-5.9)],"loaded ship cockpit access"): return finish()
	key(KEY_E)
	await frames()
	check("seat camera in front of headrest",game.player.seated and game.player.camera.global_position.z< -7.1)
	game.hud.hud_visible=false
	await shot("02-seated-cockpit")
	game.hud.hud_visible=true
	key(KEY_E)
	await frames()
	if not await route([Vector3(0,0,0),Vector3(2.1,0,0)],"reach airlock inside"): return finish()
	key(KEY_V)
	await frames()
	key(KEY_R)
	await frames()
	check("external launch allowed from inside",game.flight.dock.is_empty() and game.ship.doors[1].locked)
	key(KEY_V)
	await frames()
	game.player.test_direction=Vector3.RIGHT
	for i in 70: await physics_frame
	game.player.test_direction=Vector3.ZERO
	check("closed airlock blocks exit",game.player.position.x<3.05,str(game.player.position))
	if not await route([Vector3(1.7,0,0),Vector3(1.7,0,1.4)],"reach side seal"): return finish()
	game.player.test_direction=Vector3.RIGHT
	for i in 70: await physics_frame
	game.player.test_direction=Vector3.ZERO
	check("cannot bypass beside airlock",game.player.position.x<3.05,str(game.player.position))
	if not await route([Vector3(0,0,1.4)],"leave sealed side"): return finish()
	key(KEY_V)
	await frames()
	var e:=InputEventKey.new()
	e.physical_keycode=KEY_W
	e.pressed=true
	viewport.push_input(e)
	for i in 25: await physics_frame
	e=e.duplicate()
	e.pressed=false
	viewport.push_input(e)
	check("optional manual external thrust works",game.flight.speed>5)
	key(KEY_V)
	await frames()
	check("return to unseated body brakes manual flight",game.flight.throttle==0 and not game.flight.cruise)
	for i in 180: await physics_frame
	check("manual ship comes to rest",game.flight.speed<.01)
	var location: Vector3=game.flight.space_position
	key(KEY_V)
	await frames()
	key(KEY_ESCAPE)
	await frames()
	for i in 15: await physics_frame
	check("pause retains flight location",game.flight.space_position.is_equal_approx(location))
	game.reset_player()
	game.resume()
	await frames()
	check("safe reset restores interior and preserves progress",not game.orbit.external and game.mission.data.credits==530 and game.mission.data.loaded==5)
	viewport.size=Vector2i(1600,1000)
	game.hud.hud_visible=false
	key(KEY_V)
	await frames()
	game.orbit.orbit_yaw=-.85
	game.orbit.elevation=.42
	game.orbit.update_camera()
	await shot("03-final-exterior")
	game.orbit.orbit_yaw=2.3
	game.orbit.update_camera()
	await shot("04-final-aft")
	key(KEY_V)
	await frames()
	game.player.face(Vector3(-2.4,0,-1.8))
	await shot("05-final-habitat")
	check("original completed test save remains unchanged",FileAccess.get_sha256(source)==source_hash)
	finish()
