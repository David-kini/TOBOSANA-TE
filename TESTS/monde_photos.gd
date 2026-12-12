extends Node
## Captures d'écran du jeu assemblé (lancé par Monde avec « -- --photos=DOSSIER », rendu réel requis) :
## arrivée, habitants, panique sous les tirs, habitants cachés, soldats M23, conduite, menu pause, retour en arrière, menu principal.

var monde: Node
var dossier: String = ""

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--photos="):
			dossier = a.substr(9)
	DirAccess.make_dir_recursive_absolute(dossier)
	_lancer()

func attendre(s: float) -> void:
	await get_tree().create_timer(s, true, false, true).timeout

func photo(nom: String) -> void:
	await RenderingServer.frame_post_draw
	await RenderingServer.frame_post_draw
	var img: Image = get_viewport().get_texture().get_image()
	img.save_jpg(dossier.path_join("%s_%s.jpg" % [String(monde.get("carte_id")), nom]), 0.88)
	print("photo ", nom)

func regarder(j: Joueur, cible: Vector3) -> void:
	var d: Vector3 = cible - j.cam.global_position
	j.yaw = atan2(-d.x, -d.z)
	j.pitch = clampf(atan2(d.y, Vector2(d.x, d.z).length()), -0.6, 0.6)

func _lancer() -> void:
	var j: Joueur = monde.get("joueur")
	var pop: Population = monde.get("population")
	pop.actif_ennemis = false
	pop.vider()
	await attendre(3.0)
	await photo("1_arrivee")
	# quelques habitants devant le joueur (en plus de ceux qui apparaissent seuls)
	var avant: Vector3 = -j.global_transform.basis.z
	var droite: Vector3 = j.global_transform.basis.x
	var noms: Array[String] = ["vendeuse", "homme", "grand_mere", "etudiante", "petit_garcon", "moto_taxi"]
	for i in noms.size():
		var h: Habitant = Habitant.new()
		h.modele_path = Population.DOSSIER_PNJ + noms[i] + "_android_leger.glb"
		h.enfant = noms[i] == "petit_garcon"
		h.age = noms[i] == "grand_mere"
		h.sol = Callable(monde.get("zone"), "ground")
		var p: Vector3 = j.global_position + avant * (7.0 + float(i % 3) * 3.0) + droite * (float(i) - 2.5) * 2.2
		h.position = Vector3(p.x, float(monde.call("_sol", p.x, p.z)) + 0.1, p.z)
		h.abris = pop._abris_pres(Vector2(p.x, p.z), 70.0)
		pop.add_child(h)
		pop.habitants.append(h)
	await attendre(4.0)
	regarder(j, j.global_position + avant * 10.0 + Vector3(0, 1.0, 0))
	await photo("2_habitants")
	for i in 6:
		j.tirer()
		await attendre(0.12)
	await attendre(0.8)
	await photo("3_panique")
	await attendre(5.0)
	await photo("4_caches")
	# troisième personne (genre GTA)
	j.regler_vue(true)
	await attendre(1.0)
	await photo("4b_3e_personne")
	var w: InputEventKey = InputEventKey.new()
	w.physical_keycode = KEY_W
	w.pressed = true
	Input.parse_input_event(w)
	await attendre(1.2)
	await photo("4c_3e_personne_marche")
	w = w.duplicate() as InputEventKey
	w.pressed = false
	Input.parse_input_event(w)
	await attendre(0.6)
	for i in 3:
		j.tirer()
		await attendre(0.1)
	await photo("4d_3e_personne_tir")
	j.accroupi = true
	await attendre(1.0)
	await photo("4e_3e_personne_accroupi")
	j.accroupi = false
	j.regler_vue(false)
	# soldats M23
	var c: Vector3 = j.global_position + avant * 18.0
	var grp: Dictionary = {"id": "photo", "centre": Vector3(c.x, 0.0, c.z), "nombre": 3, "actif": false}
	pop.groupes.append(grp)
	pop._creer_groupe(grp)
	j.sante = 100000.0
	await attendre(4.0)
	regarder(j, c + Vector3(0, 1.2, 0))
	await attendre(0.5)
	await photo("5_m23")
	await attendre(5.0)
	j.sante = 100.0
	await photo("5b_m23_couvert")
	j.sante = 100000.0
	j.sante = 100.0
	for s in pop.soldats.get("photo", []):
		(s as SoldatM23).mourir()
	j.sante = 100.0
	# conduite
	var vs: Dictionary = monde.get("vehicules")
	if vs.size() > 0:
		var v: Vehicule = null
		var best: float = INF
		for vv in vs.values():
			var d: float = (vv as Vehicule).global_position.distance_to(j.global_position)
			if d < best and not (vv as Vehicule).modele.contains("moto"):
				best = d
				v = vv
		if v == null:
			v = vs.values()[0]
		for i in 300:
			(monde.get("streamer") as WorldStreamer).update_streaming(v.global_position)
		j.global_position = v.point_sortie()
		await attendre(0.5)
		monde.call("monter", v)
		v.conducteur = false
		var t: float = 0.0
		while t < 4.0:
			v.conduire(1.0 / 30.0, 1.0 if t < 2.5 else 0.3, 0.0, false)
			await get_tree().physics_frame
			t += get_physics_process_delta_time()
		await photo("6_conduite_1re_personne")
		j.regler_vue(true)
		t = 0.0
		while t < 1.5:
			v.conduire(1.0 / 30.0, 0.6, 0.0, false)
			await get_tree().physics_frame
			t += get_physics_process_delta_time()
		await photo("6_conduite_3e_personne")
		j.regler_vue(false)
		# vue de l'extérieur : le conducteur au volant
		var cam_ext: Camera3D = Camera3D.new()
		monde.add_child(cam_ext)
		var cote: Vector3 = v.global_transform.basis.x.normalized()
		var av: Vector3 = v.global_transform.basis.z.normalized()
		var centre_v: Vector3 = v._chauffeur.global_position if v._chauffeur != null else v.global_position
		cam_ext.global_position = centre_v + cote * 5.0 + av * 2.5 + Vector3(0, 1.2, 0)
		cam_ext.look_at(centre_v + Vector3(0, 0.6, 0))
		print("chauffeur visible : ", v._chauffeur != null and v._chauffeur.visible, " pos ", centre_v)
		cam_ext.current = true
		await attendre(0.3)
		await photo("6b_conducteur")
		cam_ext.queue_free()
		print("vitesse au moment de la photo : ", v.vitesse)
		v.vitesse = 0.0
		monde.call("descendre")
		print("à pied : ", monde.get("vehicule") == null)
	j.sante = 100.0
	# menus
	monde.call("ouvrir_pause")
	await attendre(0.5)
	var pz: MenuPause = monde.get("pause")
	print("pause visible=", pz.visible, " taille=", pz.size, " rect=", pz.get_global_rect(), " boutons=", pz.boite.get_child_count(), " boite=", pz.boite.get_global_rect())
	await photo("7_menu_pause")
	var pause: MenuPause = monde.get("pause")
	pause.page(pause.page_sauvegardes.bind("auto_", "Revenir en arrière"))
	await attendre(0.5)
	await photo("8_retour_en_arriere")
	pause.page(pause.page_cartes)
	await attendre(0.3)
	await photo("9_choix_carte")
	pause.page(pause.page_lieux.bind("goma"))
	await attendre(0.3)
	await photo("10_choix_ville_goma")
	pause.fermer()
	var couche: CanvasLayer = CanvasLayer.new()
	couche.layer = 30
	couche.process_mode = Node.PROCESS_MODE_ALWAYS
	add_child(couche)
	var mp: Control = (load("res://SCENES/menu_principal.tscn") as PackedScene).instantiate() as Control
	couche.add_child(mp)
	await attendre(0.5)
	await photo("11_menu_principal")
	get_tree().quit(0)
