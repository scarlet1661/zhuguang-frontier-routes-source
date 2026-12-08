extends RefCounted
## GAME-002: run only from the approved headless smoke after new_game().
## Engine-local UI events; all installations use fresh synthetic artifact saves.
const E=preload("res://src/economy.gd")
const M=preload("res://src/mission.gd")
const Visibility=preload("res://scripts/gameplay_decision_verify.gd")

class RecordedMission extends "res://src/mission.gd":
	var write_attempts:=0
	var allow_writes:=false
	func persist(next: Dictionary) -> bool:
		write_attempts+=1
		return super.persist(next) if allow_writes else false

var t: SceneTree

func check(title: String, ok: bool, detail: String="") -> void:
	t.check("upgrade / "+title,ok,detail)

func visible(control: Control) -> bool:
	return Visibility.new().fully_visible(control,Rect2(Vector2.ZERO,Vector2(t.viewport.size)))

func reveal(button: Button) -> void:
	t.game.mission_ui.upgrades.ensure_control_visible(button)
	await t.frames(4)

func verify_choice(key: String, grade: int) -> void:
	var g=t.game
	var ui=g.mission_ui
	var u=ui.upgrades
	var m=g.mission
	var label: String="%s Mk.%d at %s" % [key,grade,str(t.viewport.size)]
	var quote:=E.upgrade_quote(m.data,key)
	var before: Dictionary=m.data.duplicate(true)
	var token: String=m.disk_token()
	var writes: int=m.write_attempts
	await reveal(u.cards[key].button)
	t.click(u.cards[key].button)
	await t.frames(8) # Only the production reveal_card handler scrolls after selection.
	check("real card selection "+label,quote.ok and u.quote_data==quote and u.cards[key].button.text.contains("已选"))
	check("quote amount and balance "+label,u.preview.text.contains(E.UPGRADES[key].name) and u.preview.text.contains("支出 %s CR" % g.hud.number(int(quote.price))) and u.preview.text.contains("余额 %s CR" % g.hud.number(int(before.credits)-int(quote.price))))
	check("selected card quote and confirm visible together "+label,visible(u.cards[key].panel) and visible(u.preview) and visible(u.confirm_button) and visible(ui.panel),"card="+str(u.cards[key].panel.get_global_rect())+" preview="+str(u.preview.get_global_rect())+" confirm="+str(u.confirm_button.get_global_rect()))
	check("quote and confirmation stay outside scrolling cards "+label,u.preview.get_parent()!=u.layout and u.confirm_button.get_parent()!=u.layout)
	var motion:=InputEventMouseMotion.new()
	motion.position=u.confirm_button.get_global_rect().get_center();motion.global_position=motion.position
	t.viewport.push_input(motion);await t.frames(2)
	check("confirmation receives pointer "+label,t.viewport.gui_get_hovered_control()==u.confirm_button and not u.confirm_button.disabled)
	check("preview neither changes data nor attempts persistence "+label,m.data==before and m.disk_token()==token and m.write_attempts==writes)
	# Enable the real persistence method only for the authorized synthetic installation.
	m.allow_writes=true
	t.click(u.confirm_button)
	await t.frames(8)
	m.allow_writes=false
	check("installation deducts exactly one quoted price "+label,E.level(m.data.economy,key)==grade and m.data.credits==before.credits-quote.price and m.data.economy.ledger.size()==before.economy.ledger.size()+1 and m.write_attempts==writes+1,ui.feedback.text)
	var loaded:=M.new(m.path)
	check("installed result persists and reloads "+label,not loaded.read_only and loaded.valid(loaded.data) and loaded.data.credits==m.data.credits and E.level(loaded.data.economy,key)==grade)
	var all_max: bool=E.level(m.data.economy,"hold")==2 and E.level(m.data.economy,"insulation")==2 and E.level(m.data.economy,"reliability")==2
	var feedback_ok: bool=u.preview.text.contains("全套 Mk.2 已装备") if all_max else u.preview.text.contains("%s Mk.%d 已安装" % [E.UPGRADES[key].name,grade])
	var benefit: String={"hold":"货位","insulation":"缓冲","reliability":"故障率"}[key]
	if all_max and key=="insulation":benefit="保温"
	check("saved benefit feedback visible without extra scrolling "+label,feedback_ok and u.preview.text.contains(benefit) and u.preview.text.contains("已保存") and visible(u.preview) and visible(ui.feedback),u.preview.text)
	check("confirmation resets after installation "+label,u.confirm_button.disabled and u.quote_data.is_empty())
	var installed: Dictionary=m.data.duplicate(true)
	token=m.disk_token();writes=m.write_attempts
	t.click(u.confirm_button);await t.frames(3)
	check("second click cannot charge again "+label,m.data==installed and m.disk_token()==token and m.write_attempts==writes)

