extends "res://scripts/typography_verify.gd"
const Mission=preload("res://src/mission.gd")

func layout_check(tag: String) -> void:
	var ui=game.flight_ui
	check(tag+" dashboard fits",Rect2(Vector2.ZERO,Vector2(viewport.size)).encloses(ui.panel.get_global_rect()))
	check(tag+" retains upper view",ui.panel.size.y<viewport.size.y*.55)
	check(tag+" summary stays under150px",ui.panel.size.y<=150,str(ui.panel.size))
	if ui.expanded:
		check(tag+" drawer fits",Rect2(Vector2.ZERO,Vector2(viewport.size)).encloses(ui.drawer.get_global_rect()))
		check(tag+" drawer separated from summary",not ui.drawer.get_global_rect().intersects(ui.panel.get_global_rect()))
		check_buttons(ui.drawer)
	var previous: Rect2
	for box in ui.columns.get_children():
		check(tag+" column inside panel",ui.panel.get_global_rect().encloses(box.get_global_rect()))
		if previous.has_area(): check(tag+" no column overlap",previous.end.x<=box.get_global_rect().position.x)
		previous=box.get_global_rect()
	check_buttons(ui.panel)

func run() -> void:
	var save_path:=""
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--mission-save=") and arg.contains("artifacts/"): save_path=arg.trim_prefix("--mission-save=")
		if arg.begins_with("--capture-output="): output_dir=arg.trim_prefix("--capture-output=")
	if save_path.is_empty() or output_dir.is_empty() or FileAccess.file_exists(save_path): quit(2); return
	output_dir=ProjectSettings.globalize_path(output_dir)
	DirAccess.make_dir_recursive_absolute(output_dir)
	var fixture=Mission.new(save_path)
	check("isolated fixture earns capital",fixture.select_order("bulk").ok and fixture.act("accept").ok and fixture.act("load").ok and fixture.save_flight({"dock":"relay","pos":[0,0,-6000],"yaw":0,"pitch":0}) and fixture.act("deliver").ok)
	check("fixture buys ore at real price",fixture.trade(fixture.Economy.quote(fixture.data,"ore",4,true)).ok)
	check("fixture accepts medical contract",fixture.act("next").ok and fixture.select_order("medical").ok and fixture.act("accept").ok)
	viewport=SubViewport.new(); viewport.size=Vector2i(1024,720)
	viewport.own_world_3d=true; viewport.render_target_update_mode=SubViewport.UPDATE_ALWAYS
	viewport.msaa_3d=Viewport.MSAA_2X; root.add_child(viewport)
	await new_game()
	key(KEY_V); await frames()
	var ui=game.flight_ui
	check("planned destination and departure port",ui.destination.text=="启明港" and ui.origin.text.contains("远望站"))
	check("unloaded reservation distinguished from actual cargo",ui.cargo.text=="4 / 24 货位" and ui.manifest.text.contains("委托 0 / 4 U"))
	var proceeds: int=fixture.Economy.projected_sale_total(fixture.data,"haven","ore")
	var trade_margin: int=proceeds-fixture.Economy.basis(fixture.data.economy)
	check("combined estimate excludes sales principal",ui.earnings.text=="+%s CR" % game.hud.number(830+trade_margin) and ui.route_info.text.contains("售出 %d" % proceeds) and ui.route_info.text.contains("毛利 %+d" % trade_margin),ui.earnings.text)
	# A separate valid trading fixture checks negative estimates without changing the running voyage.
	var loss=Mission.new(save_path+".loss")
	check("loss fixture earns capital",loss.select_order("bulk").ok and loss.act("accept").ok and loss.act("load").ok and loss.save_flight({"dock":"relay","pos":[0,0,-6000],"yaw":0,"pitch":0}) and loss.act("deliver").ok)
	check("loss fixture buys expensive medicine",loss.trade(loss.Economy.quote(loss.data,"medicine",4,true)).ok)
	var original: Dictionary=game.mission.data
	game.mission.data=loss.data
	ui.refresh_summary()
	var loss_proceeds: int=loss.Economy.projected_sale_total(loss.data,"haven","medicine")
	var loss_margin: int=loss_proceeds-loss.Economy.basis(loss.data.economy)
	check("negative trade margin excludes purchase principal",loss_margin<0 and ui.earnings.text=="−%s CR" % game.hud.number(-loss_margin) and ui.route_info.text.contains("售出 %d" % loss_proceeds) and ui.earnings.get_theme_color("font_color")==Color("e4c698"),ui.earnings.text)
	game.mission.data=original
	ui.refresh_summary()
	click(ui.load_cargo); await frames()
	check("one click loads and refreshes manifest",ui.cargo.text=="8 / 24 货位" and ui.manifest.text.contains("委托 4 / 4 U") and not ui.load_cargo.visible)
	layout_check("mixed720")
	await shot("01-mixed-cargo-720")
	click(ui.toggle); await frames(10)
	check("manual collapse hides actions and healthy cold details",not ui.drawer.visible and not ui.launch.is_visible_in_tree() and not ui.alert.visible)
	check("compact summary under115px",ui.panel.size.y<=115,str(ui.panel.size))
	await shot("01b-compact-docked-720")
	await cockpit_controls()
	key(KEY_ESCAPE); await frames()
	check("pause hides dashboard",not ui.visible)
	key(KEY_ESCAPE); await frames()
	key(KEY_M); await frames()
	check("map hides dashboard",not ui.visible)
	key(KEY_M); await frames()
	await services("market")
	check("station dialog hides dashboard",not ui.visible)
	await close_station()
	check("dashboard returns after dialog",ui.visible)
	# In-memory damage is a rendering fixture, never the user's save.
	game.mission.data.voyage.quality=70.0
	await frames()
	check("quality loss lowers expected contract earnings",ui.earnings.text=="+%s CR" % game.hud.number(695+trade_margin),ui.earnings.text)
	check("cold quality shown in one alert strip",ui.alert.visible and ui.alert.text.contains("70.0%"))
	game.mission.data.voyage.quality=100.0
	game.mission.data.voyage.plan="none"
	await cockpit_controls()
	click(ui.launch); await frames()
	check("auto journey has single clear state",ui.state.text.contains("自动航行") and ui.launch.disabled and ui.brake.visible and not ui.services.visible)
	check("departure automatically folds controls",not ui.expanded and not ui.drawer.visible and not ui.alert.visible)
	for i in 180: await physics_frame
	check("compact route tracks real movement",game.flight.speed>0 and game.flight.distance()<5990)
	for dimensions in [Vector2i(1024,720),Vector2i(1280,800),Vector2i(1920,1080)]:
		viewport.size=dimensions; await frames(10)
		layout_check("compact"+str(dimensions.x))
		await shot("02-cruise-"+str(dimensions.x))
	viewport.size=Vector2i(1024,720); await frames(10)
	game.mission.data.voyage.plan="pump"
	game.mission.data.voyage.trigger_at=1.0
	for i in 100:
		await physics_frame
		if game.mission.data.voyage.event=="pump": break
	await frames()
	check("fault alert includes action and destination",ui.alert.text.contains("E 离席") and ui.destination.text=="启明港",ui.alert.text)
	check("fault stays visible with folded controls",ui.alert.is_visible_in_tree() and not ui.drawer.visible)
	game.notify("冷链警报：C-02 泵压异常。巡航继续，可离席前往工程舱；货舱有应急保冷。")
	await frames(3)
	check("persistent alarm replaces duplicate popup",not game.hud.toast.visible and ui.alert.is_visible_in_tree())
	check("cold fault does not imply navigation fault",ui.state.text=="自动航行" and ui.state.get_theme_color("font_color")==Color("a5ddd0"))
	layout_check("fault720")
	await shot("02-cold-alert-720")
	game.notify("应急保冷电池已耗尽，请恢复主冷却或尽快停靠。")
	await frames(3)
	check("distinct cold warning is not suppressed",game.hud.toast.visible)
	game.notify("航行存档未写入，飞船已安全停车。已有存档保留，请检查磁盘或关闭其他游戏实例。".repeat(3))
	await frames(3)
	var long_height: float=game.hud.toast.size.y
	check("save failure notice survives cold alarm",game.hud.toast.visible)
	game.notify("航行已恢复。")
	await frames(3)
	check("short toast shrinks after multiline notice",game.hud.toast.size.y<long_height and game.hud.toast.size.y<55,str(game.hud.toast.size))
	check("short toast sheds horizontal blank space",game.hud.toast.size.x<=200,str(game.hud.toast.size))
	await shot("02b-short-toast-720")
	await cockpit_controls()
	check("expand does not interrupt auto journey",game.flight.cruise and ui.drawer.visible)
	var remaining: float=game.flight.distance()
	for i in 20: await physics_frame
	check("open drawer does not freeze flight",game.flight.distance()<remaining)
	click(ui.brake)
	await frames(2)
	check("braking is distinct from manual flight",ui.state.text=="正在制动" and ui.status_detail.text.contains("减速至悬停"))
	await shot("02c-braking-720")
	for i in 180:
		await physics_frame
		if game.flight.speed==0: break
	await frames()
	check("stopped journey shows resume action",ui.state.text.contains("停车等待") and ui.launch.text.contains("继续") and not ui.launch.disabled)
	click(ui.toggle); await frames(10)
	key(KEY_C); await frames()
	check("C resumes while drawer folded",game.flight.cruise and not ui.expanded)
	key(KEY_X)
	for i in 180:
		await physics_frame
		if game.flight.speed==0: break
	check("X brakes while drawer folded",game.flight.speed==0 and not game.flight.cruise and not ui.expanded)
	key(KEY_E); await frames()
	check("leaving flight returns walking HUD",not ui.visible and not game.orbit.external and not game.player.seated)
	game.notify("冷链警报：C-02 泵压异常。请前往维修区。")
	await frames(3)
	check("walking retains cold alarm popup",game.hud.toast.visible)
	if not await route([Vector3(0,0,0),game.ship.PILOT_ACCESS],"walk to cockpit for dashboard"): return finish()
	key(KEY_E); await frames()
	viewport.size=Vector2i(1920,1080); await frames(10)
	check("first person seated dashboard restored",ui.visible and game.player.seated)
	layout_check("cockpit1080")
	await shot("03-cockpit-dashboard-1080")
	for dimensions in [Vector2i(1024,720),Vector2i(1280,800),Vector2i(2560,1080)]:
		viewport.size=dimensions; await frames(10)
		layout_check("cockpit"+str(dimensions.x))
		# Project the actual helm display's upper corners in the seated camera.
		var camera: Camera3D=viewport.get_camera_3d()
		var screen_top:=Vector3(0,1.24,-8.57)+Basis(Vector3.RIGHT,deg_to_rad(-20))*Vector3(0,.325,.08)
		check("cockpit summary clears physical instrument "+str(dimensions.x),ui.panel.get_rect().end.y+12<camera.unproject_position(screen_top).y)
		check("cockpit retains all four summary values "+str(dimensions.x),ui.destination.is_visible_in_tree() and ui.cargo.is_visible_in_tree() and ui.earnings.is_visible_in_tree() and ui.state.is_visible_in_tree())
		click(ui.toggle); await frames(10)
		layout_check("cockpitDrawer"+str(dimensions.x))
		click(ui.toggle); await frames(10)
		await shot("04-cockpit-"+str(dimensions.x))
	viewport.size=Vector2i(1024,720); await frames(10)
	key(KEY_V); await frames(10)
	check("external view restores lower strip",ui.panel.position.y>viewport.size.y*.7)
	key(KEY_C); await frames()
	for i in 3300:
		await physics_frame
		if game.flight.dock=="haven": break
	await frames(10)
	check("arrival still opens external station service",game.flight.dock=="haven" and ui.expanded and ui.delivery.is_visible_in_tree())
	key(KEY_V); await frames(10)
	check("docked return to cockpit folds service overlay",game.player.seated and not game.orbit.external and not ui.expanded)
	check("arrival hint follows collapsed cockpit controls",game.hud.toast.visible and game.hud.toast.text.contains("操作 +") and game.hud.toast.text.contains("卸货并结算"))
	await shot("05-docked-cockpit-720")
	click(ui.toggle); await frames(10)
	check("cockpit services remain one intentional expansion away",ui.expanded and ui.delivery.is_visible_in_tree())
	check("expanded arrival hint names visible delivery action",game.hud.toast.text.contains("卸货并结算") and not game.hud.toast.text.contains("操作 +"))
	click(ui.delivery); await frames(10)
	check("cockpit one click delivery still settles",game.mission.data.stage=="settled")
	click(ui.toggle); await frames(10)
	viewport.size=Vector2i(1920,1080); await frames(10)
	await shot("05-docked-cockpit-1080")
	finish()



