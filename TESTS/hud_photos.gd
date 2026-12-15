extends Node
## Captures du HUD en jeu (commandes tactiles) et du menu pause, d'après la maquette Android du 15/12.
## godot --path . res://SCENES/monde.tscn --resolution 1600x720 -- --carte=kivunda --tactile=oui --photos-hud=DOSSIER

var monde: Node
var dossier: String = "user://photos_hud"

func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--photos-hud="):
			dossier = a.substr(13)
	DirAccess.make_dir_recursive_absolute(dossier)
	_lancer.call_deferred()

func attendre(s: float) -> void:
	await get_tree().create_timer(s, true).timeout

func photo(nom: String) -> void:
	await RenderingServer.frame_post_draw
	await RenderingServer.frame_post_draw
	var img: Image = get_viewport().get_texture().get_image()
	img.save_png(dossier.path_join("%s_%s.png" % [String(monde.get("carte_id")), nom]))
	print("photo ", nom)

func _lancer() -> void:
	var pop: Population = monde.get("population")
	pop.actif_ennemis = false
	await attendre(4.0)
	var t: CommandesTactiles = monde.get("tactile")
	if t != null:   # pouce posé sur le joystick, un peu vers l'avant
		t.set("_joy_actif", true)
		t.set("_centre_joy", Vector2(198, t.size.y - 178))
		t.set("_vec_joy", Vector2(0.15, -0.7))
	var hud: Hud = monde.get("hud")
	hud.dialogue("Mama Furaha : « Les soldats sont passés par la route du marché. »")
	await attendre(0.6)
	await photo("hud_tactile")
	if t != null:
		t.set("_vec_joy", Vector2.ZERO)
		t.set("_joy_actif", false)
	monde.call("ouvrir_pause")
	await attendre(0.8)
	await photo("pause")
	var pause: MenuPause = monde.get("pause")
	pause.page(pause.page_sauvegardes.bind("auto_", ""))
	await attendre(0.5)
	await photo("revenir_en_arriere")
	get_tree().quit(0)
