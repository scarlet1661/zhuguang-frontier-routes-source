extends "res://scripts/mission_verify.gd"

func run() -> void:
	var save_path:=""
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--mission-save=res://artifacts/"): save_path=arg.trim_prefix("--mission-save=")
		if arg.begins_with("--capture-output=res://artifacts/"): output_dir=arg.trim_prefix("--capture-output=")
	if save_path.is_empty() or output_dir.is_empty() or FileAccess.file_exists(save_path): quit(2);return
	output_dir=ProjectSettings.globalize_path(output_dir);DirAccess.make_dir_recursive_absolute(output_dir)
	viewport=SubViewport.new();viewport.size=Vector2i(1600,1000);viewport.own_world_3d=true
	viewport.render_target_update_mode=SubViewport.UPDATE_ALWAYS;root.add_child(viewport)
	await new_game()
	game.flight.cruise=false
	var d: Node3D=game.ship.doors[1]
	game.player.position=Vector3(0,0,0)
	d.locked=true
	await frames(45)
	var sill_hits:=true
	for y in [-.10,-.05,.005]:
		for z in [-.82,0,.82]:
			var query:=PhysicsRayQueryParameters3D.create(Vector3(3.26,y,z),Vector3(3.5,y,z))
			var hit: Dictionary=game.get_world_3d().direct_space_state.intersect_ray(query)
			sill_hits=sill_hits and not hit.is_empty()
	check("closed threshold has no low gap between deck and return liner",sill_hits)
	d.locked=false;game.player.position=Vector3(2.7,0,0)
	await frames(60)
	check("door fully opens on approach",is_equal_approx(d.progress,1.0))
	var opening_clear:=true
	for y in [.08,1.0,2.3]:
		for z in [-.7,0,.7]:
			var query:=PhysicsRayQueryParameters3D.create(Vector3(3.0,y,z),Vector3(4.3,y,z))
			opening_clear=opening_clear and game.get_world_3d().direct_space_state.intersect_ray(query).is_empty()
	check("open doorway has clear walking volume",opening_clear)
	await route([Vector3(6,0,0),Vector3(2,0,0)],"walk both ways over completed threshold")
	key(KEY_V);await frames();game.hud.hud_visible=false;game.flight_ui.visible=false
	check("painted collar and moving leaf skins installed",game.ship.has_node("AirlockCollar") and d.panels[0].has_node("PressureLeafSkin") and d.panels[1].has_node("PressureLeafSkin"))
	check("landing shoe follows telescopic bridge",game.flight.docks.haven.get_node("TelescopicBridge").has_node("BridgeLandingShoe"))
	game.orbit.camera.position=Vector3(6.8,2.5,2.6);game.orbit.camera.look_at(Vector3(3.6,1.25,0))
	await shot("airlock-open-outside")
	game.orbit.camera.position=Vector3(2.7,.08,.5);game.orbit.camera.look_at(Vector3(3.45,-.02,0))
	await shot("threshold-low-open")
	game.player.position=Vector3(0,0,0);d.locked=true;await frames(60)
	await shot("threshold-low-closed")
	game.orbit.camera.position=Vector3(6.8,2.5,2.6);game.orbit.camera.look_at(Vector3(3.6,1.25,0))
	await shot("airlock-closed-outside")
	game.orbit.camera.position=Vector3(5.6,.95,1.6);game.orbit.camera.look_at(Vector3(3.7,.05,0))
	await shot("landing-connection")
	finish()
