extends Node
## Captures de la démo réactions : godot --path . res://outils/demo_shots.tscn -- DOSSIER
var out: String = "/tmp/demo"
var d: Node3D
var top: Camera3D

func _ready() -> void:
	var a: PackedStringArray = OS.get_cmdline_user_args()
	if a.size() > 0:
		out = a[0]
	DirAccess.make_dir_recursive_absolute(out)
	d = (load("res://soldat_demo.tscn") as PackedScene).instantiate()
	add_child(d)
	top = Camera3D.new()
	top.fov = 50
	d.add_child(top)
	_run.call_deferred()

func _shot(n: String) -> void:
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png("%s/%s.png" % [out, n])
	print("SHOT ", n)

func _views(n: String) -> void:
	d.cam.make_current()
	await get_tree().process_frame
	await _shot(n + "_jeu")
	top.position = Vector3(0, 9.5, 6.0)
	top.look_at(Vector3(0, 0, -9))
	top.make_current()
	await get_tree().process_frame
	await _shot(n + "_vue_haut")

func _run() -> void:
	await get_tree().create_timer(2.0).timeout
	await _views("1_calme")
	d._player_fire(false)
	await get_tree().create_timer(0.5).timeout
	await _views("2_tir_sursaut")
	await get_tree().create_timer(1.3).timeout
	await _views("3_course_abri")
	await get_tree().create_timer(2.5).timeout
	await _views("4_caches")
	var hid: int = 0
	for r in d.reactions:
		if r.etat == PnjReaction.CACHE: hid += 1
	print("CACHES 4s ", hid, "/", d.reactions.size())
	await get_tree().create_timer(3.0).timeout
	await _views("5_caches_plus_tard")
	hid = 0
	for r in d.reactions:
		if r.etat == PnjReaction.CACHE: hid += 1
		else: print("pas caché : ", r.s.global_position, " etat ", r.etat, " chemin ", r.chemin)
	for r in d.reactions:
		if r.abri != null:
			var c: Vector3 = r.abri.get_meta("caisse")
			print("ecart place ", snappedf(Vector2(r.s.global_position.x - r.abri.global_position.x, r.s.global_position.z - r.abri.global_position.z).length(), 0.01), " pos ", r.s.global_position, " caisse ", c)
	print("CACHES 7s ", hid, "/", d.reactions.size())
	print("FIN OK")
	get_tree().quit()
