extends CharacterBody3D
class_name PnjCivil
# Civil qui vit sa vie (marche, parle, attend) puis, quand il entend des tirs :
# sursaut / panique -> court vers l'abri libre le plus sûr (du côté opposé au tireur) -> se cache ou pleure
# -> revient au calme quand les tirs cessent.
enum Etat { CALME, SURSAUT, FUITE, CACHE, RETOUR }
const UNE_FOIS := ["Se_baisser", "Chute_face", "Se_relever"]

@export var modele_path := ""
@export var enfant := false
@export var age := false
var etat := Etat.CALME
var ap: AnimationPlayer
var modele: Node3D
var agent: NavigationAgent3D
var place: Node3D = null      # place d'abri réservée
var danger := Vector3.ZERO
var t_dernier_tir := -100.0
var t_etat := 0.0
var but := Vector3.ZERO
var vitesse := 0.0
var anim_calme := "Attente"
var maison := Vector3.ZERO
var rng := RandomNumberGenerator.new()
var anim_courante := ""
var horloge := 0.0
var skel: Skeleton3D
var main_d := -1
var objet: MeshInstance3D
var objet_anims := []
var t_fuite := 0.0
var pos_controle := Vector3.ZERO
var t_controle := 0.0
var dist_controle := INF
var blocages := 0

func _ready() -> void:
	rng.randomize()
	add_to_group("pnj")
	var col := CollisionShape3D.new(); var cap := CapsuleShape3D.new()
	cap.radius = 0.24; cap.height = 1.6 if not enfant else 1.0
	col.shape = cap; col.position.y = cap.height / 2; add_child(col)
	collision_layer = 2; collision_mask = 1
	modele = (load(modele_path) as PackedScene).instantiate(); add_child(modele)
	var aps := modele.find_children("*", "AnimationPlayer", true, false)
	if aps.size() > 0:
		ap = aps[0]
		for a in ap.get_animation_list():
			ap.get_animation(a).loop_mode = Animation.LOOP_NONE if a in UNE_FOIS else Animation.LOOP_LINEAR
	var sks := modele.find_children("*", "Skeleton3D", true, false)
	if sks.size() > 0:
		skel = sks[0]; main_d = skel.find_bone("RightHand")
	_objet()
	agent = NavigationAgent3D.new(); agent.radius = 0.3; agent.path_desired_distance = 0.5; agent.target_desired_distance = 0.4
	agent.avoidance_enabled = true; agent.max_speed = 4.5; add_child(agent)
	agent.velocity_computed.connect(_vitesse_evitee)
	maison = global_position
	_nouvelle_occupation()

func _objet() -> void:
	# objet tenu à la main droite : valise quand on fuit avec ses affaires, bidon jaune pour certains marcheurs
	if main_d < 0 or enfant: return
	objet = MeshInstance3D.new(); var bm := BoxMesh.new(); var m := StandardMaterial3D.new(); m.roughness = 0.8
	if rng.randf() < 0.5:
		bm.size = Vector3(0.16, 0.36, 0.26); m.albedo_color = Color(0.85, 0.72, 0.10); objet_anims = ["Marche", "Fuir_bagage"]
	else:
		bm.size = Vector3(0.16, 0.34, 0.46); m.albedo_color = Color(0.30, 0.20, 0.12); objet_anims = ["Fuir_bagage"]
	bm.material = m; objet.mesh = bm; objet.visible = false; add_child(objet)

func _process(_dt: float) -> void:
	if objet == null: return
	objet.visible = anim_courante in objet_anims
	if objet.visible:
		var h := skel.global_transform * skel.get_bone_global_pose(main_d).origin
		objet.global_transform = Transform3D(Basis(Vector3.UP, modele.rotation.y), h + Vector3(0, -0.2, 0))

func _joue(a: String, fondu := 0.25, vitesse_anim := 1.0) -> void:
	if ap == null: return
	if not ap.has_animation(a): a = "Attente"
	if anim_courante == a: return
	anim_courante = a
	ap.play(a, fondu, vitesse_anim)

