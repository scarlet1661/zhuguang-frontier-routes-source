extends SceneTree

func _initialize() -> void:
	DirAccess.make_dir_recursive_absolute("res://build")
	var pack := PCKPacker.new()
	var output_path:="res://build/Wayfarer.pck"
	var preview: bool="--blockout-preview" in OS.get_cmdline_user_args()
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--pack-output="):
			output_path=arg.trim_prefix("--pack-output=")
			if not output_path.begins_with("res://build/") or ".." in output_path:
				push_error("Invalid explicit pack output; refusing fallback")
				quit(2);return
	if preview and not output_path.begins_with("res://build/port-blockout/"):
		push_error("Preview must use its dedicated output directory")
		quit(2);return
	DirAccess.make_dir_recursive_absolute(output_path.get_base_dir())
	var result := pack.pck_start(output_path)
	if result != OK:
		push_error("Cannot create pack: "+str(result))
		quit(1)
		return
	var files := ["project.godot","src/main.tscn","src/main.gd","src/player.gd","src/ship.gd","src/interior_art.gd","src/door.gd","src/hud.gd","src/mission.gd","src/economy.gd","src/cold_chain.gd","src/commerce_ui.gd","src/mission_props.gd","src/mission_ui.gd","src/flight.gd","src/flight_ui.gd"]
	files.append_array(["src/starter_ship.gd","src/orbit_view.gd","src/kestrel_art.gd","src/hull_surface.gd","src/cabin_art.gd"])
	files.append("src/workbay_art.gd")
	files.append("src/cargo_bay_art.gd")
	files.append("src/upgrades_ui.gd")
	files.append("src/upgrade_art.gd")
	files.append("src/berth_art.gd")
	files.append("src/station_art.gd")
	files.append("src/greenhouse.gd")
	files.append("src/meadow_station.gd")
	files.append("src/station_hangar.gd")
	files.append("src/hangar_services.gd")
	files.append("src/ship_boarding.gd")
	files.append("src/boarding_bay.gd")
	files.append("src/ship_freight.gd")
	files.append("src/cargo_handling.gd")
	files.append("src/cargo_rover.gd")
	files.append("src/cargo_payload.gd")
	files.append("src/cargo_standard.gd")
	files.append("src/station_blockout.gd")
	files.append("src/station_dock_detail.gd")
	files.append("src/station_finish.gd")
	files.append("src/station_wall.gd")
	files.append("src/airlock_art.gd")
	files.append("src/entry_transition.gd")
	files.append("src/workbay_finish.gd")
	files.append("src/pressure_liner.gd")
	files.append("src/interior_envelope.gd")
	files.append("src/canopy_finish.gd")
	files.append("src/cockpit_finish.gd")
	files.append("src/hull_form.gd")
	files.append("src/hull_collision.gd")
	files.append("src/ship_finish.gd")
	files.append("src/typography.gd")
	files.append("src/render_diagnostics.gd")
	files.append("src/ship_scene_bindings.gd")
	append_scene_files("res://scenes/ship", files)
	for asset in DirAccess.get_files_at("res://assets/fonts"):
		if asset.get_extension() in ["ttf","txt"]: files.append("assets/fonts/"+asset)
	for asset in DirAccess.get_files_at("res://assets/pbr"):
		if asset.get_extension() in ["jpg","json","txt"]: files.append("assets/pbr/"+asset)
	# Explicit original canopy maps; missing baked assets must fail packaging.
	for key in ["1220_1717","3686_1714"]:
		for kind in ["albedo","roughness"]:files.append("assets/canopy/"+key+"_"+kind+".png")
	files.append("assets/canopy/generation.json")
	for path in files:
		var source_path: String="res://"+path
		if preview and path=="project.godot":
			var config:=ConfigFile.new()
			if config.load("res://project.godot")!=OK: quit(2);return
			config.set_value("application","config/name","逐光：边境航线 · 港区预览")
			# Branding never merges the isolated preview profile with the normal game.
			config.set_value("application","config/use_custom_user_dir",true)
			config.set_value("application","config/custom_user_dir_name","Godot/app_userdata/逐光 · 港区灰模预览")
			config.set_value("port_preview","enabled",true)
			source_path="res://artifacts/port-blockout-v29/preview-project.godot"
			DirAccess.make_dir_recursive_absolute(source_path.get_base_dir())
			if config.save(source_path)!=OK:
				push_error("Could not save isolated preview config")
				quit(2);return
		result = pack.add_file("res://"+path,source_path)
		if result != OK:
			push_error("Pack failed: "+path)
			quit(1)
			return
	result = pack.flush()
	print("PACK_COMPLETE ",files.size()," files, status ",result)
	quit(0 if result == OK else 1)

func append_scene_files(directory: String, files: Array) -> void:
	for file in DirAccess.get_files_at(directory):
		if file.get_extension() in ["tscn", "tres", "res", "gdshader"]:
			files.append((directory + "/" + file).trim_prefix("res://"))
	for child in DirAccess.get_directories_at(directory):
		append_scene_files(directory + "/" + child, files)


