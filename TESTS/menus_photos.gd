extends Node
## Captures de tous les écrans de menu (maquette Android du 15/12), sans charger de carte.
## godot --path . res://TESTS/menus_photos.tscn --resolution 1600x720 -- --photos=DOSSIER
## (sous xvfb : --rendering-driver opengl3). Vérifie aussi qu'aucune page ne plante.

var dossier: String = "user://photos_menus"
var erreurs: int = 0

func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--photos="):
			dossier = a.substr(9)
	DirAccess.make_dir_recursive_absolute(dossier)
	_lancer.call_deferred()

func photo(nom: String) -> void:
	await get_tree().create_timer(0.35).timeout
	await RenderingServer.frame_post_draw
	var img: Image = get_viewport().get_texture().get_image()
	if img != null and not img.is_empty():
		img.save_png(dossier.path_join(nom + ".png"))
	print("photo ", nom)

func _lancer() -> void:
	# une fausse sauvegarde pour remplir les emplacements et la frise « revenir en arrière »
	var etat: Dictionary = {"carte": "kivunda", "nom": "Arrivée : Entrée de la carte", "joueur": {"pos": [0, 0, 0]}}
	Partie.ecrire("manuel_1", {"carte": "kivunda", "nom": "Rond-point central"})
	Partie.ecrire("manuel_2", {"carte": "goma", "nom": "Marché central"})
	Partie.ecrire("rapide", {"carte": "mabila", "nom": "Sauvegarde rapide"})
	for i in 5:
		Partie.ecrire_auto(etat)
	var mp: MenuBase = (load("res://SCENES/menu_principal.tscn") as PackedScene).instantiate() as MenuBase
	add_child(mp)
	await photo("01_titre")
	mp.call("_entrer")
	await photo("02_menu")
	mp.page(Callable(mp, "_campagne"))
	await photo("03_campagne")
	mp.call("_nouvelle_partie")
	await photo("04_nouvelle_partie")
	mp.fermer_fenetre()
	mp.call("_ouvrir_chapitre", (mp.call("_chapitres") as Array)[1], false)
	await photo("05_chapitre_missions")
	mp.retour()
	mp.retour()
	mp.page(mp.page_cartes)
	await photo("06_missions_cartes")
	mp.page(mp.page_lieux.bind("goma"))
	await photo("07_lieux_goma")
	mp.retour()
	mp.retour()
	mp.page(mp.page_sauvegardes.bind("", ""))
	await photo("08_sauvegardes")
	mp.retour()
	mp.page(mp.page_personnages)
	await photo("09_personnages")
	mp.set("_groupe_perso", 1)
	mp.rafraichir()
	await photo("09_personnages_famille")
	mp.set("_groupe_perso", 0)
	mp.retour()
	mp.page(mp.page_armurerie)
	await photo("10_armurerie")
	mp.retour()
	for o in ["graph", "ctrl", "touches", "audio", "acc", "langue"]:
		mp.set("_onglet", o)
		mp.page(mp.page_parametres)
		await photo("11_parametres_" + o)
		if o == "touches":   # changement de touche simulé : « Agir » passe sur F, puis échange avec une touche déjà prise
			mp.set("_capture_touche", "agir")
			mp.rafraichir()
			await photo("11_parametres_touches_attente")
			var ev: InputEventKey = InputEventKey.new()
			ev.physical_keycode = KEY_F
			ev.pressed = true
			mp._input(ev)
			var ok1: bool = Partie.touche("agir") == "k:%d" % KEY_F and InputMap.action_has_event("agir", Partie.evenement("k:%d" % KEY_F))
			mp.set("_capture_touche", "recharger")
			mp._input(ev)
			var ok2: bool = Partie.touche("recharger") == "k:%d" % KEY_F and Partie.touche("agir") == "k:%d" % KEY_R
			await photo("11_parametres_touches_change")
			Partie.touches_par_defaut()
			print("TOUCHES ", "OK" if ok1 and ok2 and Partie.touche("agir") == "k:%d" % KEY_E else "ÉCHEC")
		mp.retour()
	mp.page(mp.page_credits)
	await get_tree().create_timer(4.0).timeout
	await photo("12_credits")
	mp.retour()
	mp.call("_quitter")
	await photo("13_quitter")
	mp.fermer_fenetre()
	# menu pause hors partie (fond de secours)
	mp.queue_free()
	var couche: CanvasLayer = CanvasLayer.new()
	add_child(couche)
	var pz: MenuPause = MenuPause.new()
	couche.add_child(pz)
	pz.process_mode = Node.PROCESS_MODE_ALWAYS
	Partie.mission = "Évacuer l'école de Rutshuru-centre"
	Partie.chapitre = "1. La terre oubliée"
	pz.visible = true
	pz.page(Callable(pz, "_accueil"))
	await photo("14_pause")
	for f in ["manuel_1", "manuel_2", "rapide"]:
		Partie.effacer(f)
	for i in Partie.AUTO_MAX:
		Partie.effacer("auto_%d" % i)
	print("MENUS OK")
	get_tree().quit(0)
