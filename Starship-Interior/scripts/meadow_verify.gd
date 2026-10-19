extends RefCounted
const M=preload("res://src/mission.gd")
const E=preload("res://src/economy.gd")
var t: SceneTree
var base: String

func check(title: String, ok: bool, detail: String="") -> void:
	t.check("frontier / "+title,ok,detail)

func envelope(path: String, d: Dictionary, version: int) -> void:
	var payload:=JSON.stringify(d)
	FileAccess.open(path,FileAccess.WRITE).store_string(JSON.stringify({"version":version,"payload":payload,"sha256":payload.sha256_text()}))

func arrive(m: RefCounted, port: String) -> bool:
	var p: Vector3=M.PORTS[port].point
	return m.save_flight({"dock":port,"pos":[p.x,p.y,p.z],"yaw":0,"pitch":0})

func depart(m: RefCounted, port: String) -> bool:
	return m.depart_free({"dock":"","pos":m.data.flight.pos,"yaw":0,"pitch":0},port)

func equivalent(a: Variant, b: Variant) -> bool:
	return JSON.parse_string(JSON.stringify(a))==JSON.parse_string(JSON.stringify(b))

func migrations() -> void:
	for version in range(1,8):
		var d:=M.new(base+"unused").initial()
		d.economy=E.initial(0,[],false)
		if version>=6:E.enable_market(d.economy,"haven")
		if version<4:
			d.erase("voyage");d.economy.hold.medicine.erase("quality")
		if version<3:d.erase("economy");d.erase("order_key")
		if version==1:
			for key in ["flight","destination","transport"]:d.erase(key)
		var path:=base+"v%d.json" % version
		envelope(path,d,version)
		var hash:=FileAccess.get_sha256(path)
		var m=M.new(path)
		check("read v%d without writing; preserve original envelope" % version,not m.read_only and FileAccess.get_sha256(path)==hash and m.data.economy.has("frontier"))
		check("v%d first write creates exact permanent backup and reloads" % version,m.persist(m.data) and FileAccess.get_sha256(path+".pre-frontier-v%d" % version)==hash and not M.new(path).read_only)
	# A nontrivial synthetic old campaign replaces the private player-file dependency.
	# Purchases and upgrades use the existing ledger schema; no APPDATA file is read.
	var synthetic:=M.new(base+"unused-synthetic").initial()
	synthetic.credits=5050;synthetic.paid=["BR-000","SYN-001","SYN-002","SYN-003","SYN-004"]
	synthetic.economy=E.initial(5050,synthetic.paid,false)
	E.enable_market(synthetic.economy,"haven")
	for purchase in [["water",4],["food",3],["medicine",2]]:
		E.apply_trade(synthetic,E.quote(synthetic,purchase[0],purchase[1],true))
	for upgrade in [["hold",900],["insulation",700]]:
		synthetic.credits-=upgrade[1]
		synthetic.economy.ledger.append({"kind":"upgrade","key":upgrade[0],"level":1,"delta":-upgrade[1],"port":"haven"})
	synthetic.economy.hold.medicine.quality=62.0;synthetic.voyage.prepared=true
	var source:=base+"synthetic-legacy-v7.json"
	envelope(source,synthetic,7)
	check("isolated synthetic v7 fixture is generated with cargo and upgrades",FileAccess.file_exists(source) and synthetic.credits>0 and synthetic.economy.ledger.size()==6 and E.valid(synthetic))
	if FileAccess.file_exists(source):
		var path:=base+"synthetic-copy.json"
		DirAccess.copy_absolute(ProjectSettings.globalize_path(source),ProjectSettings.globalize_path(path))
		var hash:=FileAccess.get_sha256(path)
		var before: Dictionary=JSON.parse_string(JSON.parse_string(FileAccess.get_file_as_string(path)).payload)
		var m=M.new(path)
		var preserved: bool=not m.read_only and FileAccess.get_sha256(path)==hash
		for key in ["credits","paid","receipt","flight","stage","destination","order_key"]:preserved=preserved and m.data[key]==before[key]
		for good in E.BASE_GOODS:preserved=preserved and m.data.economy.hold[good]==before.economy.hold[good]
		preserved=preserved and m.data.economy.ledger.slice(0,before.economy.ledger.size())==before.economy.ledger
		check("synthetic v7 preserves money, mixed cargo, quality, upgrades, contract and location",preserved)
		check("synthetic v7 migrates, backs up and reloads",m.persist(m.data) and FileAccess.get_sha256(path+".pre-frontier-v7")==hash and equivalent(M.new(path).data.economy,m.data.economy))
	var active:=M.new(base+"unused").initial()
	active.paid=["BR-000"];active.credits=1010
	active.economy=E.initial(1010,active.paid,false);E.enable_market(active.economy,"haven")
	E.apply_trade(active,E.quote(active,"food",2,true))
	active.credits-=700;active.economy.ledger.append({"kind":"upgrade","key":"insulation","level":1,"delta":-700,"port":"haven"})
	active.stage="rendezvous";active.loaded=3;active.secured=true;active.life=true;active.power=true
	active.flight.dock="";active.flight.pos=[0,0,-1500]
	envelope(base+"active-v7.json",active,7)
	var ongoing=M.new(base+"active-v7.json")
	check("in-flight v7 with trades and upgrade retains contract, money and cargo",not ongoing.read_only and ongoing.data.stage=="rendezvous" and ongoing.data.destination=="relay" and ongoing.data.loaded==3 and ongoing.data.credits==active.credits and ongoing.data.economy.hold.food.units==2 and E.level(ongoing.data.economy,"insulation")==1 and not ongoing.choose_destination("meadow").ok)
	var damaged:=base+"damaged.json"
	FileAccess.open(damaged,FileAccess.WRITE).store_string('{"version":"broken"}')
	DirAccess.copy_absolute(ProjectSettings.globalize_path(base+"active-v7.json"),ProjectSettings.globalize_path(damaged+".bak"))
	var recovered=M.new(damaged)
	check("malformed primary version restores backup and can save",not recovered.read_only and recovered.persist(recovered.data) and not M.new(damaged).read_only and FileAccess.get_sha256(damaged+".pre-frontier-v7")==FileAccess.get_sha256(base+"active-v7.json"))
	envelope(base+"future.json",M.new(base+"unused").initial(),9)
	var future_hash:=FileAccess.get_sha256(base+"future.json")
	var future=M.new(base+"future.json")
	check("future save protected without fallback overwrite",future.read_only and not future.persist(future.data) and FileAccess.get_sha256(base+"future.json")==future_hash)

