extends "res://scripts/mission_verify.gd"
## Synthetic display fixtures only. No financial or campaign writes.
func run() -> void:
	var isolated:=false
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--mission-save=") and arg.contains("artifacts/"): isolated=true
		if arg.begins_with("--capture-output="): output_dir=arg.trim_prefix("--capture-output=")
	if not isolated or output_dir.is_empty(): quit(2); return
	output_dir=ProjectSettings.globalize_path(output_dir)
	DirAccess.make_dir_recursive_absolute(output_dir)
	viewport=SubViewport.new()
	viewport.size=Vector2i(1280,800)
	viewport.own_world_3d=true
	viewport.render_target_update_mode=SubViewport.UPDATE_ALWAYS
	root.add_child(viewport)
	await new_game()
	game.player.position=Vector3(-5.5,-3,11.5)
	var ui: Control=game.mission_ui
	for dimensions in [Vector2i(1024,720),Vector2i(1280,800),Vector2i(1920,1080)]:
		viewport.size=dimensions
		await frames(6)
		for fixture in ["cold_setup","fan","pump","settlement","market"]:
			game.mission.data=game.mission.initial()
			var d: Dictionary=game.mission.data
			d.order_key="medical"
			d.loaded=1
			d.stage="checks"
			var station:="cargo"
			if fixture in ["fan","pump"]:
				d.stage="rendezvous"
				d.voyage.event=fixture
				d.voyage.plan=fixture
				d.voyage.elapsed=60.0
				d.voyage.temperature=12.0
				d.voyage.quality=95.0
				d.voyage.step=1
				station="engineering"
			if fixture=="settlement":
				d.stage="delivered"
				d.voyage.parts=120
				d.voyage.quality=83.0
				station="contracts"
			if fixture=="market":
				d.stage="settled"
				d.economy.hold.medicine={"units":2,"cost":360,"quality":45.0}
				station="contracts"
			ui.open(station)
			if fixture=="market":
				ui.view_mode="market"
				ui.commerce.selected="medicine"
				ui.commerce.quantity.value=2
				ui.refresh()
				ui.commerce.make_quote(false)
			await frames(8)
			var title:="%s-%dx%d" % [fixture,dimensions.x,dimensions.y]
			var bounds: Rect2=ui.panel.get_global_rect()
			check(title+" panel fits",Rect2(Vector2.ZERO,Vector2(dimensions)).grow(1).encloses(bounds))
			check(title+" footer fits",bounds.encloses(ui.close_button.get_global_rect()))
			for b in ui.action_buttons.values():
				if b.is_visible_in_tree(): check(title+" actions reachable",bounds.encloses(b.get_global_rect()) and b.get_global_rect().end.y<ui.close_button.get_global_rect().position.y)
			if fixture=="market": check(title+" sale confirm pinned",bounds.encloses(ui.commerce.confirm_button.get_global_rect()))
			await shot(title)
			ui.close()
	# Fan branch: actual local GUI at the correct physical terminal.
	game.mission.data=game.mission.initial()
	var d: Dictionary=game.mission.data
	d.order_key="medical"
	d.stage="rendezvous"
	d.loaded=1
	d.secured=true
	d.life=true
	d.power=true
	d.voyage.prepared=true
	d.voyage.plan="fan"
	d.voyage.event="fan"
	d.voyage.elapsed=30.0
	d.voyage.step=1
	game.player.position=Vector3(2.3,0,28.3)
	ui.open("engineering")
	await frames()
	await action("restart_fan")
	check("GUI fan reset resolves without spare or fee",game.mission.data.voyage.resolved and not game.mission.data.spare_issued and game.mission.data.voyage.parts==0)
	finish()
