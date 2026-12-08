extends "res://scripts/typography_verify.gd"
const Mission=preload("res://src/mission.gd")

func run() -> void:
	var save_path:=""
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--mission-save=") and arg.contains("artifacts/"): save_path=arg.trim_prefix("--mission-save=")
		if arg.begins_with("--capture-output="): output_dir=arg.trim_prefix("--capture-output=")
	if save_path.is_empty() or output_dir.is_empty() or FileAccess.file_exists(save_path): quit(2);return
	output_dir=ProjectSettings.globalize_path(output_dir);DirAccess.make_dir_recursive_absolute(output_dir)
	var fixture=Mission.new(save_path)
	check("fixture earns real capital",fixture.select_order("bulk").ok and fixture.act("accept").ok and fixture.act("load").ok and fixture.save_flight({"dock":"","pos":[0,0,0],"yaw":0,"pitch":0}) and fixture.save_flight({"dock":"relay","pos":[0,0,-6000],"yaw":0,"pitch":0}) and fixture.act("deliver").ok)
	check("fixture returns to home market",fixture.depart_free({"dock":"","pos":[0,0,-6000],"yaw":0,"pitch":0},"haven") and fixture.save_flight({"dock":"haven","pos":[0,0,0],"yaw":0,"pitch":0}))
	if failed: return finish()
	viewport=SubViewport.new();viewport.size=Vector2i(1024,720);viewport.own_world_3d=true
	viewport.render_target_update_mode=SubViewport.UPDATE_ALWAYS;viewport.msaa_3d=Viewport.MSAA_2X;root.add_child(viewport)
	await new_game();key(KEY_V);await frames();await services("task")
	click(game.mission_ui.order_buttons.medical);await frames()
	check("contracts retain fixed reward despite demand",game.mission_ui.body.text.contains("380–830") and game.mission.panel("contracts").actions[0].text.contains("830"))
	await shot("01-orders-720")
	click(game.mission_ui.tab_buttons.market);await frames()
	var c=game.mission_ui.commerce
	check("market shows current and next destination demand",c.summary.text.contains("第 3 轮") and c.summary.text.contains("下轮远望站需求：矿料"))
	check("market prices reflect supply and show availability",c.cells.water[1].text=="%d / %d" % [fixture.Economy.unit_price(game.mission.data.economy,"haven","water",true),fixture.Economy.unit_price(game.mission.data.economy,"haven","water",false)] and c.cells.water[2].text.contains("平稳"))
	check("market update rule replaces fixed market claim",c.preview.text.contains("跨站到达更新") and not c.preview.text.contains("固定报价"))
	await shot("02-market-720")
	click(c.rows.medicine);c.quantity.value=4;await frames();click(c.buy_button);await frames()
	var quoted: Dictionary=c.quote_data.duplicate(true)
	check("medicine quote exposes batch price and market risk",quoted.ok and c.preview.text.contains("本批均价") and c.preview.text.contains("已计下轮供需") and c.preview.text.contains("保本品质"))
	check("quote uses next demand rather than expiring medical premium",quoted.total==756 and quoted.profit==291 and c.preview.text.contains("72.4%"))
	check("confirmation visible outside scrolling content",Rect2(Vector2.ZERO,Vector2(viewport.size)).encloses(c.confirm_button.get_global_rect()) and not c.is_ancestor_of(c.confirm_button))
	check("entire price risk and balance preview visible before confirmation",c.get_global_rect().encloses(c.preview.get_global_rect()))
	check_buttons(game.mission_ui.panel)
	await shot("03-medicine-quote-720")
	var price_before: int=fixture.Economy.unit_price(game.mission.data.economy,"haven","medicine",true)
	click(c.confirm_button);await frames()
	check("confirmed dynamic transaction persists",game.mission.data.credits==1630-int(quoted.total) and not Mission.new(save_path).read_only and c.quote_data.is_empty())
	check("purchase raises displayed next price",fixture.Economy.unit_price(game.mission.data.economy,"haven","medicine",true)>price_before)
	c.scroll_vertical=0;await frames();await shot("04-market-after-purchase-720")
	viewport.size=Vector2i(1920,1080);await frames(10);check_buttons(game.mission_ui.panel);await shot("05-market-1080")
	viewport.size=Vector2i(1024,720);await frames(10)
	click(game.mission_ui.tab_buttons.ledger);await frames()
	check("ledger handles noncash market events",c.ledger.text.contains("行情第") and c.ledger.text.contains("无资金变动") and c.ledger.text.contains("动态行情启用"))
	await shot("06-ledger-720");await close_station()
	await cockpit_controls();click(game.flight_ui.launch);await frames()
	game.mission.data.voyage.plan="pump";game.mission.data.voyage.trigger_at=1.0
	for i in 100:
		await physics_frame
		if game.mission.data.voyage.event=="pump": break
	await cockpit_controls();await frames()
	check("cold risk and market uncertainty coexist",game.flight_ui.care_advice.text.contains("换泵 120") and game.flight_ui.route_info.text.contains("已计到站供需变化"))
	check("expanded trade and fault info fits small screen",Rect2(Vector2.ZERO,Vector2(viewport.size)).encloses(game.flight_ui.drawer.get_global_rect()))
	await shot("07-fault-options-720")
	finish()