func event_rules() -> void:
	var m=M.new(base+"trade.json")
	check("ordinary contract still funds first trade",m.act("accept").ok and m.act("load").ok and m.save_flight({"dock":"","pos":[0,0,0],"yaw":0,"pitch":0}) and arrive(m,"relay") and m.act("deliver").ok and m.data.credits==1130)
	var q:=E.quote(m.data,"parts",8,true)
	check("parts buy and capacity use real ledger",q.ok and m.trade(q).ok and E.valid(m.data))
	var after_buy: Dictionary=m.data.duplicate(true)
	check("duplicate/stale quote cannot buy twice",not m.trade(q).ok and m.data==after_buy)
	check("free voyage enters third station",depart(m,"meadow") and arrive(m,"meadow") and m.valid(m.data))
	var combined:=E.quote(m.data,"parts",8,false)
	var projected: Dictionary=m.data.duplicate(true)
	var first:=E.quote(projected,"parts",3,false);E.apply_trade(projected,first)
	var second:=E.quote(projected,"parts",5,false)
	check("batch and split event prices agree",combined.total==first.total+second.total)
	check("partial trade advances shared supply",m.trade(E.quote(m.data,"parts",3,false)).ok and m.data.economy.frontier.delivered==3 and m.data.economy.frontier.phase=="shortage")
	check("supplied parts are consumed, cannot be bought back",m.data.economy.stocks.meadow.parts==0 and not E.quote(m.data,"parts",1,true).ok)
	var excess: Dictionary=m.data.duplicate(true)
	excess.economy.hold.parts={"units":10,"cost":1000}
	var all_price:=E.quote(excess,"parts",10,false)
	var within:=E.quote(excess,"parts",5,false);E.apply_trade(excess,within)
	var over:=E.quote(excess,"parts",5,false)
	check("sale crossing remaining demand uses only five premium units",all_price.total==within.total+over.total and excess.economy.frontier.phase=="restoring" and over.total<within.total)
	var reloaded=M.new(m.path)
	check("partial supply survives reload",not reloaded.read_only and equivalent(reloaded.data.economy,m.data.economy))
	check("remaining supply starts restoration once",m.trade(E.quote(m.data,"parts",5,false)).ok and m.data.economy.frontier.phase=="restoring" and E.Greenhouse.remaining(m.data.economy)==0)
	var waiting: Dictionary=m.data.economy.duplicate(true)
	m.advance_voyage(600);arrive(m,"meadow");m.persist(m.data)
	check("waiting, saving and repeated docking do not advance restoration",waiting==m.data.economy)
	var forecast:=E.projected_market(m.data.economy,"haven")
	check("forecast does not mutate state",waiting==m.data.economy)
	check("next cross-port trip restores production",depart(m,"haven") and arrive(m,"haven") and m.data.economy.frontier.phase=="recovered" and m.data.economy.stocks.meadow.food>8)
	check("arrival forecast matches actual state",forecast.market==m.data.economy.market and forecast.stocks==m.data.economy.stocks and forecast.frontier==m.data.economy.frontier)
	check("no repeat subsidy offer after recovery",not m.select_order("greenhouse").ok)
	var corrupt: Dictionary=m.data.duplicate(true);corrupt.economy.frontier.player_units+=1
	check("ledger rejects tampered supply progress",not m.valid(corrupt))
	var disk_hash:=FileAccess.get_sha256(m.path)
	var state: Dictionary=m.data.duplicate(true)
	FileAccess.open(m.path+".blocking-file",FileAccess.WRITE).store_string("block directory creation")
	m.path+=".blocking-file/child.json";m.source_token=""
	check("failed write leaves money and event unchanged",not m.choose_destination("meadow").ok and m.data==state and FileAccess.get_sha256(base+"trade.json")==disk_hash)
	var e:=E.initial()
	for i in 6:E.advance_market(e,"relay" if i%2==0 else "haven")
	check("NPC supplies event after six normal arrivals if ignored",e.frontier.phase=="restoring" and e.frontier.player_units==0)
	E.advance_market(e,"relay")
	check("NPC restoration requires a following arrival",e.frontier.phase=="recovered")
	var booked=M.new(base+"booked.json")
	var unused=M.new(base+"unaccepted.json")
	check("free departure drops unaccepted event offer without booking",unused.select_order("greenhouse").ok and depart(unused,"meadow") and unused.data.order_key=="relief" and unused.data.economy.frontier.booked=="")
	check("unaccepted arrival offers normal return contract",arrive(unused,"meadow") and unused.allowed("accept") and unused.panel("contracts").body.contains("启明港"))
	check("event contract needs no capital and only one acceptance",booked.select_order("greenhouse").ok and booked.act("accept").ok and not booked.act("accept").ok and booked.data.credits==0)
	var sale: Dictionary=booked.data.duplicate(true)
	sale.flight.dock="meadow";sale.economy.hold.parts={"units":8,"cost":800}
	var booked_price:=E.quote(sale,"parts",8,false)
	var plain: Dictionary=sale.duplicate(true);plain.economy.frontier.phase="recovered";plain.economy.frontier.delivered=8
	check("booked contract reserves shortage premium",booked_price.total==E.quote(plain,"parts",8,false).total)
	E.apply_trade(sale,booked_price)
	check("ordinary parts sale cannot also fulfil a booked subsidy",sale.economy.frontier.delivered==0 and sale.economy.frontier.phase=="shortage")
	for i in 8:E.advance_market(booked.data.economy,"relay" if i%2==0 else "haven")
	check("NPC does not finish a booked delivery behind player",booked.data.economy.frontier.phase=="shortage")
	check("recorded booking can still be delivered and settled once",booked.act("load").ok and booked.save_flight({"dock":"","pos":[0,0,0],"yaw":0,"pitch":0}) and arrive(booked,"meadow") and booked.act("deliver").ok and not booked.act("deliver").ok and booked.data.credits==1030 and booked.data.economy.frontier.phase=="restoring")
	var rival=M.new(booked.path)
	var rival_state: Dictionary=rival.data.duplicate(true)
	check("concurrent old instance cannot overwrite event or credits",booked.choose_destination("haven").ok and not rival.choose_destination("relay").ok and equivalent(rival.data,rival_state))

