extends "res://scripts/mission_verify.gd"
## Layout fixtures only; the separate playthrough walks and trades end to end.
func fits(control: Control, bounds: Rect2) -> bool:
	return bounds.grow(1).encloses(control.get_global_rect())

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
	game.player.position=Vector3(-3.3,0,5.1)
	game.mission_ui.open("contracts")
	var ui: Control=game.mission_ui
	for dimensions in [Vector2i(1024,720),Vector2i(1280,800),Vector2i(1920,1080)]:
		viewport.size=dimensions
		await frames(8)
		for mode in ["task","market","ledger"]:
			click(ui.tab_buttons[mode])
			await frames(8)
			var title:="%s-%dx%d" % [mode,dimensions.x,dimensions.y]
			var bounds: Rect2=ui.panel.get_global_rect()
			check(title+" panel contained",fits(ui.panel,Rect2(Vector2.ZERO,Vector2(dimensions))))
			check(title+" footer visible",fits(ui.close_button,bounds) and fits(ui.feedback,bounds))
			if mode=="task":
				for b in ui.order_buttons.values(): check(title+" order comparison visible",fits(b,bounds))
				check(title+" accept visible",fits(ui.action_buttons.accept,bounds))
			if mode=="market":
				check(title+" confirm pinned inside panel",fits(ui.commerce.confirm_button,bounds) and ui.commerce.confirm_button.get_global_rect().end.y<ui.close_button.get_global_rect().position.y)
				click(ui.commerce.buy_button)
				await frames()
				check(title+" insufficient cash explained",ui.commerce.preview.text.contains("余额不足") and ui.commerce.confirm_button.disabled)
			await shot(title)
	# Deliberate selection and acceptance through engine-local mouse clicks.
	click(ui.tab_buttons.task)
	await frames()
	click(ui.order_buttons.bulk)
	await frames()
	check("bulk GUI selection changes quote",game.mission.data.order_key=="bulk" and ui.body.text.contains("1510"))
	await action("accept")
	check("bulk accepted with 20 reserved units",game.mission.Economy.reserved(game.mission.data)==20)
	finish()
