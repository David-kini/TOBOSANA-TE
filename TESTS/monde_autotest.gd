extends Node
## Test automatique du jeu assemblé (lancé par Monde avec « -- --autotest ») :
## sol, habitants, fuite sous les tirs, soldats M23 (repérage, tir, mort, munitions), dégâts et santé,
## véhicule (monter, conduire, descendre), sauvegarde / chargement / retour en arrière, mort et reprise.
## Exemple : godot --path . res://SCENES/monde.tscn -- --autotest --carte=kivunda [--captures=/chemin]
## Résultat : lignes « TEST OK / TEST ECHEC » puis « BILAN n/m » ; code de sortie 0 si tout passe.

var monde: Node
var ok: int = 0
var total: int = 0
var echecs: Array[String] = []
var captures: String = ""
var fps: Array[float] = []

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--captures="):
			captures = a.substr(11)
	# garde-fou : une erreur de script ne doit pas laisser le test tourner sans fin
	get_tree().create_timer(900.0 if captures != "" else 300.0, true).timeout.connect(func() -> void:
		print("BILAN délai dépassé")
		get_tree().quit(2))
	_lancer()

func verif(nom: String, cond: bool, detail: String = "") -> void:
	total += 1
	if cond:
		ok += 1
		print("TEST OK     ", nom, "  ", detail)
	else:
		echecs.append(nom)
		print("TEST ECHEC  ", nom, "  ", detail)

func attendre(s: float) -> void:
	var t: float = 0.0
	while t < s:
		await get_tree().process_frame
		var dt: float = get_process_delta_time()
		t += dt
		if dt > 0.0:
			fps.append(1.0 / dt)

func capture(nom: String) -> void:
	if captures == "":
		return
	await RenderingServer.frame_post_draw
	var img: Image = get_viewport().get_texture().get_image()
	if img != null and not img.is_empty():
		DirAccess.make_dir_recursive_absolute(captures)
		img.save_png(captures.path_join(nom + ".png"))

