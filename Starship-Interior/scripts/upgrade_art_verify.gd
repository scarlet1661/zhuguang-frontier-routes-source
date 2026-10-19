extends "res://scripts/upgrades_ui_verify.gd"

func count_visible_boxes() -> int:
	var n:=0
	for rack in game.ship.upgrade_art.payload:
		for box in rack:
			if box.is_visible_in_tree(): n+=1
	return n

func inspect_hardware(level: int) -> void:
	var art=game.ship.upgrade_art
	for category in art.modules:
		for i in 2: check("hardware matches level %s %d/%d" % [category,i,level],art.modules[category][i].visible==(i<level))
	check("capacity signage matches real capacity",art.capacity_label.text.contains(str(24+level*4)+"U"))
	check("empty ship has no phantom cargo",count_visible_boxes()==0)
	if game.orbit.external: key(KEY_V);await frames()
	game.hud.hud_visible=false
	game.mission_props.set_process(false)
	for marker in game.mission_props.markers.values(): marker.visible=false
	if not await route([Vector3(0,0,game.player.position.z),Vector3(0,0,2.8)],"walk to upgrade rack overview "+str(level)): return
	game.player.face(Vector3(0,1.7,4.5))
	await shot("mk%d-cargo" % level)
	await walk(Vector3(.35,0,5.15));game.player.face(Vector3(-2.15,1.9,3.8));game.player.camera.rotation.x=.10
	await shot("mk%d-rack-detail" % level)
	await walk(Vector3(-.75,0,5.7));game.player.face(Vector3(-3,1.9,5.8));game.player.camera.rotation.x=.13
	await shot("mk%d-cold" % level)
	await route([Vector3(0,0,5.7),Vector3(0,0,8.1)],"walk to engineering hardware "+str(level))
	game.player.face(Vector3(0,1.7,9.5));await shot("mk%d-service" % level)
	game.mission_props.set_process(true);game.hud.hud_visible=true

func run() -> void:
	var save_path:=""
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--mission-save=") and arg.contains("artifacts/"): save_path=arg.trim_prefix("--mission-save=")
		if arg.begins_with("--capture-output="): output_dir=arg.trim_prefix("--capture-output=")
	if save_path.is_empty() or output_dir.is_empty() or FileAccess.file_exists(save_path): quit(2);return
	output_dir=ProjectSettings.globalize_path(output_dir);DirAccess.make_dir_recursive_absolute(output_dir)
	var fixture=Mission.new(save_path)
	for i in 7:
		if i>0: fixture.act("next")
		check("fixture earns capital",fixture.select_order("bulk").ok and fixture.act("accept").ok and fixture.act("load").ok and fixture.save_flight({"dock":"","pos":[0,0,0],"yaw":0,"pitch":0}) and fixture.save_flight({"dock":fixture.data.destination,"pos":[0,0,-6000 if fixture.data.destination=="relay" else 0],"yaw":0,"pitch":0}) and fixture.act("deliver").ok)
	viewport=SubViewport.new();viewport.size=Vector2i(1600,1000);viewport.own_world_3d=true
	viewport.render_target_update_mode=SubViewport.UPDATE_ALWAYS;viewport.msaa_3d=Viewport.MSAA_4X;root.add_child(viewport)
	await new_game();await inspect_hardware(0)
	for level in [1,2]:
		key(KEY_V);await frames();await cockpit_controls();await services("task");click(game.mission_ui.tab_buttons.upgrades);await frames()
		var ui=game.mission_ui.upgrades
		for category in E.UPGRADES:
			ui.ensure_control_visible(ui.cards[category].button);await frames();click(ui.cards[category].button);await frames()
			click(ui.confirm_button);await frames()
			check("purchase immediately installs "+category+str(level),E.level(game.mission.data.economy,category)==level and game.ship.upgrade_art.modules[category][level-1].visible)
		await close_station();await inspect_hardware(level)
	# Rendering does not mutate the economy, voyage plan, quality, credits or save.
	var prior: String=JSON.stringify(game.mission.data)
	for i in 5: game.ship.upgrade_art.sync(game.mission.data)
	check("hardware sync is read-only",JSON.stringify(game.mission.data)==prior)
	# Partial / reserved payload boundaries tested on an isolated copied dictionary.
	var d: Dictionary=game.mission.data.duplicate(true)
	d.stage="loading";d.loaded=0;d.order_key="bulk";d.economy.hold.ore.units=12
	game.ship.upgrade_art.sync(d);check("unloaded reservation never creates boxes",count_visible_boxes()==0)
	d.loaded=4;game.ship.upgrade_art.sync(d);check("loaded mixed cargo creates four overflow boxes",count_visible_boxes()==4)
	d.loaded=5;game.ship.upgrade_art.sync(d);check("loaded mixed cargo creates eight overflow boxes",count_visible_boxes()==8)
	d.stage="settled";game.ship.upgrade_art.sync(d);check("settled contract removes only contract payload",count_visible_boxes()==0)
	game.mission_props.sync()
	key(KEY_V);await frames();await cockpit_controls();await services("market");await trade("ore",32,true);await close_station()
	check("32 real purchased units fill eight added slots",count_visible_boxes()==8)
	key(KEY_V);await frames();await route([Vector3(0,0,8),Vector3(0,0,2.8)],"full cargo aisle stays clear")
	game.player.face(Vector3(0,1.7,4.5));await shot("mk2-loaded")
	for id in ["cargo","observation","pump","engineering","equipment","contracts","life","crew","bridge"]:
		if not await visit(id): return finish()
		await close_station()
	await new_game();check("reload reconstructs all purchased hardware and payload",E.capacity(game.mission.data.economy)==32 and count_visible_boxes()==8 and game.ship.upgrade_art.modules.insulation[1].visible and game.ship.upgrade_art.modules.reliability[1].visible)
	key(KEY_V);await frames();await cockpit_controls();await services("market");await trade("ore",32,false);await close_station()
	check("unloading empties payload but preserves installed racks",count_visible_boxes()==0 and game.ship.upgrade_art.modules.hold[0].visible and game.ship.upgrade_art.modules.hold[1].visible)
	# Real fault status drives device lamps without asserting the pump is repaired.
	d=game.mission.data.duplicate(true);d.voyage.event="pump";d.voyage.resolved=false;d.voyage.step=1
	game.ship.upgrade_art.sync(d)
	check("hardware fault lamp follows pump state",game.ship.upgrade_art.control_labels[0].text.contains("CHECK C-02") and game.ship.upgrade_art.control_lights[0].material_override==game.ship.materials.amber)
	var original: Dictionary=game.mission.data
	d.voyage.step=2;game.mission.data=d;game.mission_props.sync()
	check("isolated modern pump uses amber matching status",game.mission_props.pump_status.text.contains("ISOLATED") and game.mission_props.pump_indicator.material_override==game.ship.materials.amber)
	game.mission.data=original
	game.mission_props.sync()
	finish()
