extends Node3D
## LE JEU : une carte ouverte à explorer, avec Patrick (première personne), les habitants, les combattants du M23,
## les véhicules garés (on peut monter et conduire), les points de sauvegarde, le HUD et le menu pause.
## Reprend la construction des cartes de WORLD/player/forest_walk.gd (zones, streaming, ciel jour/nuit).
## Carte et lieu viennent de l'autoload Partie (menu principal / menu pause / sauvegarde).

const SAUVE_AUTO_S: float = 180.0      ## sauvegarde automatique toutes les 3 minutes
const NOMS_VEHICULES: Dictionary = {"vehicule_4x4_blanc": "le 4x4 blanc", "pickup_gris": "le pick-up", "taxi_break": "le taxi",
	"moto_125": "la moto", "microbus": "le minibus", "camion": "le camion"}

var carte_id: String = "kivunda"
var zone: Node3D
var streamer: WorldStreamer
var env: ForestEnvironment
var joueur: Joueur
var hud: Hud
var pause: MenuPause
var population: Population
var nav: NavigationLocale
var cam_vehicule: Camera3D
var vehicule: Vehicule = null        ## véhicule conduit (null = à pied)
var vehicules: Dictionary = {}       ## id -> Vehicule
var lieux: Array[Dictionary] = []
var drapeaux: Array[Dictionary] = [] ## {nom, pos: Vector3, t: float}
var munitions_au_sol: Array[Node3D] = []
var heure: float = 10.5
var temps_jeu: float = 0.0
var lieu_courant: String = ""
var pret: bool = false
var _chargement: CanvasLayer
var _t_auto: float = 0.0
var _t_action: float = 0.0
var _action: String = ""
var _cible_action: Node = null
var _image_pause: Image = null
var _civils_blesses: int = 0

func _ready() -> void:
	carte_id = Partie.carte
	heure = Partie.heure
	_ecran_chargement("Chargement : " + Partie.nom_carte(carte_id) + "…")
	await get_tree().process_frame
	await get_tree().process_frame
	_construire()

func _ecran_chargement(t: String) -> void:
	_chargement = CanvasLayer.new()
	_chargement.layer = 20
	var bg: ColorRect = ColorRect.new()
	bg.color = Color(0.05, 0.06, 0.05)
	bg.set_anchors_preset(Control.PRESET_FULL_RECT)
	_chargement.add_child(bg)
	var l: Label = Label.new()
	l.text = t + "\n\nConstruction de la carte (terrain, maisons, forêt)…"
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	l.set_anchors_preset(Control.PRESET_FULL_RECT)
	l.add_theme_font_size_override("font_size", 24)
	_chargement.add_child(l)
	add_child(_chargement)

