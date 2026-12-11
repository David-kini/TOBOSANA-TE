extends Node
## Test bureau : godot --path . -- autotest_arme DOSSIER  (héros complet : poses armées, tir, changement d'arme)
var out := "/tmp/shots_arme"
var n := 0

func _shot(name: String) -> void:
	await RenderingServer.frame_post_draw
	n += 1
	get_viewport().get_texture().get_image().save_png("%s/%02d_%s.png" % [out, n, name])
	print("SHOT ", name, " anim=", h.player.vis.current, " arme=", h.player.vis.weapon_id, " fps=", Engine.get_frames_per_second())

var h
func _ready() -> void:
	var a := OS.get_cmdline_user_args()
	if a.size() > 1:
		out = a[1]
	DirAccess.make_dir_recursive_absolute(out)
	reparent.call_deferred(get_tree().root)
	_run.call_deferred()

func _wait(s: float) -> void:
	await get_tree().create_timer(s).timeout

func _side(off: float) -> void:
	h.player.yaw = h.player.vis.rotation.y + off
	h.player.pitch = -0.25

func _run() -> void:
	await _wait(1.0)
	Global.go("res://heros.tscn")
	await _wait(4.0)
	h = get_tree().current_scene
	_side(-2.3)
	await _wait(1.0)
	await _shot("debout_arme")
	h.player.firing = true
	await _wait(0.6)
	await _shot("debout_tir")
	h.player.firing = false
	h.player.set_stance("crouch")
	await _wait(1.2)
	await _shot("accroupi_arme")
	_side(-1.4)
	await _wait(0.6)
	await _shot("accroupi_arme_cote")
	h.player.firing = true
	await _wait(0.6)
	await _shot("accroupi_tir")
	h.player.firing = false
	await _wait(0.5)
	h.player.cycle_weapon()
	h._update_labels()
	for t in [0.35, 0.35, 0.4, 0.6]:
		await _wait(t)
		await _shot("accroupi_change_arme")
	h.player.cycle_weapon()
	h._update_labels()
	await _wait(1.8)
	await _shot("accroupi_" + h.player.vis.weapon_id)
	h.overlay.joy_vec = Vector2(0, -1)
	await _wait(1.0)
	_side(-1.6)
	await _wait(0.5)
	await _shot("marche_accroupie_" + h.player.vis.weapon_id)
	h.overlay.joy_vec = Vector2.ZERO
	h.player.set_stance("crouch")  # retour debout
	await _wait(1.0)
	await _shot("debout_" + h.player.vis.weapon_id)
	h.player.cycle_weapon()
	h._update_labels()
	await _wait(0.75)
	await _shot("debout_change_arme")
	await _wait(1.5)
	await _shot("debout_" + h.player.vis.weapon_id)
	print("FIN OK")
	get_tree().quit()
