extends "res://scripts/typography_verify.gd"
const Mission=preload("res://src/mission.gd")

func run() -> void:
	var save_path:=""
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--mission-save=") and arg.contains("artifacts/"): save_path=arg.trim_prefix("--mission-save=")
		if arg.begins_with("--capture-output="): output_dir=arg.trim_prefix("--capture-output=")
	if save_path.is_empty() or output_dir.is_empty() or FileAccess.file_exists(save_path): quit(2); return
	output_dir=ProjectSettings.globalize_path(output_dir)
	DirAccess.make_dir_recursive_absolute(output_dir)
	var fixture=Mission.new(save_path)
	check("fixture earns real starting capital",fixture.select_order("bulk").ok and fixture.act("accept").ok and fixture.act("load").ok and fixture.save_flight({"dock":"relay","pos":[0,0,-6000],"yaw":0,"pitch":0}) and fixture.act("deliver").ok)
	check("isolated fixture repositions without changing ledger",fixture.depart_free({"dock":"","pos":[0,0,-6000],"yaw":0,"pitch":0},"haven") and fixture.save_flight({"dock":"haven","pos":[0,0,0],"yaw":0,"pitch":0}))
	if failed: return finish()
	viewport=SubViewport.new();viewport.size=Vector2i(1024,720)
	viewport.own_world_3d=true;viewport.render_target_update_mode=SubViewport.UPDATE_ALWAYS
	viewport.msaa_3d=Viewport.MSAA_2X;root.add_child(viewport)
	await new_game();key(KEY_V);await frames()
	await cockpit_controls();await services("task")
	click(game.mission_ui.order_buttons.medical);await frames()
	check("medical offer gives damage and optional repair floor",game.mission_ui.body.text.contains("380–830") and game.mission_ui.body.text.contains("最低 260"))
	check("order choices compare remaining trade space",game.mission_ui.order_buttons.medical.text.contains("余舱 20U") and game.mission_ui.order_buttons.bulk.text.contains("余舱 4U"))
	check_buttons(game.mission_ui.panel)
	await shot("01-order-risk-720")
	click(game.mission_ui.tab_buttons.market);await frames()
	var c=game.mission_ui.commerce
	check("market compares all four fresh cargo margins",c.summary.text.contains("净水 +52") and c.summary.text.contains("食品 +75") and c.summary.text.contains("药品 +90") and c.summary.text.contains("矿料 -95"))
	await shot("02a-market-overview-720")
	click(c.rows.medicine);c.quantity.value=4;await frames();click(c.buy_button);await frames()
	check("medicine quote states break even quality",c.preview.text.contains("66.7%") and c.preview.text.contains("未计维修"))
	check("trade commit button remains outside scroll and inside screen",Rect2(Vector2.ZERO,Vector2(viewport.size)).encloses(c.confirm_button.get_global_rect()))
	await shot("02-market-comparison-720")
	click(c.confirm_button);await frames()
	check("comparison does not alter trade price",game.mission.data.credits==910 and game.mission.data.economy.hold.medicine.units==4)
	await close_station()
	# Pure presentation scenarios use copies, not live flight or saved progress.
	var d: Dictionary=game.mission.data.duplicate(true)
	d.flight.dock="";d.voyage.event="pump";d.voyage.plan="pump";d.voyage.temperature=4.0
	var before:=JSON.stringify(d)
	var cold=game.mission.Cold
	check("cold advice quantifies current thermal margin and cost",cold.decision(d).contains("23 秒") and cold.decision(d).contains("90 秒") and cold.decision(d).contains("立即扣款"))
	check("cold advice never mutates state",JSON.stringify(d)==before)
	d.credits=10
	check("cash poor captain sees unavailable pump rather than an offer",cold.decision(d).contains("余额 10") and cold.decision(d).contains("不足 120") and not cold.decision(d).contains("立即扣款"))
	var panel_fixture=Mission.new(save_path+".panel-only")
	panel_fixture.data=d.duplicate(true)
	check("diagnosis confirms already reported pump fault",panel_fixture.panel("engineering").body.contains("确认隔离与维修条件"))
	panel_fixture.data.voyage.step=2;panel_fixture.data.spare=true
	var poor_button: Dictionary=panel_fixture.panel("pump").actions[0]
	check("cash poor pump terminal matches authoritative action guard",poor_button.text.contains("余额 10") and not poor_button.enabled and not panel_fixture.allowed("replace"))
	panel_fixture.data.credits=910
	check("free pump terminal states immediate payment",panel_fixture.panel("pump").actions[0].text.contains("立即支付 120"))
	panel_fixture.data.stage="rendezvous"
	check("contract pump terminal defers payment to delivery",panel_fixture.panel("pump").actions[0].text.contains("交付时扣 120"))
	d.credits=910
	d.voyage.backup_on=true
	check("active backup advice replaces passive heat estimate",cold.decision(d).contains("保冷运行") and not cold.decision(d).contains("23 秒"))
	d.voyage.backup_on=false;d.voyage.backup_left=0;d.voyage.event="fan"
	check("exhausted battery and free fan repair distinct",cold.decision(d).contains("已耗尽") and cold.decision(d).contains("风机复位 0 CR"))
	d.voyage.event="pump";d.voyage.parts=120
	check("paid pump is not presented as another fee",cold.decision(d).contains("复测不再收费"))
	d.voyage.resolved=true;d.voyage.temperature=10
	check("residual heat advice does not demand another repair",cold.decision(d).contains("无需再换件"))
	check("quiet leg after event remains protected",cold.choose_plan(4,"pump")=="none")
	# Damaged medicine sale is valid: reject the review's conditional-expression misread.
	d=game.mission.data.duplicate(true);d.economy.hold.medicine.quality=50.0
	var q: Dictionary=game.mission.Economy.quote(d,"medicine",2,false)
	check("damaged medicine quote uses quality and actual basis",q.total==145 and q.cost==360 and q.profit==-215)
	game.mission.Economy.apply_trade(d,q)
	check("damaged medicine ledger validates without rule changes",game.mission.Economy.valid(d))
	click(game.flight_ui.launch);await frames()
	game.mission.data.voyage.plan="pump";game.mission.data.voyage.trigger_at=1.0
	for i in 100:
		await physics_frame
		if game.mission.data.voyage.event=="pump": break
	await cockpit_controls();await frames()
	check("fault decisions visible only in expanded controls",game.flight_ui.care_advice.is_visible_in_tree() and game.flight_ui.care_advice.text.contains("不强制停车"))
	check("expanded fault drawer fits720",Rect2(Vector2.ZERO,Vector2(viewport.size)).encloses(game.flight_ui.drawer.get_global_rect()))
	await shot("03-fault-decisions-720")
	click(game.flight_ui.toggle);await frames()
	check("folded flight retains only compact warning",not game.flight_ui.care_advice.is_visible_in_tree() and game.flight_ui.alert.is_visible_in_tree() and game.flight_ui.panel.size.y<=150)
	finish()