# ------------------------------------------------------------------ construction
func _construire() -> void:
	var t0: int = Time.get_ticks_msec()
	match carte_id:
		"kivunda": zone = KivundaZone.new()
		"pinga": zone = PingaZone.new()
		"camps": zone = CampsZone.new()
		"goma": zone = GomaZone.new()
		"sud_kivu": zone = SudKivuZone.new()
		_: zone = MabilaPlanZone.new()
	add_child(zone)
	zone.call("setup", Partie.profil)
	streamer = zone.get("streamer") as WorldStreamer
	lieux = Lieux.de_carte(carte_id)
	var depart: Vector3 = zone.get("start_pos") as Vector3
	var yaw0: float = 0.0
	if Partie.a_charger.is_empty() and Partie.lieu != "":
		for l in lieux:
			if String(l["nom"]) == Partie.lieu:
				depart = Vector3(float(l["x"]) + 2.0, 0.0, float(l["z"]) + 2.0)
	elif not Partie.a_charger.is_empty():
		var p: Array = (Partie.a_charger.get("joueur", {}) as Dictionary).get("pos", [depart.x, 0.0, depart.z])
		depart = Vector3(float(p[0]), 0.0, float(p[2]))
	env = ForestEnvironment.new()
	env.open_land = carte_id != "mabila"
	add_child(env)
	env.setup(Partie.profil, heure)
	for i in 300:
		streamer.update_streaming(depart)
	zone.call("build_objects")
	if zone.has_method("set_night"):
		env.night_changed.connect(Callable(zone, "set_night"))
		env.set_time(heure)
	_vehicules_conduisibles()
	_poser_drapeaux()
	# joueur
	joueur = Joueur.new()
	joueur.avatar_leger = Partie.profil.begins_with("ANDROID") or Partie.profil == "PC_FORET_LEGERE"
	joueur.sol_secours = Callable(zone, "ground")
	add_child(joueur)
	joueur.global_position = Vector3(depart.x, _sol(depart.x, depart.z) + 1.0, depart.z)
	joueur.yaw = yaw0
	joueur.tir.connect(_joueur_a_tire)
	joueur.touche.connect(func(_d: float) -> void: hud.touche())
	joueur.mort.connect(_joueur_mort)
	cam_vehicule = Camera3D.new()
	cam_vehicule.far = 900.0
	cam_vehicule.fov = 70.0
	add_child(cam_vehicule)
	joueur.cam.current = true
	# carte de navigation légère autour du joueur
	nav = NavigationLocale.new()
	add_child(nav)
	nav.setup(zone, Callable(zone, "ground"))
	nav.cuire(depart)
	# habitants et soldats
	population = Population.new()
	population.nav = nav
	add_child(population)
	population.setup(carte_id, Callable(zone, "ground"), lieux)
	population.cible = joueur
	population.soldat_tue.connect(_soldat_tue)
	# interface
	hud = Hud.new()
	add_child(hud)
	var couche: CanvasLayer = CanvasLayer.new()
	couche.layer = 10
	couche.process_mode = Node.PROCESS_MODE_WHEN_PAUSED
	add_child(couche)
	pause = MenuPause.new()
	pause.monde = self
	couche.add_child(pause)
	_chargement.queue_free()
	pret = true
	print("Monde %s prêt en %d ms (%d véhicules, %d lieux)" % [carte_id, Time.get_ticks_msec() - t0, vehicules.size(), lieux.size()])
	if not Partie.a_charger.is_empty():
		appliquer_sauvegarde(Partie.a_charger)
		Partie.a_charger = {}
	else:
		lieu_courant = Partie.lieu if Partie.lieu != "" else "Entrée de la carte"
		for dr in drapeaux:
			if (dr["pos"] as Vector3).distance_to(joueur.global_position) < 20.0:
				dr["t"] = temps_jeu
		hud.message(Partie.nom_carte(carte_id), 5.0)
		await get_tree().create_timer(1.0).timeout
		sauvegarder_auto("Arrivée : " + lieu_courant)
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	# outils de test (dossier TESTS) : -- --autotest (vérifications) ou -- --photos=DOSSIER (captures d'écran)
	var outil: String = ""
	for a in OS.get_cmdline_user_args():
		if a == "--autotest":
			outil = "res://TESTS/monde_autotest.gd"
		elif a.begins_with("--photos="):
			outil = "res://TESTS/monde_photos.gd"
	if outil != "" and ResourceLoader.exists(outil):
		var t: Node = (load(outil) as GDScript).new()
		t.set("monde", self)
		add_child(t)

## Hauteur du sol praticable en (x, z) : rayon vers le bas qui part de `depuis` (par défaut 2,5 m au-dessus du terrain,
## donc SOUS les toits : on ne fait pas apparaître le joueur sur une case), sinon hauteur du terrain.
func _sol(x: float, z: float, depuis: float = NAN) -> float:
	var haut: float = depuis if not is_nan(depuis) else float(zone.call("ground", x, z)) + 2.5
	var q: PhysicsRayQueryParameters3D = PhysicsRayQueryParameters3D.create(Vector3(x, haut, z), Vector3(x, haut - 60.0, z))
	q.collision_mask = Joueur.COUCHE_MONDE
	var r: Dictionary = get_world_3d().direct_space_state.intersect_ray(q)
	if not r.is_empty():
		return float((r["position"] as Vector3).y)
	return float(zone.call("ground", x, z))

func _vehicules_conduisibles() -> void:
	var i: int = 0
	for n in get_tree().get_nodes_in_group("vehicule_gare"):
		var v: Vehicule = Vehicule.depuis_gare(n as Node3D, "v%d" % i)
		v.sol = Callable(zone, "ground")
		vehicules[v.id_vehicule] = v
		i += 1

