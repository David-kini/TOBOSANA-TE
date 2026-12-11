extends Node
## Test bureau : godot --path . -- autotest_soldat_arme DOSSIER  (soldat complet : arme en main, tir, changement d'arme)
var out := "/tmp/shots_soldat"
var n := 0
var s

func _shot(name: String) -> void:
	await RenderingServer.frame_post_draw
	n += 1
	get_viewport().get_texture().get_image().save_png("%s/%02d_%s.png" % [out, n, name])
	print("SHOT ", name, " etat=", s.soldat.animator.current(), " arme=", s.soldat.animator.weapon_id, " fps=", Engine.get_frames_per_second())

func _ready() -> void:
	var a := OS.get_cmdline_user_args()
	if a.size() > 1:
		out = a[1]
	DirAccess.make_dir_recursive_absolute(out)
	reparent.call_deferred(get_tree().root)
	_run.call_deferred()

func _wait(t: float) -> void:
	await get_tree().create_timer(t).timeout

func _run() -> void:
	await _wait(1.0)
	Global.go("res://soldat.tscn")
	await _wait(4.0)
	s = get_tree().current_scene
	await _shot("debout")
	s.pad.joy_vec = Vector2(0, -0.4)
	await _wait(1.5)
	await _shot("joystick_un_peu_marche")
	s.pad.joy_vec = Vector2(0, -1)
	await _wait(1.5)
	await _shot("joystick_a_fond_course")
	s._pad_pressed("saut")
	await _wait(0.4)
	await _shot("saut")
	s.pad.joy_vec = Vector2.ZERO
	await _wait(1.5)
	s._pad_pressed("arme")
	await _wait(0.6)
	await _shot("arme_geste")
	await _wait(1.5)
	s._pad_pressed("posture")
	await _wait(1.2)
	await _shot("posture_accroupi")
	s.pad.joy_vec = Vector2(0, -0.8)
	await _wait(1.5)
	await _shot("accroupi_marche")
	s.pad.joy_vec = Vector2.ZERO
	s._pad_pressed("posture")
	await _wait(2.5)
	await _shot("posture_couche")
	s.pad.joy_vec = Vector2(0, -1)
	await _wait(1.5)
	await _shot("couche_rampe")
	s.pad.joy_vec = Vector2.ZERO
	s._pad_pressed("posture")
	await _wait(2.5)
	await _shot("posture_debout")
	s._pad_pressed("tir")
	await _wait(0.5)
	await _shot("tir")
	s._pad_released("tir")
	s.cam_yaw = 0.0
	await _wait(1.0)
	await _shot("escouade_pc_normal")
	for q in 3:
		s._cycle_qualite()
		s.cam_yaw = 0.0
		await _wait(2.0)
		await _shot("escouade_" + String(s.QUALITES[s.qualite][1]))
	print("FIN OK")
	get_tree().quit()