func export_station(name: String) -> void:
	var node: Node3D=t.game.flight.world.get_node("meadow")
	var inverse:=node.global_transform.affine_inverse()
	var rows: Array=[]
	for mesh in node.find_children("*","MeshInstance3D",true,false):
		if not mesh.mesh:continue
		var pose: Transform3D=inverse*mesh.global_transform
		var color:=Color("687879")
		var mat: Material=mesh.material_override
		if mat is StandardMaterial3D:color=mat.albedo_color
		elif mat is ShaderMaterial:
			var tint=mat.get_shader_parameter("tint")
			if tint is Color:color=tint
		for si in mesh.mesh.get_surface_count():
			var arrays: Array=mesh.mesh.surface_get_arrays(si)
			var verts: PackedVector3Array=arrays[Mesh.ARRAY_VERTEX]
			var ids: PackedInt32Array=arrays[Mesh.ARRAY_INDEX] if arrays[Mesh.ARRAY_INDEX]!=null else PackedInt32Array()
			var count: int=verts.size() if ids.is_empty() else ids.size()
			for i in range(0,count,3):
				var pts: Array=[]
				for j in 3:
					var p: Vector3=pose*verts[i+j if ids.is_empty() else ids[i+j]]
					pts.append([p.x,p.y,p.z])
				rows.append([pts,[color.r,color.g,color.b],false])
	FileAccess.open(t.output_dir.path_join("meadow-"+name+".json"),FileAccess.WRITE).store_string(JSON.stringify(rows))