## Points de sauvegarde : un drapeau vert et blanc à chaque lieu nommé (on sauvegarde en passant à côté).
func _poser_drapeaux() -> void:
	var mat_mat: StandardMaterial3D = StandardMaterial3D.new()
	mat_mat.albedo_color = Color(0.35, 0.3, 0.25)
	var mat_drap: StandardMaterial3D = StandardMaterial3D.new()
	mat_drap.albedo_color = Color(0.05, 0.55, 0.22)
	mat_drap.emission_enabled = true
	mat_drap.emission = Color(0.0, 0.25, 0.08)
	mat_drap.cull_mode = BaseMaterial3D.CULL_DISABLED
	for l in lieux:
		var x: float = float(l["x"]) + 3.5
		var z: float = float(l["z"]) - 3.5
		var y: float = float(zone.call("ground", x, z))
		var n: Node3D = Node3D.new()
		n.name = "PointDeSauvegarde"
		var mat: MeshInstance3D = MeshInstance3D.new()
		var cy: CylinderMesh = CylinderMesh.new()
		cy.top_radius = 0.04
		cy.bottom_radius = 0.05
		cy.height = 3.0
		cy.material = mat_mat
		mat.mesh = cy
		mat.position.y = 1.5
		n.add_child(mat)
		var dr: MeshInstance3D = MeshInstance3D.new()
		var q: QuadMesh = QuadMesh.new()
		q.size = Vector2(0.7, 0.42)
		q.material = mat_drap
		dr.mesh = q
		dr.position = Vector3(0.37, 2.72, 0.0)
		n.add_child(dr)
		var txt: Label3D = Label3D.new()
		txt.text = "Point de sauvegarde\n" + String(l["nom"])
		txt.font_size = 40
		txt.pixel_size = 0.006
		txt.outline_size = 8
		txt.billboard = BaseMaterial3D.BILLBOARD_ENABLED
		txt.position = Vector3(0.0, 3.35, 0.0)
		txt.visibility_range_end = 25.0
		n.add_child(txt)
		add_child(n)
		n.global_position = Vector3(x, y, z)
		drapeaux.append({"nom": String(l["nom"]), "pos": Vector3(x, y, z), "t": -999.0})

# ------------------------------------------------------------------ boucle
func _process(dt: float) -> void:
	if not pret:
		return
	temps_jeu += dt
	heure = env.hour
	var pos: Vector3 = vehicule.global_position if vehicule != null else joueur.global_position
	streamer.update_streaming(pos)
	population.maj(pos, dt)
	nav.maj(pos)
	if vehicule != null:
		_camera_vehicule(dt)
	# points de sauvegarde
	for d in drapeaux:
		if (d["pos"] as Vector3).distance_to(pos) < 7.0 and temps_jeu - float(d["t"]) > 60.0:
			d["t"] = temps_jeu
			lieu_courant = String(d["nom"])
			sauvegarder_auto("Point de sauvegarde : " + lieu_courant)
	_t_auto += dt
	if _t_auto > SAUVE_AUTO_S and not joueur.est_mort and joueur.temps_depuis_coup() > 8.0:
		sauvegarder_auto("Sauvegarde automatique")
	# munitions ramassées
	for m in munitions_au_sol.duplicate():
		if not is_instance_valid(m):
			munitions_au_sol.erase(m)
		elif vehicule == null and m.global_position.distance_to(joueur.global_position) < 1.8:
			joueur.ramasser_munitions(30)
			hud.message("+30 balles")
			munitions_au_sol.erase(m)
			m.queue_free()
	_t_action -= dt
	if _t_action <= 0.0:
		_t_action = 0.15
		_chercher_action()
	hud.maj(joueur, vehicule, _texte_lieu(), heure, _action)

func _texte_lieu() -> String:
	return "%s\n%s" % [Partie.nom_court(carte_id), lieu_courant]

func _chercher_action() -> void:
	_cible_action = null
	_action = ""
	if vehicule != null:
		_action = "E : descendre" if absf(vehicule.vitesse) < 3.0 else ""
		return
	var best: float = 4.5
	for v in vehicules.values():
		var vv: Vehicule = v
		var d: float = vv.global_position.distance_to(joueur.global_position)
		if d < best:
			best = d
			_cible_action = vv
			_action = "E : monter dans " + String(NOMS_VEHICULES.get(vv.modele, "le véhicule"))
	for h in population.habitants:
		if is_instance_valid(h):
			var d2: float = h.global_position.distance_to(joueur.global_position)
			if d2 < minf(best, 2.6):
				best = d2
				_cible_action = h
				_action = "E : parler (" + h.nom_affiche + ")"

