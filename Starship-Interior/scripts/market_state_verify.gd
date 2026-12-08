extends SceneTree
const Mission=preload("res://src/mission.gd")
const Economy=preload("res://src/economy.gd")
var checks: Array=[]
var failed:=false
var folder: String

func check(title: String, ok: bool) -> void:
	checks.append({"check":title,"passed":ok});failed=failed or not ok
	print(("PASS " if ok else "FAIL ")+title)

func dock(port: String) -> Dictionary:
	return {"dock":port,"pos":[0,0,-6000 if port=="relay" else 0],"yaw":0,"pitch":0}

func empty(port: String) -> Dictionary:
	var f:=dock(port);f.dock="";return f

func write_envelope(path: String, d: Dictionary, version: int) -> String:
	var payload:=JSON.stringify(d)
	var raw:=JSON.stringify({"version":version,"payload":payload,"sha256":payload.sha256_text()})
	var f:=FileAccess.open(path,FileAccess.WRITE);f.store_string(raw);f.close();return raw

func _initialize() -> void:
	folder="res://artifacts/market-v25/state-"+str(Time.get_unix_time_from_system()).replace(".","-")
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(folder))
	var m=Mission.new(folder+"/campaign.json")
	check("new campaign market ledger valid",m.valid(m.data) and m.data.economy.market.cycle==0)
	check("zero capital keeps no-money contract access",m.select_order("bulk").ok and m.act("accept").ok and m.act("load").ok)
	check("real departure and cross-station arrival advance once",m.save_flight(empty("haven")) and m.save_flight(dock("relay")) and m.data.economy.market.cycle==1)
	var supply: Dictionary=m.data.economy.stocks.duplicate(true)
	check("delivery preserves contract promise without second restock",m.act("deliver").ok and m.data.credits==1630 and same_stocks(m.data.economy.stocks,supply))
	check("duplicate docking does not advance",m.save_flight(dock("relay")) and m.data.economy.market.cycle==1)
	m=Mission.new(m.path)
	check("reload retains cycle and inventory",not m.read_only and m.data.economy.market.cycle==1 and same_stocks(m.data.economy.stocks,supply))
	var q:=Economy.quote(m.data,"ore",12,true)
	check("starter capital buys a useful shipment",q.ok and q.total<1630 and q.profit>0)
	var stale:=q.duplicate(true)
	var before: int=m.data.credits
	check("dynamic trade commits exact preview",m.trade(q).ok and m.data.credits==before-q.total and m.data.economy.ledger[-1].rules==3)
	check("stale quote rejected without spending",not m.trade(stale).ok and m.data.credits==before-q.total)
	var next_price:=Economy.unit_price(m.data.economy,"relay","ore",true)
	check("depleted inventory raises next purchase price",next_price>Economy.unit_price(Economy.initial(),"relay","ore",true))
	var balance: int=m.data.credits
	var stored:=JSON.stringify(m.data.economy)
	var stationary:=true
	for i in 10:
		stationary=stationary and m.depart_free(empty("relay"),"haven") and m.save_flight(dock("relay"))
	check("ten same-station departures cannot farm supply",stationary and JSON.stringify(m.data.economy)==stored and m.data.credits==balance)
	check("cross station reopens different demand",m.depart_free(empty("relay"),"haven") and m.save_flight(dock("haven")) and m.data.economy.market.cycle==2)
	q=Economy.quote(m.data,"ore",12,false)
	check("sale realizes dynamic revenue and cost basis",q.ok and m.trade(q).ok and m.data.credits==balance+q.total and m.data.economy.hold.ore.units==0)
	m=Mission.new(m.path)
	check("new market ledger survives disk replay",not m.read_only and m.valid(m.data))
	var bad: Dictionary=m.data.duplicate(true);bad.economy.market.cycle+=1
	check("forged final cycle rejected",not m.valid(bad))
	bad=m.data.duplicate(true);bad.economy.ledger[-1].delta+=1;bad.credits+=1
	check("forged dynamic trade amount rejected",not m.valid(bad))
	bad=m.data.duplicate(true);bad.economy.ledger.append({"kind":"market_open","delta":0,"port":"haven"})
	check("second activation marker rejected",not m.valid(bad))
	# Exhaustively compare all split positions for representative scarcity edges.
	var additive:=true;var spread:=true;var positive:=true;var cases:=0
	for cycle in 4:
		for port in Economy.MARKET:
			for good in Economy.GOODS:
				for stock in [0,1,6,12,24,48,60,96,200]:
					var e:=Economy.initial();e.market.cycle=cycle;e.stocks[port][good]=stock
					positive=positive and Economy.unit_price(e,port,good,false)>0
					for qty in range(1,25):
						for buying in [false,true]:
							if buying and qty>stock: continue
							var quality:=73.4 if good=="medicine" and not buying else 100.0
							var total:=Economy.trade_total(e,port,good,qty,buying,quality)
							for part in range(1,qty):
								var after: Dictionary=e.duplicate(true);after.stocks[port][good]+=(-part if buying else part)
								additive=additive and total==Economy.trade_total(e,port,good,part,buying,quality)+Economy.trade_total(after,port,good,qty-part,buying,quality)
								cases+=1
						if qty<=stock:
							var after: Dictionary=e.duplicate(true);after.stocks[port][good]-=qty
							spread=spread and Economy.trade_total(e,port,good,qty,true)>Economy.trade_total(after,port,good,qty,false)
	check("all "+str(cases)+" split comparisons preserve totals including damaged medicine",additive)
	check("immediate buy-sell round trips always lose spread",spread)
	check("scarcity and oversupply keep positive price floors",positive)
	var zero: Dictionary=m.data.duplicate(true);zero.economy.stocks.haven.water=0
	check("zero inventory rejects purchase",not Economy.quote(zero,"water",1,true).ok)
	var cycles:=Economy.initial();var seen: Dictionary={}
	for i in 8:
		seen[Economy.focus(cycles,"relay")]=true
		Economy.advance_market(cycles,"relay" if i%2==0 else "haven")
	check("demand rotation covers all four goods",seen.size()==4)
	var quote_revision: int=Economy.quote(m.data,"water",1,true).revision
	check("arrival has a unique ledger revision",m.depart_free(empty("haven"),"relay") and m.save_flight(dock("relay")) and Economy.quote(m.data,"water",1,true).revision>quote_revision)
	# Versions 1-5 migrate only in memory and preserve original bytes on first write.
	for version in range(1,6):
		var old:=Mission.new().initial();old.economy=Economy.initial(0,[],false)
		var file:=folder+"/v"+str(version)+".json"
		var raw:=write_envelope(file,old,version)
		var migrated=Mission.new(file)
		check("v%d migration is read-only and retains wallet" % version,not migrated.read_only and migrated.data.credits==0 and migrated.data.economy.market.cycle==0 and FileAccess.get_file_as_string(file)==raw)
		check("v%d first write keeps permanent original" % version,migrated.select_order("bulk").ok and FileAccess.get_file_as_string(file+".pre-market-v"+str(version))==raw and migrated.parse_json(FileAccess.get_file_as_string(file)).version==7)
	# Real v5 history includes purchases, sales, repair expenses and partial cargo.
	var old_path:="res://artifacts/gameplay-v24/release-final/artifacts/free-save.json"
	var old_raw:=FileAccess.get_file_as_string(old_path)
	var old_payload: Dictionary=JSON.parse_string(JSON.parse_string(old_raw).payload)
	var copy:=folder+"/real-v5.json"
	var f:=FileAccess.open(copy,FileAccess.WRITE);f.store_string(old_raw);f.close()
	var migrated=Mission.new(copy)
	check("real v5 keeps cash hold quality and contract",not migrated.read_only and migrated.data.credits==old_payload.credits and JSON.stringify(migrated.data.economy.hold)==JSON.stringify(old_payload.economy.hold) and migrated.data.stage==old_payload.stage and migrated.data.voyage==old_payload.voyage)
	check("historical ledger unchanged before activation",JSON.stringify(migrated.data.economy.ledger.slice(0,-1))==JSON.stringify(old_payload.economy.ledger))
	check("real v5 persists v6 with recoverable source",migrated.save_flight(migrated.data.flight) and FileAccess.get_file_as_string(copy+".pre-market-v5")==old_raw and not Mission.new(copy).read_only)
	var competing=Mission.new(migrated.path)
	check("independent writer commits",competing.commit(competing.data.duplicate(true),"isolated concurrent update").ok)
	var unchanged:=JSON.stringify(migrated.data)
	check("stale instance cannot overwrite newer state",not migrated.save_flight(migrated.data.flight) and JSON.stringify(migrated.data)==unchanged)
	var forecast=Mission.new(folder+"/forecast.json")
	check("forecast fixture earns capital and reaches cycle two",forecast.select_order("bulk").ok and forecast.act("accept").ok and forecast.act("load").ok and forecast.save_flight(empty("haven")) and forecast.save_flight(dock("relay")) and forecast.act("deliver").ok and forecast.depart_free(empty("relay"),"haven") and forecast.save_flight(dock("haven")))
	var before_forecast:=JSON.stringify(forecast.data)
	var prediction:=Economy.quote(forecast.data,"medicine",4,true)
	var projected:=Economy.projected_market(forecast.data.economy,"relay")
	var threshold:=Economy.break_even(projected,"relay",4,int(prediction.total))
	check("forecast corrects expiring premium 790 to291",prediction.total==756 and prediction.profit==291)
	check("forecast leaves actual stocks cycle ledger and wallet untouched",JSON.stringify(forecast.data)==before_forecast)
	check("forecast medicine threshold really covers cost",Economy.trade_total(projected,"relay","medicine",4,false,threshold)>=756 and Economy.trade_total(projected,"relay","medicine",4,false,threshold-0.1)<756)
	check("forecast shipment purchases and departs",forecast.trade(prediction).ok and forecast.depart_free(empty("haven"),"relay"))
	forecast=Mission.new(forecast.path)
	check("inflight forecast survives restart without extra round",Economy.projected_sale_total(forecast.data,"relay","medicine")==1047 and forecast.data.economy.market.cycle==2)
	check("actual arrival matches projected batch sale and profit",forecast.save_flight(dock("relay")) and Economy.quote(forecast.data,"medicine",4,false).total==1047 and Economy.quote(forecast.data,"medicine",4,false).profit==prediction.profit)
	check("already docked projection never advances again",Economy.projected_sale_total(forecast.data,"relay","medicine")==1047 and forecast.data.economy.market.cycle==3)
	check("return voyage reference matches actual next arrival",Economy.projected_sale_total(forecast.data,"haven","medicine")==562 and forecast.depart_free(empty("relay"),"haven") and forecast.save_flight(dock("haven")) and Economy.quote(forecast.data,"medicine",4,false).total==562)
	var report:=FileAccess.open(folder+"/results.json",FileAccess.WRITE)
	report.store_string(JSON.stringify({"passed":not failed,"checks":checks,"splitCases":cases},"\t"));report.close()
	print("MARKET_STATE_COMPLETE ",not failed," ",folder);quit(1 if failed else 0)

func same_stocks(a: Dictionary, b: Dictionary) -> bool:
	for port in Economy.MARKET:
		for good in Economy.GOODS:
			if a[port][good]!=b[port][good]: return false
	return true