# ---------------------------------------------------------------- vie calme
func _nouvelle_occupation() -> void:
	t_etat = rng.randf_range(4.0, 10.0)
	var r := rng.randf()
	if r < 0.45:
		var p := maison + Vector3(rng.randf_range(-7, 7), 0, rng.randf_range(-7, 7))
		p = NavigationServer3D.map_get_closest_point(get_world_3d().navigation_map, p)
		_aller(p, 1.1 if not age else 0.8)
		_joue("Marche" if not age else "Marche_triste")
	else:
		vitesse = 0.0
		var choix := ["Attente", "Parler", "Parler", "Triste", "Faire_signe", "Dispute"] if not enfant else ["Attente", "Triste", "Parler"]
		anim_calme = choix[rng.randi() % choix.size()]
		_joue(anim_calme)

func _aller(p: Vector3, v: float) -> void:
	agent.target_position = p; vitesse = v

# ---------------------------------------------------------------- alerte
func entendre_tir(pos: Vector3, rayon: float) -> void:
	if global_position.distance_to(pos) > rayon: return
	danger = pos
	t_dernier_tir = horloge
	if etat == Etat.CALME or etat == Etat.RETOUR:
		etat = Etat.SURSAUT
		vitesse = 0.0
		var proche := global_position.distance_to(pos) < 8.0
		# réaction différente selon la personne et la distance
		if proche and rng.randf() < 0.35:
			_joue("Se_baisser", 0.1)
			t_etat = rng.randf_range(0.6, 1.0)
		else:
			_joue("Panique" if rng.randf() < 0.6 else "Peur", 0.1, 1.3)
			t_etat = rng.randf_range(0.3, 0.9)
		_regarde(pos)
	elif etat == Etat.CACHE and place and not _place_sure(place, pos):
		_fuir()   # le tireur a changé de côté : changer d'abri

func _place_sure(pl: Node3D, d: Vector3) -> bool:
	var abri: Node3D = pl.get_parent()
	var cote := (pl.global_position - abri.global_position); cote.y = 0
	var vers := (abri.global_position - d); vers.y = 0
	return cote.normalized().dot(vers.normalized()) > 0.35

func _fuir() -> void:
	_liberer()
	var meilleur: Node3D = null; var score := INF
	for pl in get_tree().get_nodes_in_group("place_abri"):
		if pl.has_meta("pris"): continue
		if not _place_sure(pl, danger): continue
		var d: float = global_position.distance_to(pl.global_position)
		# éviter de passer près du tireur
		var vers_place: Vector3 = (pl.global_position - global_position).normalized()
		var vers_tireur := (danger - global_position).normalized()
		var s: float = d + 10.0 * max(0.0, vers_place.dot(vers_tireur))
		if s < score: score = s; meilleur = pl
	if meilleur == null:
		# repli : n'importe quelle place libre, la moins exposée et la plus proche
		for pl in get_tree().get_nodes_in_group("place_abri"):
			if pl.has_meta("pris"): continue
			var abri: Node3D = pl.get_parent()
			var cote: Vector3 = pl.global_position - abri.global_position; cote.y = 0
			var vers: Vector3 = abri.global_position - danger; vers.y = 0
			var expo: float = 1.0 - cote.normalized().dot(vers.normalized())
			var s2: float = global_position.distance_to(pl.global_position) + 6.0 * expo
			if s2 < score: score = s2; meilleur = pl
	if etat != Etat.FUITE: blocages = 0
	etat = Etat.FUITE
	t_fuite = 0.0; t_controle = 0.0; pos_controle = global_position; dist_controle = INF
	if meilleur:
		place = meilleur; place.set_meta("pris", self)
		_aller(place.global_position, 3.2 if not age else 2.0)
	else:   # aucun abri : s'éloigner du tireur
		var loin := global_position + (global_position - danger).normalized() * 15.0
		loin = NavigationServer3D.map_get_closest_point(get_world_3d().navigation_map, loin)
		_aller(loin, 3.2 if not age else 2.0)
	var courses := ["Courir", "Courir", "Courir_2"] if not age else ["Marche_peur", "Boiter"]
	if objet != null: courses = ["Fuir_bagage", "Fuir_bagage", "Courir"]
	_joue(courses[rng.randi() % courses.size()], 0.15, 1.1)