func _unhandled_input(e: InputEvent) -> void:
	if not pret or not (e is InputEventKey) or not e.pressed or e.echo:
		return
	var k: Key = (e as InputEventKey).physical_keycode
	match k:
		KEY_ESCAPE:
			ouvrir_pause()
		KEY_E:
			interagir()
		KEY_V:
			if vehicule != null:   # à pied, c'est le Joueur qui gère la touche
				joueur.regler_vue(not joueur.vue_tps)
				Partie.vue = "tps" if joueur.vue_tps else "fps"
				Partie.ecrire_options()
		KEY_F5:
			sauvegarder("rapide", "Sauvegarde rapide")
		KEY_F8:
			if not Partie.charger("rapide"):
				hud.message("Aucune sauvegarde rapide (F5 pour en faire une)")
		KEY_F3:
			env.set_time(fposmod(env.hour + (-1.0 if (e as InputEventKey).shift_pressed else 1.0), 24.0))
		KEY_F4:
			env.cycle_minutes = 0.0 if env.cycle_minutes > 0.0 else 20.0
			hud.message("Cycle jour/nuit : " + ("20 min par jour" if env.cycle_minutes > 0.0 else "arrêté"))

func interagir() -> void:
	if vehicule != null:
		descendre()
		return
	if _cible_action is Vehicule:
		monter(_cible_action as Vehicule)
	elif _cible_action is Habitant:
		hud.dialogue((_cible_action as Habitant).parler(joueur.global_position))

# ------------------------------------------------------------------ véhicules
func monter(v: Vehicule) -> void:
	for i in 40:
		streamer.update_streaming(v.global_position)
	vehicule = v
	v.demarrer(true)
	joueur.actif = false
	joueur.visible = false
	joueur.process_mode = Node.PROCESS_MODE_DISABLED
	joueur.get_node_or_null(".")
	cam_vehicule.current = true
	cam_vehicule.global_position = v.global_position + Vector3(0.0, 4.0, 0.0) - Basis(Vector3.UP, v.rotation.y).z * 8.0
	population.definir_cible(v)
	hud.message("Au volant de " + String(NOMS_VEHICULES.get(v.modele, "véhicule")) + " — ZQSD conduire, Espace freiner, E descendre")

func descendre() -> void:
	if vehicule == null or absf(vehicule.vitesse) > 3.0:
		return
	var v: Vehicule = vehicule
	v.demarrer(false)
	vehicule = null
	var p: Vector3 = v.point_sortie()
	joueur.process_mode = Node.PROCESS_MODE_INHERIT
	joueur.global_position = Vector3(p.x, _sol(p.x, p.z, v.global_position.y + 2.0) + 0.3, p.z)
	joueur.velocity = Vector3.ZERO
	joueur.yaw = v.rotation.y + PI
	joueur.visible = true
	joueur.actif = true
	joueur.cam.current = true
	population.definir_cible(joueur)

func _camera_vehicule(dt: float) -> void:
	if not joueur.vue_tps:
		# première personne : les yeux du conducteur, regard vers l'avant du véhicule (+Z)
		var oeil: Vector3 = vehicule.oeil_conducteur()
		var avant: Vector3 = vehicule.global_transform.basis.z.normalized()
		cam_vehicule.global_position = oeil
		cam_vehicule.look_at(oeil + avant * 10.0 - vehicule.global_transform.basis.y * 0.9, vehicule.global_transform.basis.y)
		cam_vehicule.near = 0.08
		return
	cam_vehicule.near = 0.05
	var b: Basis = Basis(Vector3.UP, vehicule.rotation.y)
	var recul: float = 5.0 if vehicule.modele.contains("moto") else 8.5
	var voulu: Vector3 = vehicule.global_position - b.z * recul + Vector3(0.0, 3.2, 0.0)
	cam_vehicule.global_position = cam_vehicule.global_position.lerp(voulu, clampf(dt * 5.0, 0.0, 1.0))
	cam_vehicule.look_at(vehicule.global_position + Vector3(0.0, 1.4, 0.0) + b.z * 4.0, Vector3.UP)

# ------------------------------------------------------------------ combat
func _joueur_a_tire(pos: Vector3) -> void:
	population.coup_de_feu(pos)

func ennemi_a_tire(s: SoldatM23, touche: bool) -> void:
	population.coup_de_feu(s.global_position)
	if not touche or joueur.est_mort:
		return
	var deg: float = randf_range(7.0, 12.0)
	if vehicule != null:
		deg *= 0.5
	joueur.recevoir_degats(deg, s.global_position)

func civil_touche(_h: Habitant, depuis: Vector3) -> void:
	if depuis.distance_to(joueur.global_position) < 3.0:
		_civils_blesses += 1
		hud.message("Attention : tu as blessé un civil !", 4.0)

