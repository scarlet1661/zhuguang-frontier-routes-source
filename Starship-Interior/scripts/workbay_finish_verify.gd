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
	var original: String=JSON.stringify(game.mission.data)
	# Display-only fixture uses copied data, never writes the mission or save.
	var d: Dictionary=game.mission.data.duplicate(true)
	d.stage="loading";d.loaded=5;d.secured=true;d.economy.hold.ore.units=12
	for category in ["hold","insulation","reliability"]:
		d.economy.ledger.append({"kind":"upgrade","key":category,"level":2})
	game.ship.upgrade_art.sync(d);game.ship.workbay.sync(d)
	for crate in game.ship.cargo_crates:
		crate.visible=true;game.mission_props.collision_visibility(crate,true)
	await frames()
	await route([Vector3(0,0,0),Vector3(0,0,3),Vector3(0,0,8.1),Vector3(.7,0,8.6),Vector3(-.7,0,8.6)],"loaded cargo and upgraded service remain reachable")
	key(KEY_V);await frames();game.hud.hud_visible=false;game.flight_ui.visible=false
	await photo("01-habitat-to-cargo",Vector3(0,1.65,.7),Vector3(0,1.3,5.8))
	await photo("02-cargo",Vector3(.35,1.75,6.8),Vector3(-1.1,1.2,3.7))
	await photo("03-cold-plant",Vector3(.3,1.75,5.25),Vector3(-2.9,1.9,5.6))
	await photo("04-service",Vector3(0,1.65,7.7),Vector3(-.45,1.2,9.5))
	await photo("05-pump",Vector3(.15,1.7,8.7),Vector3(-2.05,1.3,8.6))
	if not "--baseline" in OS.get_cmdline_user_args():
		var deck_count:=0
		var hardware_count:=0
		for mesh in game.ship.find_children("*","MeshInstance3D",true,false):
			if mesh.has_meta("workbay_deck"): deck_count+=1
			if mesh.has_meta("workbay_finish") and game.ship.upgrade_art.is_ancestor_of(mesh): hardware_count+=1
		check("aft deck replaced without overlay geometry",deck_count>=8)
		check("installed upgrade hardware shares working finish",hardware_count>20)
		var lamps: Array=[];var colors: Array=[];var masks_ok:=true
		for lamp in game.ship.room_lights:
			if lamp.has_meta("workbay_lighting"):
				lamps.append(lamp);colors.append(lamp.light_color);masks_ok=masks_ok and lamp.light_cull_mask==1
		check("working light changes remain interior only",lamps.size()>=6 and masks_ok)
		game.ship.set_emergency(true);await frames()
		var emergency_ok:=true
		for lamp in lamps: emergency_ok=emergency_ok and lamp.light_color==Color("ff995e")
		check("cargo and service follow emergency lighting",emergency_ok)
		await photo("06-service-emergency",Vector3(0,1.65,7.7),Vector3(-.45,1.2,9.5))
		game.ship.set_emergency(false);await frames()
		var restore_ok:=true
		for i in lamps.size(): restore_ok=restore_ok and lamps[i].light_color==colors[i]
		check("distinct working colours restore",restore_ok)
	d.voyage.event="pump";d.voyage.resolved=false;d.voyage.step=2
	game.ship.upgrade_art.sync(d);game.ship.workbay.sync(d)
	check("fault indicators retain semantic amber",game.ship.upgrade_art.control_lights[0].material_override==game.ship.materials.amber)
	check("isolation handwheel still follows repair state",is_equal_approx(game.ship.workbay.valve.rotation.x,PI*.25))
	check("art fixture leaves mission unchanged",JSON.stringify(game.mission.data)==original)
	key(KEY_V);await frames()
	await route([Vector3(0,0,8),Vector3(0,0,4.8),Vector3(0,0,0),Vector3(6,0,0)],"return through unified compartments and airlock")
	game.mission_props.sync()
	finish()