func ui_trade(buying: bool) -> void:
	var g=t.game
	await t.cockpit_controls();t.click(g.flight_ui.market);await t.frames()
	var c=g.mission_ui.commerce
	var qty: int=mini(3,int(g.mission.data.economy.stocks[g.flight.dock].food)) if buying else int(g.mission.data.economy.hold.food.units)
	t.click(c.rows.food);c.quantity.value=qty;await t.frames()
	await c.reveal(c.buy_button if buying else c.sell_button)
	await t.frames(3) # ScrollContainer positions settle after ensure_control_visible.
	var button: Button=c.buy_button if buying else c.sell_button
	t.click(button)
	await t.frames()
	var cost: int=c.quote_data.get("total",0)
	var before: int=g.mission.data.credits
	check("market preview follows selected destination",c.summary.text.contains(E.PORT_NAMES[E.destination(g.mission.data)]))
	t.click(c.confirm_button);await t.frames()
	check("actual market buttons "+("buy" if buying else "sell")+" food",cost>0 and g.mission.data.credits==before+(-cost if buying else cost) and g.mission.data.economy.hold.food.units==(qty if buying else 0),"quoted="+str(cost)+" before="+str(before)+" after="+str(g.mission.data.credits)+" food="+str(g.mission.data.economy.hold.food.units)+" feedback="+g.mission_ui.feedback.text)
	await t.close_station()

func fly(port: String, reload_once: bool=false) -> bool:
	var g=t.game
	g.flight.set_physics_process(false)
	g.flight.set_process(false)
	var restarted:=false
	for i in 2600:
		# Fast-forward both clocks together: departure now waits for real stair retraction.
		g.flight.update_berths(.1)
		g.flight._physics_process(.1)
		if reload_once and not restarted and g.flight.space_position.distance_to(M.PORTS[g.mission.data.economy.market.last_port].point)>600:
			check("mid-voyage checkpoint saves booked event",g.flight.checkpoint())
			await t.new_game();g=t.game
			check("accepted v8 event reloads underway without changing reward",g.mission.data.order_key=="greenhouse" and g.mission.data.stage=="rendezvous" and g.mission.data.flight.dock=="" and g.mission.data.economy.frontier.booked==g.mission.contract_id())
			t.key(KEY_V);await t.frames();await t.cockpit_controls();t.click(g.flight_ui.launch);await t.frames(1)
			g.flight.set_physics_process(false);g.flight.set_process(false);restarted=true
		if g.flight.dock==port:g.flight.set_process(true);return true
		if not g.flight.cruise and not g.flight.docking:
			check("autopilot not stopped by station envelope",false,g.message+" at "+str(g.flight.space_position));g.flight.set_process(true);return false
		if i%120==0:await t.frames(1)
	g.flight.set_process(true)
	return false

