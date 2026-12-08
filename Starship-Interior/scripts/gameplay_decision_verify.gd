extends RefCounted
## Integration target: headless_smoke_verify.gd, after new_game().
## Not a standalone entry; no native input, rendering, disk writes or trade commits.
const E=preload("res://src/economy.gd")

class PreviewMission extends "res://src/mission.gd":
	var write_attempts:=0
	func persist(_next: Dictionary) -> bool:
		write_attempts+=1
		return false

func fully_visible(control: Control, bounds: Rect2) -> bool:
	var rect:=control.get_global_rect()
	if not control.is_visible_in_tree() or not bounds.encloses(rect):return false
	var parent:=control.get_parent()
	while parent!=null:
		if parent is Control and parent.clip_contents and not parent.get_global_rect().encloses(rect):return false
		parent=parent.get_parent()
	return true

func preview_layout(t: SceneTree, buying: bool, dimensions: Vector2i) -> void:
	var ui=t.game.mission_ui
	var market=ui.commerce
	var mission=t.game.mission
	t.viewport.size=dimensions
	ui.view_mode="market";market.selected="medicine"
	market.quantity.value=2 if buying else 1
	market.invalidate();ui.refresh()
	await t.frames(6)
	var button: Button=market.buy_button if buying else market.sell_button
	await market.reveal(button);await t.frames(3)
	var before: Dictionary=mission.data.duplicate(true)
	var disk_before: String=mission.disk_token()
	t.click(button) # Real engine-local GUI event, followed by make_quote's deferred reveal.
	await t.frames(8)
	var label: String=("medical buy " if buying else "medical partial sale ")+str(dimensions)
	t.check("decision / preview click "+label,market.quote_data.get("ok",false) and market.quote_data.get("buying")==buying)
	t.check("decision / preview stays concise "+label,market.preview.text.split("\n").size()<=7,market.preview.text)
	var bounds:=Rect2(Vector2.ZERO,Vector2(dimensions))
	t.check("decision / entire preview revealed without clipping "+label,fully_visible(market.preview,bounds),str(market.preview.get_global_rect())+" scroll="+str(market.get_global_rect()))
	var confirm: Button=market.confirm_button
	t.check("decision / fixed confirm is visible outside scroll "+label,confirm.get_parent()!=market.layout and fully_visible(confirm,bounds) and ui.panel.get_global_rect().encloses(confirm.get_global_rect()) and not confirm.disabled)
	var motion:=InputEventMouseMotion.new()
	motion.position=confirm.get_global_rect().get_center();motion.global_position=motion.position
	t.viewport.push_input(motion);await t.frames(2)
	t.check("decision / confirm hit target "+label,t.viewport.gui_get_hovered_control()==confirm)
	confirm.grab_focus()
	t.check("decision / confirm keyboard focus "+label,t.viewport.gui_get_focus_owner()==confirm)
	t.check("decision / preview changes neither memory nor disk "+label,mission.data==before and mission.write_attempts==0 and mission.disk_token()==disk_before)

