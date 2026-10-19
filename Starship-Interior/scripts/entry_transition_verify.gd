extends "res://scripts/mission_verify.gd"

func photo(title: String,at: Vector3,target: Vector3) -> void:
	game.orbit.camera.position=at;game.orbit.camera.look_at(target)
	await shot(title)

func run() -> void:
	var save_path:=""
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--mission-save=res://artifacts/"): save_path=arg.trim_prefix("--mission-save=")
		if arg.begins_with("--capture-output=res://artifacts/"): output_dir=arg.trim_prefix("--capture-output=")
	if save_path.is_empty() or output_dir.is_empty() or FileAccess.file_exists(save_path): quit(2);return
	output_dir=ProjectSettings.globalize_path(output_dir);DirAccess.make_dir_recursive_absolute(output_dir)
	viewport=SubViewport.new();viewport.size=Vector2i(1600,1000);viewport.own_world_3d=true
	viewport.render_target_update_mode=SubViewport.UPDATE_ALWAYS;viewport.msaa_3d=Viewport.MSAA_4X;root.add_child(viewport)
	await new_game()
	await route([Vector3(6,0,0),Vector3(2,0,0)],"walk from bridge across entry transition")
	key(KEY_V);await frames();game.hud.hud_visible=false;game.flight_ui.visible=false
	await photo("01-entry-sightline",Vector3(5.3,1.65,.1),Vector3(-2.4,1.2,0))
	await photo("02-inner-landing",Vector3(2.7,1.65,.65),Vector3(-1.4,.45,-.15))
	await photo("03-habitat",Vector3(.8,1.65,1.2),Vector3(-2.3,1.35,-1.6))
	game.player.position=Vector3(0,0,0);game.ship.doors[1].locked=true;await frames(60)
	await photo("04-inner-door-closed",Vector3(.5,1.65,-1.1),Vector3(3.35,1.25,0))
	if not "--baseline" in OS.get_cmdline_user_args():
		var lamp: Light3D=game.ship.get_node_or_null("EntryWash")
		check("entry light is bounded and interior only",lamp!=null and lamp.light_cull_mask==1 and lamp.spot_range<=4.1)
		var floor_count:=0
		for item in game.ship.get_children():
			if item is MeshInstance3D and item.has_meta("entry_deck"): floor_count+=1
		check("existing floor panels use unified entry finish",floor_count>=6)
		if lamp!=null:
			var normal: Color=lamp.light_color
			game.ship.set_emergency(true);await frames()
			check("entry wash follows emergency lighting",lamp.light_color==Color("ff995e"))
			await photo("05-emergency",Vector3(2.7,1.65,.65),Vector3(-1.4,.45,-.15))
			game.ship.set_emergency(false);await frames()
			check("normal entry colour restores",lamp.light_color==normal)
	game.ship.doors[1].locked=false;key(KEY_V);await frames()
	await route([Vector3(0,0,-3.6),Vector3(0,0,1.2),Vector3(2,0,0),Vector3(6,0,0)],"habitat passage and reboarding stay clear")
	finish()