func playthrough() -> void:
	var g=t.game
	g.player.position=Vector3(0,0,-3.6)
	t.key(KEY_V);await t.frames()
	await t.cockpit_controls()
	check("third station has real dock and station geometry",g.flight.docks.has("meadow") and g.flight.world.has_node("meadow/MeadowStatus"))
	var farm: RefCounted=g.flight.world.get_node("meadow").get_meta("farm")
	check("third greenhouse begins dim",farm.glazing.size()==4 and farm.glazing[0].material_override==farm.dim)
	export_station("shortage")
	t.click(g.flight_ui.route_buttons.meadow);await t.frames()
	check("actual route button selects meadow",g.mission.data.destination=="meadow" and g.flight.target_id()=="meadow")
	t.click(g.flight_ui.orders);await t.frames()
	t.click(g.mission_ui.order_buttons.greenhouse);await t.frames()
	check("event card names correct destination",g.mission.order().name=="温室循环泵补给" and g.mission_ui.body.text.contains("麦穗站"))
	await t.close_station();await t.cockpit_controls();t.click(g.flight_ui.route_buttons.relay);await t.frames()
	check("changing an unaccepted event route visibly explains switch",g.mission.data.order_key=="relief" and g.message.contains("未接取的温室补给已切换"))
	t.click(g.flight_ui.orders);await t.frames();t.click(g.mission_ui.order_buttons.greenhouse);await t.frames()
	for size in [Vector2i(1280,800),Vector2i(1440,900)]:
		t.viewport.size=size;await t.frames(5)
		var bounds:=Rect2(Vector2.ZERO,Vector2(size))
		var visible:=true
		for b in g.mission_ui.order_buttons.values():
			if b.is_visible_in_tree():visible=visible and bounds.encloses(b.get_global_rect())
		visible=visible and bounds.encloses(g.mission_ui.action_buttons.accept.get_global_rect())
		check("order cards and accept button fit "+str(size),visible)
	await t.action("accept");await t.action("load");await t.close_station()
	await t.cockpit_controls();t.click(g.flight_ui.launch);await t.frames(1)
	var reached: bool=await fly("meadow",true)
	g=t.game;farm=g.flight.world.get_node("meadow").get_meta("farm")
	check("one launch click and saved continuation reach meadow",reached,g.message)
	await t.frames();await t.cockpit_controls();t.click(g.flight_ui.delivery);await t.frames()
	check("one delivery click settles and starts installation",g.mission.data.stage=="settled" and g.mission.data.credits==1030 and g.mission.data.economy.frontier.phase=="restoring")
	check("station sign follows real restoration state",farm.status.text.contains("正在安装") and farm.glazing[0].material_override==farm.dim)
	await ui_trade(true)
	for port in ["relay","haven","relay","meadow","haven"]:
		await t.cockpit_controls();t.click(g.flight_ui.route_buttons[port]);await t.frames()
		t.click(g.flight_ui.launch);await t.frames(1)
		check("automatic triangular route to "+port,await fly(port),g.message)
		await t.frames()
		if g.mission.data.economy.hold.food.units>0:await ui_trade(false)
	check("visible greenhouse relights after actual cross-port arrival",g.mission.data.economy.frontier.phase=="recovered" and farm.glazing[0].material_override==farm.lit and farm.status.text.contains("生产恢复"))
	export_station("recovered")
	check("final campaign validates and reloads",g.mission.valid(g.mission.data) and equivalent(M.new(g.mission.path).data,g.mission.data))
	# Restart a separate legacy-flight fixture at the isolated main test path.
	# The user's save is never used as the writable test path.
	var path: String=g.mission.path
	g.flight.set_physics_process(false)
	DirAccess.copy_absolute(ProjectSettings.globalize_path(base+"active-v7.json"),ProjectSettings.globalize_path(path))
	await t.new_game();g=t.game
	t.key(KEY_V);await t.frames();await t.cockpit_controls();t.click(g.flight_ui.launch);await t.frames(1)
	check("actual v7 in-flight scene resumes and automatically docks",await fly("relay"))
	await t.frames();await t.cockpit_controls();t.click(g.flight_ui.delivery);await t.frames()
	check("old in-flight contract settles with trade cargo and upgrade intact",g.mission.data.stage=="settled" and g.mission.data.economy.hold.food.units==2 and E.level(g.mission.data.economy,"insulation")==1)
	g.flight.set_physics_process(true)

func run(harness: SceneTree) -> void:
	t=harness;base=t.output_dir.path_join("frontier-")
	migrations();event_rules()
	await playthrough()
