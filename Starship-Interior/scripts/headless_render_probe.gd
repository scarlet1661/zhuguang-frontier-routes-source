extends SceneTree

func _initialize() -> void:
	if DisplayServer.get_name()!="headless":
		push_error("Probe requires the headless display backend")
		quit(2);return
	call_deferred("probe")

func probe() -> void:
	var report: Dictionary={"display":DisplayServer.get_name(),"renderer":RenderingServer.get_current_rendering_method(),"device":RenderingServer.get_rendering_device()!=null,"image":false}
	if report.device:
		var viewport:=SubViewport.new()
		viewport.size=Vector2i(64,64)
		viewport.render_target_update_mode=SubViewport.UPDATE_ALWAYS
		root.add_child(viewport)
		var rect:=ColorRect.new();rect.size=Vector2(64,64);rect.color=Color(.2,.7,.4,1);viewport.add_child(rect)
		for i in 4: await process_frame
		RenderingServer.force_draw(false)
		var img:=viewport.get_texture().get_image()
		report.image=img!=null and not img.is_empty() and img.get_pixel(32,32).g>.5
		if report.image: img.save_png("res://artifacts/bow-blend-v38/headless-probe.png")
	var file:=FileAccess.open("res://artifacts/bow-blend-v38/headless-probe.json",FileAccess.WRITE)
	file.store_string(JSON.stringify(report,"\t"));file.close()
	print("HEADLESS_PROBE ",JSON.stringify(report))
	quit()
