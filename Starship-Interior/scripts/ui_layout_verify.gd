extends "res://scripts/ui_verify.gd"
## Layout fixtures use an isolated save and never persist synthetic progress.

func contained(control: Control, outer: Rect2) -> bool:
	var rect:=control.get_global_rect()
	return outer.grow(1).encloses(rect)

func run() -> void:
	var isolated:=false
	output_dir="res://artifacts/ui-v4"
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--mission-save=") and arg.contains("artifacts/"): isolated=true
	if not isolated:
		push_error("UI fixtures require an isolated save under artifacts/")
		quit(2)
		return
	viewport=SubViewport.new()
	viewport.size=Vector2i(1280,800)
	viewport.own_world_3d=true
	viewport.render_target_update_mode=SubViewport.UPDATE_ALWAYS
	root.add_child(viewport)
	game=load("res://src/main.tscn").instantiate()
	game.auto_mode=true
	viewport.add_child(game)
	await frames(12)
	game.resume()
	game.player.position=Vector3(-3.3,0,5.1)
	game.player.face(Vector3(-4,1.2,6))
	var ui: Control=game.mission_ui
	for dimensions in [Vector2i(1024,720),Vector2i(1280,800),Vector2i(1920,1080)]:
		viewport.size=dimensions
		await frames()
		for fixture in ["contracts","pump","settlement","journal"]:
			game.mission.data=game.mission.initial()
			if fixture=="pump":
				game.mission.data.stage="fault"
				game.mission.data.fault_step=2
			if fixture=="settlement":
				game.mission.data.stage="settled"
				game.mission.data.credits=1010
				game.mission.data.fault_step=3
			if fixture in ["pump","settlement"]:
				game.mission.data.loaded=3
				game.mission.data.secured=true
				game.mission.data.life=true
				game.mission.data.power=true
			if fixture=="journal":
				for i in 40:
					game.mission.data.journal.append("记录 %02d：已完成设备检查。冷却回路 C-02 的压力与温度稳定，等待舰桥确认接驳窗口。" % i)
			ui.open("contracts" if fixture=="settlement" else fixture)
			await frames()
			var name_text: String="%s-%dx%d" % [fixture,dimensions.x,dimensions.y]
			var bounds: Rect2=ui.panel.get_global_rect()
			check(name_text+" panel fits viewport",contained(ui.panel,Rect2(Vector2.ZERO,Vector2(dimensions))))
			check(name_text+" content and close fit panel",contained(ui.body,bounds) and contained(ui.close_button,bounds) and contained(ui.feedback,bounds))
			for b in ui.action_buttons.values():
				check(name_text+" action visible without scrolling",contained(b,bounds) and b.get_global_rect().end.y<ui.close_button.get_global_rect().position.y)
			if fixture=="pump":
				check(name_text+" unavailable action explains next step",ui.action_buttons.replace.disabled and ui.objective.text.contains("领取"))
				click_at(ui.action_buttons.replace.get_global_rect().get_center())
				await frames()
				check(name_text+" clicking disabled repair has no effect",game.mission.data.fault_step==2 and not game.mission.data.spare)
			if fixture=="journal":
				check(name_text+" long log is scrollable",ui.body.get_content_height()>ui.body.size.y)
				var wheel:=InputEventMouseButton.new()
				wheel.position=ui.body.get_global_rect().get_center()
				wheel.global_position=wheel.position
				wheel.button_index=MOUSE_BUTTON_WHEEL_DOWN
				wheel.pressed=true
				viewport.push_input(wheel)
				await frames()
				check(name_text+" wheel reveals later log entries",ui.body.get_v_scroll_bar().value>0)
			await screenshot(name_text)
			ui.close()
		game.mission.data=game.mission.initial()
		game.mission.data.stage="loading"
		game.hud.map_open=true
		await frames()
		await screenshot("map-%dx%d" % [dimensions.x,dimensions.y])
		game.hud.map_open=false
	# Real GUI focus navigation: Enter initially closes, Tab deliberately selects action.
	viewport.size=Vector2i(1280,800)
	game.mission.data=game.mission.initial()
	ui.open("contracts")
	await frames()
	key(KEY_ENTER)
	await frames()
	check("Enter at terminal open cannot accept accidentally",not ui.panel.visible and game.mission.data.stage=="available")
	ui.open("contracts")
	await frames()
	key(KEY_TAB)
	await frames()
	check("Tab can focus accept action",ui.action_buttons.accept.has_focus())
	key(KEY_ENTER)
	await frames()
	check("keyboard action persists contract and gives feedback",game.mission.data.stage=="loading" and ui.feedback.text.begins_with("已保存"))
	ui.close()
	game.notify("带载自检中止：冷却回路 C-02 电流异常。交接许可已锁定，请前往工程舱诊断并隔离回路，然后领取备用泵芯。")
	await frames()
	check("long toast wraps within viewport",contained(game.hud.toast,Rect2(Vector2.ZERO,Vector2(viewport.size))) and game.hud.toast.get_line_count()>1)
	await screenshot("hud-notification")
	var f:=FileAccess.open(output_dir+"/layout-verification.json",FileAccess.WRITE)
	f.store_string(JSON.stringify(results,"\t"))
	f.close()
	var ok:=true
	for r in results: ok=ok and r.passed
	quit(0 if ok else 1)