func verify_blocked(reason: String) -> void:
	var ui=t.game.mission_ui
	var u=ui.upgrades
	var m=t.game.mission
	u.invalidate();ui.refresh();await t.frames(6)
	var before: Dictionary=m.data.duplicate(true)
	var token: String=m.disk_token()
	var writes: int=m.write_attempts
	for key in E.UPGRADES:
		var button: Button=u.cards[key].button
		await reveal(button)
		check("disabled card explains "+reason+" / "+key,button.disabled and (button.tooltip_text.contains(reason) or button.text.contains(reason)),button.tooltip_text)
		t.click(button);await t.frames(2)
	check("disabled confirmation remains visible / "+reason,u.confirm_button.disabled and visible(u.confirm_button) and visible(u.preview))
	check("blocked clicks neither spend nor save / "+reason,m.data==before and m.disk_token()==token and m.write_attempts==writes)

func run(harness: SceneTree) -> void:
	t=harness
	if DisplayServer.get_name()!="headless" or not "--logic-only" in OS.get_cmdline_user_args():
		check("requires approved headless harness",false);return
	var g=t.game
	var original=g.mission
	if not original.path.begins_with("res://artifacts/") or g.flight.dock!="haven":
		check("requires isolated new-game haven fixture",false);return
	var paths: Array[String]=[]
	for width in [1280,1440]:
		var path: String=original.path+".upgrade-%d.json" % width
		if FileAccess.file_exists(path) or FileAccess.file_exists(path+".bak"):
			check("requires fresh installation path",false,path);return
		paths.append(path)
	var original_token: String=original.disk_token()
	var ui=g.mission_ui
	var u=ui.upgrades
	var saved: Dictionary={"station":ui.station,"view":ui.view_mode,"remote":ui.remote_dock,"visible":ui.panel.visible,"quote":u.quote_data,"installed":u.last_installed,"scroll":u.scroll_vertical,"size":t.viewport.size,"position":g.player.position,"active":g.player.active,"feedback":ui.feedback.text,"feedback_color":ui.feedback.get_theme_color("font_color"),"message":g.message,"message_time":g.message_time}
	var saved_focus: Control=t.viewport.gui_get_focus_owner()
	g.player.position=g.mission_props.STATIONS.contracts.point;g.player.active=false
	for i in 2:
		var m:=RecordedMission.new(paths[i])
		var d: Dictionary=m.initial()
		d.credits=10100
		for n in 10:d.paid.append("SYN-UPGRADE-%02d" % n)
		d.economy=E.initial(10100,d.paid)
		d.flight=g.flight.snapshot()
		m.data=d;m.allow_writes=true
		check("synthetic campaign saves and validates "+str(i),m.valid(d) and m.persist(d))
		m.allow_writes=false;g.mission=m
		t.viewport.size=Vector2i(1280,800) if i==0 else Vector2i(1440,900)
		ui.station="contracts";ui.remote_dock=false;ui.view_mode="task";ui.panel.show();u.invalidate();ui.refresh()
		await t.frames(6)
		t.click(ui.tab_buttons.upgrades);await t.frames(6)
		check("real tab opens upgrades "+str(t.viewport.size),ui.view_mode=="upgrades" and u.is_visible_in_tree() and visible(u.preview) and visible(u.confirm_button))
		for grade in [1,2]:
			for key in E.UPGRADES:await verify_choice(key,grade)
		await verify_blocked("已满级")
		# The remaining denial cases are temporary in-memory views; writes remain blocked.
		m.data=m.initial()
		await verify_blocked("还差")
		m.data.flight.dock=""
		await verify_blocked("停靠后")
		m.data.flight.dock="haven";m.data.stage="loading"
		await verify_blocked("当前委托结算后")
	check("original harness save unchanged",original.disk_token()==original_token)
	g.mission=original
	g.player.position=saved.position;g.player.active=saved.active
	ui.station=saved.station;ui.view_mode=saved.view;ui.remote_dock=saved.remote
	u.quote_data=saved.quote;u.last_installed=saved.installed
	t.viewport.size=saved.size
	ui.refresh();ui.panel.visible=saved.visible;u.scroll_vertical=saved.scroll
	ui.feedback.text=saved.feedback;ui.feedback.add_theme_color_override("font_color",saved.feedback_color)
	g.message=saved.message;g.message_time=saved.message_time
	if is_instance_valid(saved_focus):saved_focus.grab_focus()
