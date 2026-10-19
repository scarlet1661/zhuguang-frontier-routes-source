extends Node3D

var player: CharacterBody3D
var panels: Array[Node3D] = []
var progress := 0.0
var locked := false
var half_width := 0.9
var opening := false
var service_open:=false

func _physics_process(delta: float) -> void:
	if not is_instance_valid(player):
		return
	var p := to_local(player.global_position)
	opening = not locked and (service_open or (absf(p.z) < 3.4 and absf(p.x) < 2.0 and absf(p.y) < 2.2))
	progress = move_toward(progress, 1.0 if opening else 0.0, delta * 1.9)
	for i in panels.size():
		var side := -1.0 if i == 0 else 1.0
		panels[i].position.x = side * (half_width * 0.5 + progress * (half_width + 0.05))