func run(t: SceneTree) -> void:
	if DisplayServer.get_name()!="headless" or not "--logic-only" in OS.get_cmdline_user_args():
		t.check("decision / requires approved headless harness",false)
		return
	var ui=t.game.mission_ui
	var market=ui.commerce
	var saved_mission=t.game.mission
	if not saved_mission.path.begins_with("res://artifacts/"):
		t.check("decision / requires isolated save path",false)
		return
	var original_disk: String=saved_mission.disk_token()
	var probe_path: String=saved_mission.path+".decision-preview-unused"
	if FileAccess.file_exists(probe_path) or FileAccess.file_exists(probe_path+".bak"):
		t.check("decision / requires fresh preview probe path",false)
		return
	var mission:=PreviewMission.new(probe_path)
	t.game.mission=mission
	var saved_station: String=ui.station
	var saved_view: String=ui.view_mode
	var saved_selected: String=market.selected
	var saved_quote: Dictionary=market.quote_data
	var saved_quantity: float=market.quantity.value
	var saved_mode: String=market.mode
	var saved_remote: bool=ui.remote_dock
	var saved_visible: bool=ui.panel.visible
	var saved_size: Vector2i=t.viewport.size
	var saved_focus: Control=t.viewport.gui_get_focus_owner()
	var saved_scroll: int=market.scroll_vertical
	# Synthetic state exists only in memory and remains docked during layout checks.
	mission.data=mission.initial()
	var d: Dictionary=mission.data
	d.credits=10000
	ui.station="contracts";ui.view_mode="task";ui.remote_dock=false
	ui.panel.show()
	ui.refresh()
	t.check("decision / ordinary and event destinations differ",ui.order_buttons.relief.text.contains("远望站") and ui.order_buttons.greenhouse.text.contains("麦穗站"))
	t.check("decision / order cap exposes conditional fees",ui.order_buttons.medical.text.contains("净收入上限 830 CR") and ui.body.text.contains("换泵另扣 120") and ui.body.text.contains("服务费 70"))
	d.destination="meadow";ui.refresh()
	t.check("decision / normal order follows chosen route",ui.order_buttons.bulk.text.contains("麦穗站"))
	d.economy.hold.food={"units":4,"cost":200};ui.refresh()
	t.check("decision / exact fit counts own cargo",ui.order_buttons.bulk.text.contains("接单后余舱 0 U"))
	d.economy.hold.food.units=5;ui.refresh()
	t.check("decision / one unit short prevents acceptance",ui.order_buttons.bulk.text.contains("接单还缺 1 U"))
	d.order_key="bulk";ui.refresh()
	t.check("decision / authority still disables oversized acceptance",ui.action_buttons.accept.disabled)
	d.economy.ledger.append({"kind":"upgrade","key":"hold","level":1,"delta":-900,"port":"haven"});ui.refresh()
	t.check("decision / upgraded capacity is reflected",ui.order_buttons.bulk.text.contains("接单后余舱 3 U") and not ui.action_buttons.accept.disabled)
	d.order_key="medical";ui.refresh()
	t.check("decision / cold risk stays visible with detailed tooltip",ui.body.text.contains("2–8°C") and ui.body.text.contains("超温扣报酬") and ui.body.tooltip_text.contains("已损品质不可恢复") and ui.body.text.split("\n").size()<=4)
	for dimensions in [Vector2i(1280,800),Vector2i(1440,900)]:
		t.viewport.size=dimensions;await t.frames(6)
		var bounds:=Rect2(Vector2.ZERO,Vector2(dimensions))
		var fits: bool=bounds.encloses(ui.panel.get_global_rect())
		for button in ui.order_buttons.values():
			if button.is_visible_in_tree():fits=fits and bounds.encloses(button.get_global_rect())
		t.check("decision / comparison and accept fit "+str(dimensions),fits and bounds.encloses(ui.action_buttons.accept.get_global_rect()))
	d.stage="loading"
	ui.view_mode="market";market.selected="food";market.invalidate();ui.refresh()
	t.check("decision / active contract reserves all cargo slots",market.summary.text.contains("委托 4 U") and market.summary.text.contains("余舱 19 / 28 U"))
	var unchanged: Dictionary=d.duplicate(true)
	market.quote_data=E.quote(d,"food",2,true);market.refresh()
	t.check("decision / buy distinguishes forecast and omitted costs in five lines",market.preview.text.contains("麦穗站 · 预计差价") and market.preview.text.contains("收益随行情变化") and market.preview.text.contains("未扣货损与维修") and market.preview.text.split("\n").size()<=5)
	t.check("decision / forecast reads without mutation",d==unchanged)
	market.quote_data=E.quote(d,"food",1,false);market.refresh()
	t.check("decision / ordinary sale fits five lines",market.preview.text.contains("启明港 · 成交后利润") and market.preview.text.split("\n").size()<=5)
	d.credits=0;market.quote_data=E.quote(d,"food",2,true);market.refresh()
	t.check("decision / unaffordable quote cannot confirm",market.confirm_button.disabled and market.preview.text.contains("余额不足"))
	d.credits=10000
	d.economy.hold.medicine={"units":3,"cost":600,"quality":40.0}
	market.selected="medicine";market.invalidate();market.refresh()
	t.check("decision / held quality and unit reference are explicit",market.preview.text.contains("40.0%") and market.preview.text.contains("整批价格请先预览") and market.preview.text.contains("2–8°C"))
	market.quote_data=E.quote(d,"medicine",2,true);market.refresh()
	t.check("decision / mixed medicine and break-even are conditional",market.preview.text.contains("超温或混装会折价") and market.preview.tooltip_text.contains("仅覆盖本批购货成本") and market.preview.text.contains("换泵另计 120"))
	var sale:=E.quote(d,"medicine",1,false)
	market.quote_data=sale;market.refresh()
	t.check("decision / partial sale shows allocated cost and uncommitted profit",sale.ok and sale.cost==200 and market.preview.tooltip_text.contains("购货成本 200 CR") and market.preview.text.contains("成交后利润") and market.preview.tooltip_text.contains("确认成交后入账"))
	for dimensions in [Vector2i(1280,800),Vector2i(1440,900)]:
		await preview_layout(t,true,dimensions)
		await preview_layout(t,false,dimensions)
	market.quote_data=E.quote(d,"medicine",4,false);market.refresh()
	t.check("decision / cannot sell more than self-owned cargo",market.confirm_button.disabled and market.preview.text.contains("自营货物不足"))
	d.flight.dock="";market.invalidate();market.refresh()
	t.check("decision / underway reference remains read-only",market.buy_button.disabled and market.sell_button.disabled and market.confirm_button.disabled and market.summary.text.contains("只读行情"))
	d.flight.dock="haven";ui.view_mode="ledger";ui.refresh()
	t.check("decision / ledger separates realized and held value",market.ledger.text.contains("已实现") and market.ledger.text.contains("尚未兑现"))
	d.stage="settled";d.voyage.quality=40;d.voyage.parts=120
	ui.view_mode="task";ui.refresh()
	var bill:=E.invoice(d)
	t.check("decision / actual receipt includes damage and used parts",bill.net==440 and ui.receipt.get_child(5).text=="−120" and ui.receipt.get_child(7).text=="−270" and ui.receipt.get_child(9).text.contains("440"))
	t.check("decision / no preview persistence attempts",mission.write_attempts==0 and not FileAccess.file_exists(probe_path) and saved_mission.disk_token()==original_disk)
	t.game.mission=saved_mission
	ui.station=saved_station;ui.view_mode=saved_view;ui.remote_dock=saved_remote
	market.selected=saved_selected;market.quantity.value=saved_quantity
	market.quote_data=saved_quote;market.mode=saved_mode
	t.viewport.size=saved_size
	ui.refresh();ui.panel.visible=saved_visible
	market.scroll_vertical=saved_scroll
	if is_instance_valid(saved_focus):saved_focus.grab_focus()