func _reste_chemin() -> float:
	# longueur du chemin qui reste (et pas la distance à vol d'oiseau, qui augmente quand on contourne une maison)
	var ch := agent.get_current_navigation_path()
	var i := agent.get_current_navigation_path_index()
	if ch.is_empty() or i >= ch.size(): return global_position.distance_to(agent.target_position)
	var d := global_position.distance_to(ch[i])
	for k in range(i, ch.size() - 1): d += ch[k].distance_to(ch[k + 1])
	return d

func _liberer() -> void:
	if place and place.has_meta("pris") and place.get_meta("pris") == self:
		place.remove_meta("pris")
	place = null

func _regarde(p: Vector3) -> void:
	var d := p - global_position; d.y = 0
	if d.length() > 0.01: modele.rotation.y = atan2(d.x, d.z)

func _vitesse_evitee(v: Vector3) -> void:
	velocity.x = v.x; velocity.z = v.z

# ---------------------------------------------------------------- boucle
func _physics_process(dt: float) -> void:
	horloge += dt
	if OS.has_environment("TRACE_PNJ") and Engine.get_physics_frames() % 30 == 0:
		print("T %.1f %s etat=%d pos=%s v=%s cible=%s vit=%.1f fini=%s" % [horloge, name, etat, global_position, velocity, agent.target_position, vitesse, agent.is_navigation_finished()])
	if global_position.y < -2.0:
		global_position = maison; velocity = Vector3.ZERO
	var now := horloge
	t_etat -= dt
	match etat:
		Etat.CALME:
			if t_etat <= 0.0 or (vitesse > 0 and agent.is_navigation_finished()):
				_nouvelle_occupation()
		Etat.SURSAUT:
			if t_etat <= 0.0: _fuir()
		Etat.FUITE:
			t_fuite += dt; t_controle += dt
			if t_controle > 2.0:
				# pas de progrès vers l'abri en 2 s (foule, coin de mur) : autre abri, puis se cacher sur place
				var reste := _reste_chemin()
				var progres := dist_controle - reste
				dist_controle = reste
				if progres < 1.0 or t_fuite > 20.0:
					blocages += 1
					if blocages == 1 and t_fuite < 20.0:
						var ancien := place
						_fuir()
						if ancien and place == ancien: agent.target_position = global_position
					else:
						agent.target_position = global_position
				t_controle = 0.0
			if agent.is_navigation_finished() or agent.target_position == global_position:
				etat = Etat.CACHE; vitesse = 0.0
				var r := rng.randf()
				var a := "Se_cacher"
				if enfant: a = "Pleurer_genoux" if r < 0.5 else "Se_cacher"
				elif r < 0.15: a = "Pleurer_sol"
				elif r < 0.3: a = "Pleurer_genoux"
				elif r < 0.4: a = "Assis_sol"
				_joue(a, 0.3)
				if place: _regarde(place.get_parent().global_position)
		Etat.CACHE:
			if now - t_dernier_tir > 20.0:
				etat = Etat.RETOUR; _liberer(); t_etat = 3.0
				_joue("Peur", 0.4)
		Etat.RETOUR:
			if t_etat <= 0.0:
				etat = Etat.CALME; _aller(maison, 0.9); _joue("Marche_prudente"); t_etat = 12.0
	# déplacement
	var v := Vector3.ZERO
	if vitesse > 0.0 and not agent.is_navigation_finished() and etat != Etat.SURSAUT and etat != Etat.CACHE:
		var nxt := agent.get_next_path_position()
		var d := nxt - global_position; d.y = 0
		if d.length() > 0.05:
			v = d.normalized() * vitesse
			var cible_rot := atan2(d.x, d.z)
			modele.rotation.y = lerp_angle(modele.rotation.y, cible_rot, min(1.0, dt * 8.0))
	elif etat == Etat.CALME and vitesse > 0.0:
		vitesse = 0.0; _joue(anim_calme)
	if agent.avoidance_enabled:
		agent.velocity = v
	else:
		velocity.x = v.x; velocity.z = v.z
	if etat == Etat.CACHE or etat == Etat.SURSAUT or (v.length() < 0.01 and etat != Etat.FUITE):
		# immobile : pas de simulation (évite qu'un corps arrêté glisse ou s'enfonce)
		velocity = Vector3.ZERO
		if global_position.y < 0.0: global_position.y = 0.0
		return
	if not is_on_floor(): velocity.y -= 9.8 * dt
	else: velocity.y = 0.0
	move_and_slide()