func _lancer() -> void:
	var j: Joueur = monde.get("joueur")
	var pop: Population = monde.get("population")
	var carte: String = String(monde.get("carte_id"))
	print("=== Test du monde : ", carte)
	pop.actif_ennemis = false   # pas de groupes M23 « naturels » pendant le test (le test crée son propre groupe)
	pop.vider()
	await attendre(2.5)
	# 1. sol
	var g: float = float(monde.call("_sol", j.global_position.x, j.global_position.z))
	verif("joueur posé sur le sol", absf(j.global_position.y - g) < 1.5, "y=%.2f sol=%.2f" % [j.global_position.y, g])
	await capture("%s_1_arrivee" % carte)
	# 2. marcher (2 s vers l'avant)
	var p0: Vector3 = j.global_position
	Input.action_press("ui_up")   # sans effet : on pousse directement la vitesse
	for i in 60:
		j.velocity.x = -sin(j.yaw) * 4.0
		j.velocity.z = -cos(j.yaw) * 4.0
		await get_tree().physics_frame
	verif("le joueur ne passe pas sous le sol", j.global_position.y > float(monde.call("_sol", j.global_position.x, j.global_position.z)) - 1.0)
	# 3. habitants
	await attendre(2.5)
	if pop._proches.is_empty():
		# carte sans maisons autour de l'entrée (forêt) : on va au point habité le plus proche
		var best: Vector2 = Vector2.INF
		for hp2 in pop.habitats:
			if hp2.distance_to(Vector2(j.global_position.x, j.global_position.z)) < best.distance_to(Vector2(j.global_position.x, j.global_position.z)):
				best = hp2
		var lp: Vector3 = Vector3(best.x + 30.0, 0.0, best.y)
		for i in 300:
			(monde.get("streamer") as WorldStreamer).update_streaming(lp)
		j.global_position = Vector3(lp.x, float(monde.call("_sol", lp.x, lp.z)) + 0.5, lp.z)
		print("  (pas de maisons près de l'entrée : test déplacé en ", lp, ")")
		await attendre(1.0)
	var t: float = 0.0
	while pop.habitants.size() < 3 and t < 15.0:
		await attendre(0.5)
		t += 0.5
	verif("des habitants apparaissent", pop.habitants.size() >= 3, "%d habitants" % pop.habitants.size())
	var proches: int = 0
	for h in pop.habitants:
		if h.global_position.distance_to(j.global_position) < 70.0:
			proches += 1
	# un habitant de test à 12 m pour vérifier la fuite à coup sûr
	var ht: Habitant = Habitant.new()
	ht.modele_path = Population.DOSSIER_PNJ + "homme_android_leger.glb"
	ht.sol = Callable(monde.get("zone"), "ground")
	var hp: Vector3 = j.global_position + Vector3(8.0, 0.0, 8.0)
	ht.position = Vector3(hp.x, float(monde.call("_sol", hp.x, hp.z)) + 0.1, hp.z)
	ht.abris = pop._abris_pres(Vector2(hp.x, hp.z), 70.0)
	var t_h: int = Time.get_ticks_usec()
	pop.add_child(ht)
	print("MESURE création d'un habitant : %.1f ms" % (float(Time.get_ticks_usec() - t_h) / 1000.0))
	pop.habitants.append(ht)
	await attendre(1.0)
	var y_h: float = ht.global_position.y
	verif("habitant posé au sol", absf(y_h - float(monde.call("_sol", ht.global_position.x, ht.global_position.z))) < 1.0, "y=%.2f" % y_h)
	await capture("%s_2_habitants" % carte)
	var nv: NavigationLocale = monde.get("nav")
	verif("carte de navigation prête", nv.pret and nv.nb_cuissons >= 1, "%d obstacles, cuisson %.0f ms" % [nv.obstacles.size(), nv.derniere_ms])
	var ch: PackedVector3Array = nv.chemin(j.global_position, j.global_position + Vector3(20.0, 0.0, 15.0))
	verif("un chemin est trouvé", ch.size() >= 2, "%d points" % ch.size())
	verif("bras de Patrick visibles avec l'AK", j._arme_ak != null and j._arme_ak.get_child_count() >= 4)
	# caméra troisième personne (genre GTA) puis retour à la première personne (genre Call of Duty)
	var t_av: int = Time.get_ticks_usec()
	j.regler_vue(true)
	print("MESURE création du corps de Patrick (3e personne) : %.1f ms" % (float(Time.get_ticks_usec() - t_av) / 1000.0))
	await attendre(0.6)
	var d_cam: float = j.cam.global_position.distance_to(j.global_position + Vector3(0.0, 1.6, 0.0))
	verif("3e personne : corps de Patrick visible, arme 1re personne cachée", j.avatar != null and j.avatar.visible and j.avatar.model != null and not j._pivot_arme.visible)
	verif("3e personne : caméra derrière l'épaule", d_cam > 0.4 and d_cam < 3.5, "%.2f m" % d_cam)
	var m_tps: int = j.munitions
	j.tirer()
	await attendre(0.15)
	verif("3e personne : le tir marche", j.munitions == m_tps - 1 and j.avatar.animator.current() != "")
	j.regler_vue(false)
	await attendre(0.2)
	verif("retour 1re personne", not j.avatar.visible and j._pivot_arme.visible and j.cam.position.distance_to(Vector3(0.0, 1.65, 0.0)) < 0.7)
	# 4. tirs du joueur -> fuite
	j.choisir_arme("ak")
	var mun0: int = j.munitions
	for i in 5:
		j.tirer()
		await attendre(0.12)
	verif("le tir consomme des balles", j.munitions == mun0 - 5, "%d -> %d" % [mun0, j.munitions])
	await attendre(1.5)
	var en_fuite: int = 0
	for h in pop.habitants:
		if is_instance_valid(h) and h.etat in [Habitant.Etat.SURSAUT, Habitant.Etat.FUITE, Habitant.Etat.CACHE]:
			en_fuite += 1
	verif("les habitants réagissent aux tirs", ht.etat != Habitant.Etat.CALME and en_fuite >= 1, "%d en alerte (habitant de test : état %d)" % [en_fuite, ht.etat])
	var d0: float = ht.global_position.distance_to(j.global_position)
	await attendre(4.0)
	verif("l'habitant de test s'est enfui ou caché", ht.etat == Habitant.Etat.CACHE or ht.global_position.distance_to(j.global_position) > d0 + 2.0,
		"état %d, distance %.1f -> %.1f" % [ht.etat, d0, ht.global_position.distance_to(j.global_position)])
	await capture("%s_3_fuite" % carte)
	# 5. recharge
	j.recharger()
	await attendre(2.6)
	verif("recharger remplit le chargeur", j.munitions == Joueur.CHARGEUR, "%d / réserve %d" % [j.munitions, j.reserve])
	# 6. soldats M23 : un groupe de test à 22 m devant
	var avant: Vector3 = -j.global_transform.basis.z
	var c: Vector3 = j.global_position + avant * 22.0
	var grp: Dictionary = {"id": "test", "centre": Vector3(c.x, 0.0, c.z), "nombre": 2, "actif": false}
	pop.groupes.append(grp)
	var t_us: int = Time.get_ticks_usec()
	pop._creer_groupe(grp)
	print("MESURE création de 2 soldats M23 : %.1f ms" % (float(Time.get_ticks_usec() - t_us) / 1000.0))
	var soldats: Array = pop.soldats.get("test", [])
	verif("un groupe M23 est créé", soldats.size() == 2)
	j.sante = 100000.0   # le test ne doit pas mourir sous les rafales pendant qu'il observe les soldats
	var t_us2: int = Time.get_ticks_usec()
	var grp2: Dictionary = {"id": "test2", "centre": Vector3(c.x + 3.0, 0.0, c.z), "nombre": 1, "actif": false}
	pop.groupes.append(grp2)
	pop._creer_groupe(grp2)
	print("MESURE création d'un 3e soldat (machine à états déjà construite) : %.1f ms" % (float(Time.get_ticks_usec() - t_us2) / 1000.0))
	await attendre(5.0)
	var s0: SoldatM23 = soldats[0]
	var id_s0: String = s0.id_soldat
	verif("le soldat est posé au sol", absf(s0.global_position.y - float(monde.call("_sol", s0.global_position.x, s0.global_position.z))) < 1.2, "y=%.2f" % s0.global_position.y)
	verif("le soldat repère le joueur", s0.etat == SoldatM23.Etat.COMBAT or s0.etat == SoldatM23.Etat.ALERTE, "état %d" % s0.etat)
	var couverts: int = 0
	var abris_proches: int = nv.abris_pres(Vector2(c.x, c.z), 22.0).size()
	for so in soldats:
		if (so as SoldatM23).phase in ["approche", "cache"] or ((so as SoldatM23).couvert != Vector3.INF):
			couverts += 1
	verif("les soldats cherchent un couvert (s'il y a des bâtiments)", abris_proches == 0 or couverts >= 1, "%d soldats au couvert, %d abris à 22 m" % [couverts, abris_proches])
	await capture("%s_4_soldats" % carte)
	j.sante = 100.0
	s0.recevoir_tir(500.0, s0.global_position + Vector3(0, 1.0, 0), j.global_position)
	await attendre(0.5)
	verif("le soldat touché meurt", s0.etat == SoldatM23.Etat.MORT and pop.morts.has(s0.id_soldat))
	verif("il laisse des munitions", (monde.get("munitions_au_sol") as Array).size() >= 1)
	var s1: SoldatM23 = soldats[1]
	s1.recevoir_tir(500.0, s1.global_position + Vector3(0, 1.0, 0), j.global_position)
	for s2 in pop.soldats.get("test2", []):
		(s2 as SoldatM23).recevoir_tir(500.0, (s2 as SoldatM23).global_position + Vector3(0, 1.0, 0), j.global_position)
	await attendre(0.5)
	# 7. dégâts et santé
	j.sante = 100.0
	j.recevoir_degats(30.0, Vector3.ZERO)
	verif("les dégâts baissent la santé", absf(j.sante - 70.0) < 0.01)
	await attendre(6.5)
	verif("la santé revient à l'abri", j.sante > 75.0, "%.1f" % j.sante)
	# 8. véhicule
	var vs: Dictionary = monde.get("vehicules")
	verif("la carte a des véhicules conduisibles", vs.size() > 0, "%d" % vs.size())
	if vs.size() > 0:
		var v: Vehicule = null
		var best: float = INF
		for vv in vs.values():
			var d: float = (vv as Vehicule).global_position.distance_to(j.global_position)
			if d < best:
				best = d
				v = vv
		var vp0: Vector3 = v.global_position
		j.global_position = v.point_sortie()
		for i in 300:
			(monde.get("streamer") as WorldStreamer).update_streaming(vp0)
		await attendre(0.5)
		monde.call("_chercher_action")
		verif("proposition « monter »", String(monde.get("_action")).begins_with("E : monter"), String(monde.get("_action")))
		monde.call("monter", v)
		verif("le joueur est au volant", monde.get("vehicule") == v)
		verif("conducteur visible dans le véhicule", v._chauffeur != null and v._chauffeur.visible)
		v.conducteur = false   # le test conduit à la place du clavier
		monde.call("_camera_vehicule", 0.016)
		var oeil: Vector3 = (monde.get("cam_vehicule") as Camera3D).global_position - v._chauffeur.global_position
		var oeil_h: float = Vector2(oeil.x, oeil.z).length()
		verif("caméra 1re personne au volant (yeux du conducteur)", oeil_h < 0.7 and oeil.y > 0.4 and oeil.y < 2.0, "écart horizontal %.2f m, hauteur %.2f m" % [oeil_h, oeil.y])
		for i in 180:
			v.conduire(1.0 / 60.0, 1.0, 0.25 if i > 90 else 0.0, false)
			await get_tree().physics_frame
			if OS.has_environment("TRACE_VEH") and i % 15 == 0:
				print("  conduite ", i, " pos ", v.global_position, " vit ", v.vitesse, " rot ", v.rotation)
		var dist: float = Vector2(v.global_position.x - vp0.x, v.global_position.z - vp0.z).length()
		var cols: Array = []
		for k in v.get_slide_collision_count():
			cols.append("%s %s" % [(v.get_slide_collision(k).get_collider() as Node).name, v.get_slide_collision(k).get_normal()])
		verif("le véhicule roule", dist > 5.0, "%.1f m, %s, vitesse %.1f, chocs %s" % [dist, v.modele, v.vitesse, cols])
		var gv: float = float(monde.call("_sol", v.global_position.x, v.global_position.z))
		verif("le véhicule reste sur le sol", absf(v.global_position.y - gv) < 1.5, "y=%.2f sol=%.2f" % [v.global_position.y, gv])
		await capture("%s_5_conduite" % carte)
		for i in 120:
			v.conduire(1.0 / 60.0, 0.0, 0.0, true)
			await get_tree().physics_frame
		monde.call("descendre")
		await attendre(0.5)
		verif("le conducteur disparaît quand on descend", v._chauffeur == null or not v._chauffeur.visible)
		verif("descendre du véhicule", monde.get("vehicule") == null and j.actif and j.global_position.distance_to(v.global_position) < 5.0,
			"vitesse %.1f, joueur %s, véhicule %s" % [v.vitesse, j.global_position, v.global_position])
	# 9. sauvegarde puis retour en arrière
	await attendre(0.5)
	var pos_sauve: Vector3 = j.global_position
	monde.call("sauvegarder", "test_auto", "Test")
	verif("fichier de sauvegarde écrit", not Partie.lire("test_auto").is_empty())
	j.global_position += Vector3(30.0, 5.0, 0.0)
	j.sante = 40.0
	await attendre(0.3)
	Partie.charger("test_auto")
	await attendre(1.0)
	verif("chargement : position retrouvée", j.global_position.distance_to(pos_sauve) < 1.5, "écart %.2f m (sauvé %s, chargé %s)" % [j.global_position.distance_to(pos_sauve), pos_sauve, j.global_position])
	verif("chargement : soldat mort reste mort", pop.morts.has(id_s0))
	verif("historique « revenir en arrière » non vide", Partie.liste("auto_").size() >= 1, "%d points" % Partie.liste("auto_").size())
	# 10. mort puis reprise au dernier point de sauvegarde
	j.recevoir_degats(500.0, Vector3.ZERO)
	await attendre(2.0)
	var pause: MenuPause = monde.get("pause")
	verif("mort : écran « Patrick est tombé »", j.est_mort and get_tree().paused and pause.visible)
	Partie.charger(String(Partie.liste("auto_")[0]["emplacement"]))
	await attendre(1.0)
	verif("reprise après la mort", not j.est_mort and not get_tree().paused and j.sante > 0.0)
	Partie.effacer("test_auto")
	# bilan
	var moy: float = 0.0
	for f in fps:
		moy += f
	moy /= maxf(1.0, float(fps.size()))
	print("FPS moyen pendant le test : %.1f (rendu logiciel, non représentatif)" % moy)
	print("BILAN %s %d/%d %s" % [carte, ok, total, ("" if echecs.is_empty() else "échecs : " + ", ".join(echecs))])
	get_tree().quit(0 if echecs.is_empty() else 1)
