extends "res://scripts/typography_verify.gd"
const Mission=preload("res://src/mission.gd")
const E=preload("res://src/economy.gd")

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
		check("fixture earns upgrade capital",fixture.select_order("bulk").ok and fixture.act("accept").ok and fixture.act("load").ok and fixture.save_flight({"dock":"","pos":[0,0,0],"yaw":0,"pitch":0}) and fixture.save_flight({"dock":fixture.data.destination,"pos":[0,0,-6000 if fixture.data.destination=="relay" else 0],"yaw":0,"pitch":0}) and fixture.act("deliver").ok)
	if failed: return finish()
	viewport=SubViewport.new();viewport.size=Vector2i(1024,720);viewport.own_world_3d=true
	viewport.render_target_update_mode=SubViewport.UPDATE_ALWAYS;viewport.msaa_3d=Viewport.MSAA_2X;root.add_child(viewport)
	await new_game();key(KEY_V);await frames();await services("task")
	click(game.mission_ui.tab_buttons.upgrades);await frames()
	var u=game.mission_ui.upgrades
	check("upgrade tab directly accessible after settlement",u.visible and not u.cards.hold.button.disabled)
	check("upgrade page fits 720",Rect2(Vector2.ZERO,Vector2(viewport.size)).encloses(game.mission_ui.panel.get_global_rect()))
	check_buttons(game.mission_ui.panel);await shot("01-upgrades-720")
	for item in [["hold",1],["hold",2],["insulation",1],["insulation",2],["reliability",1],["reliability",2]]:
		u.ensure_control_visible(u.cards[item[0]].button);await frames()
		click(u.cards[item[0]].button);await frames(10)
		check("upgrade preview visible before commitment "+str(item),u.quote_data.get("ok",false) and Rect2(Vector2.ZERO,Vector2(viewport.size)).encloses(u.preview.get_global_rect()) and not u.is_ancestor_of(u.preview))
		check("confirmation names selected upgrade",u.confirm_button.text.contains(E.UPGRADES[item[0]].name) and u.confirm_button.text.contains("Mk.%d" % item[1]))
		check("confirm outside scrolling region",not u.is_ancestor_of(u.confirm_button) and Rect2(Vector2.ZERO,Vector2(viewport.size)).encloses(u.confirm_button.get_global_rect()))
		var credits: int=game.mission.data.credits
		var price: int=u.quote_data.get("price",0)
		if item==["hold",1]: await shot("02-preview-720")
		click(u.confirm_button);await frames()
		check("upgrade click pays and persists "+str(item),game.mission.data.credits==credits-price and E.level(game.mission.data.economy,item[0])==item[1] and not Mission.new(save_path).read_only)
		if item==["hold",1]: check("installed feedback shows current not next capacity",u.preview.text.contains("当前 28U") and not u.preview.text.contains("32"))
	check("max grades show concrete baseline benefit",u.cards.hold.effect.text.contains("多 8") and u.cards.insulation.effect.text.contains("50 秒") and u.cards.reliability.effect.text.contains("10%"))
	check("fully upgraded completion explicit",u.confirm_button.text=="全部改装已满级" and u.preview.text.contains("全套 Mk.2"))
	u.scroll_vertical=0;await frames();await shot("03-installed-720")
	viewport.size=Vector2i(1920,1080);await frames(10);check_buttons(game.mission_ui.panel)
	check("all three cards visible at 1080",u.get_global_rect().encloses(u.cards.reliability.panel.get_global_rect()))
	await shot("04-installed-1080")
	viewport.size=Vector2i(1024,720);await frames(10)
	click(game.mission_ui.tab_buttons.ledger);await frames()
	check("capital investment separated in ledger",game.mission_ui.commerce.ledger.text.contains("改装投入 7200") and game.mission_ui.commerce.ledger.text.contains("运输净收入 11410"))
	await shot("05-investment-ledger")
	click(game.mission_ui.tab_buttons.market);await frames()
	check("market exposes upgraded capacity",game.mission_ui.commerce.quantity.max_value==32 and game.mission_ui.commerce.summary.text.contains("/ 32"))
	await trade("ore",32,true)
	await close_station();await cockpit_controls();await frames()
	check("helm uses real 32U capacity",game.flight_ui.cargo.text=="32 / 32 货位")
	await shot("06-full-hold-720")
	click(game.flight_ui.launch);await frames()
	check("upgraded ship retains one click autopilot",game.flight.cruise and game.flight.dock.is_empty())
	for i in 4000:
		await physics_frame
		if not game.flight.dock.is_empty(): break
	check("32U ship automatically arrives",game.flight.dock=="haven" and game.flight.speed<.01)
	await cockpit_controls();await services("market")
	var q:=E.quote(game.mission.data,"ore",32,false)
	var initial_cash: int=game.mission.data.credits
	await trade("ore",32,false)
	check("expanded shipment realizes quoted profit",game.mission.data.credits==initial_cash+int(q.total) and game.mission.data.economy.hold.ore.units==0 and q.profit>0)
	click(game.mission_ui.tab_buttons.ledger);await frames();await shot("07-expanded-shipment-profit")
	await close_station();await new_game();key(KEY_V);await frames()
	check("reload retains upgrades and realized cash",E.capacity(game.mission.data.economy)==32 and game.mission.data.credits==initial_cash+int(q.total))
	finish()
