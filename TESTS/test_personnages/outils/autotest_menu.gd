extends Node
## Test bureau : godot --path . -- autotest DOSSIER  (menu -> héros -> soldat, captures)
var out := "/tmp/shots"
var n := 0

func _shot(name: String) -> void:
	await RenderingServer.frame_post_draw
	n += 1
	get_viewport().get_texture().get_image().save_png("%s/%02d_%s.png" % [out, n, name])
	print("SHOT ", name, " fps=", Engine.get_frames_per_second())

func _ready() -> void:
	var a := OS.get_cmdline_user_args()
	if a.size() > 1:
		out = a[1]
	DirAccess.make_dir_recursive_absolute(out)
	reparent.call_deferred(get_tree().root)
	_run.call_deferred()

func _wait(s: float) -> void:
	await get_tree().create_timer(s).timeout

func _run() -> void:
	await _wait(1.0)
	await _shot("menu")
	Global.go("res://heros.tscn")
	await _wait(4.0)
	var h = get_tree().current_scene
	await _shot("heros_depart")
	h.spawn_enemy(); h.spawn_enemy()
	for w in ["ak_simple", "ak_detaille", "machette", "fusil_generique"]:
		h.player.cycle_weapon()
		h._update_labels()
		h.player.play_test("idle")
		h.player.yaw = h.player.vis.rotation.y + PI - 0.7
		await _wait(1.5)
		await _shot("heros_arme_" + h.player.vis.weapon_id)
	h.player.yaw = h.player.vis.rotation.y
	h.player.firing = true
	await _wait(1.5)
	await _shot("heros_tir_ennemis")
	h.player.firing = false
	for k in ["crawl", "stealth", "death"]:
		h.player.play_test(k)
		await _wait(1.5)
		await _shot("heros_anim_" + k)
	print("HEROS ennemis=", h.enemies.size(), " tirs=", h.player.shots)
	Global.go_menu()
	await _wait(1.0)
	Global.go("res://soldat.tscn")
	await _wait(3.0)
	var s = get_tree().current_scene
	await _shot("soldat_depart")
	for k in 3:
		s._on_button("WEAPON", 0.0)
		s._on_button("ENEMY_ADD", 0.0)
		await _wait(2.0)
		s._on_button("FIRE", 0.0)
		await _wait(1.0)
		await _shot("soldat_arme_" + s.soldat.animator.weapon_id)
	for b in [["Vault", 0.0], ["ProneCrawl", 0.0], ["CoverPeek", 0.0]]:
		s._on_button(b[0], b[1])
		await _wait(1.6)
		await _shot("soldat_" + b[0])
	print("SOLDAT anim=", s.soldat.animator.current(), " ennemis=", s.enemies.size())
	Global.go_menu()
	await _wait(1.0)
	print("FIN OK")
	get_tree().quit()