func _soldat_tue(s: SoldatM23) -> void:
	hud.message("Combattant M23 neutralisé")
	var b: MeshInstance3D = MeshInstance3D.new()
	var bm: BoxMesh = BoxMesh.new()
	bm.size = Vector3(0.35, 0.12, 0.2)
	var m: StandardMaterial3D = StandardMaterial3D.new()
	m.albedo_color = Color(0.3, 0.33, 0.2)
	m.emission_enabled = true
	m.emission = Color(0.25, 0.25, 0.05)
	bm.material = m
	b.mesh = bm
	add_child(b)
	b.global_position = s.global_position + s.global_transform.basis.x * 0.8 + Vector3(0.0, 0.1, 0.0)
	munitions_au_sol.append(b)

func _joueur_mort() -> void:
	if vehicule != null:
		vehicule.demarrer(false)
	await get_tree().create_timer(1.2).timeout
	get_tree().paused = true
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	hud.visible_hud(false)
	pause.ouvrir_mort()

# ------------------------------------------------------------------ pause
func ouvrir_pause() -> void:
	if joueur.est_mort:
		return
	_image_pause = _capture()
	get_tree().paused = true
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	pause.ouvrir()

func reprendre() -> void:
	pause.fermer()
	get_tree().paused = false
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED

func recommencer_carte() -> void:
	Partie.aller(carte_id, "")

# ------------------------------------------------------------------ sauvegardes
func _capture() -> Image:
	if DisplayServer.get_name() == "headless":
		return null
	var img: Image = get_viewport().get_texture().get_image()
	if img == null or img.is_empty():
		return null
	img.resize(256, 144, Image.INTERPOLATE_BILINEAR)
	return img

func etat_pour_sauvegarde(nom: String) -> Dictionary:
	var vs: Array = []
	for v in vehicules.values():
		var vv: Vehicule = v
		if vv.deplace:
			vs.append(vv.etat())
	return {"nom": nom, "carte": carte_id, "lieu": lieu_courant, "heure": env.hour, "temps_jeu": temps_jeu,
		"joueur": joueur.etat(), "vehicules": vs, "en_vehicule": vehicule.id_vehicule if vehicule != null else "",
		"soldats_morts": population.morts.keys(), "civils_blesses": _civils_blesses}

func sauvegarder(emplacement: String, nom: String) -> void:
	if not pret or joueur.est_mort:
		return
	var img: Image = _image_pause if get_tree().paused and _image_pause != null else _capture()
	var titre: String = "%s — %s" % [nom, lieu_courant]
	if Partie.ecrire(emplacement, etat_pour_sauvegarde(titre), img):
		hud.message("Partie sauvegardée")

func sauvegarder_auto(nom: String) -> void:
	if not pret or joueur.est_mort:
		return
	_t_auto = 0.0
	Partie.ecrire_auto(etat_pour_sauvegarde(nom), _capture())
	hud.message(nom)

## Applique une sauvegarde de CETTE carte sans la reconstruire (retour en arrière rapide).
func appliquer_sauvegarde(d: Dictionary) -> void:
	pause.fermer()
	hud.visible_hud(true)
	if vehicule != null:
		vehicule.demarrer(false)
		vehicule = null
	population.vider()
	population.morts.clear()
	for sid in d.get("soldats_morts", []):
		population.morts[String(sid)] = true
	for m in munitions_au_sol:
		if is_instance_valid(m):
			m.queue_free()
	munitions_au_sol.clear()
	for vd in d.get("vehicules", []):
		var vdd: Dictionary = vd
		var v: Vehicule = vehicules.get(String(vdd.get("id", "")), null) as Vehicule
		if v != null:
			v.appliquer(vdd)
	var jd: Dictionary = d.get("joueur", {})
	var p: Array = jd.get("pos", [0.0, 0.0, 0.0])
	var cible: Vector3 = Vector3(float(p[0]), float(p[1]), float(p[2]))
	for i in 300:
		streamer.update_streaming(cible)
	joueur.process_mode = Node.PROCESS_MODE_INHERIT
	joueur.visible = true
	joueur.actif = true
	joueur.appliquer(jd)
	joueur.cam.current = true
	population.definir_cible(joueur)
	env.set_time(float(d.get("heure", env.hour)))
	temps_jeu = float(d.get("temps_jeu", temps_jeu))
	lieu_courant = String(d.get("lieu", lieu_courant))
	_civils_blesses = int(d.get("civils_blesses", 0))
	for dr in drapeaux:
		dr["t"] = temps_jeu   # pas de nouvelle sauvegarde immédiate au drapeau où l'on réapparaît
	_t_auto = 0.0
	var ev: String = String(d.get("en_vehicule", ""))
	if ev != "" and vehicules.has(ev):
		monter(vehicules[ev] as Vehicule)
	get_tree().paused = false
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	hud.message("Chargé : " + String(d.get("nom", "")))
