class_name Habitant
extends CharacterBody3D
## Habitant (PNJ civil) qui vit dans la carte : marche dans son quartier, discute, attend.
## Quand il entend des tirs : sursaut / panique -> court s'abriter derrière le bâtiment le plus sûr (du côté opposé
## au tireur) -> se cache, s'accroupit ou pleure -> revient au calme 20 s après le dernier tir.
## Pas de navmesh (trop lourd sur une carte de 1 km pour un PC modeste) : guidage direct + contournement quand il bute.
## Adapté de pnj_civil.gd (galerie PNJ v5), mêmes noms d'animations.

enum Etat { CALME, SURSAUT, FUITE, CACHE, RETOUR, BLESSE }
const UNE_FOIS: Array[String] = ["Se_baisser", "Chute_face", "Se_relever"]
const PHRASES: Array[String] = [
	"Mbote ! Ozali malamu ?", "Habari ? Hapa kuko salama kidogo leo.", "Les gens disent que les M23 sont passés derrière la colline hier soir.",
	"Fais attention sur la route, il y a des barrières.", "Mon frère est parti à Goma, on n'a plus de nouvelles.",
	"Le marché a fermé tôt aujourd'hui.", "Tozali kobanga... on a peur, mais on reste.", "Les enfants ne vont plus à l'école depuis deux semaines.",
	"Si tu entends tirer, cache-toi derrière les maisons en dur.", "Asante, Mungu akubariki.", "On attend la distribution au camp.",
	"Il faut partir avant la nuit.",
]

var modele_path: String = ""
var enfant: bool = false
var age: bool = false
var nom_affiche: String = "Habitant"
var abris: PackedVector3Array = PackedVector3Array()   ## bâtiments proches : x, z, demi-taille
var sol: Callable                                       ## hauteur du terrain (x, z)
var nav: NavigationLocale                               ## carte de navigation autour du joueur (peut être nulle)
var chemin: PackedVector3Array = PackedVector3Array()
var i_chemin: int = 0
var etat: int = Etat.CALME
var ap: AnimationPlayer
var modele: Node3D
var maison: Vector3 = Vector3.ZERO
var but: Vector3 = Vector3.ZERO
var vitesse: float = 0.0
var danger: Vector3 = Vector3.ZERO
var rng: RandomNumberGenerator = RandomNumberGenerator.new()
var anim_courante: String = ""
var anim_calme: String = "Attente"
var horloge: float = 0.0
var t_dernier_tir: float = -100.0
var t_etat: float = 0.0
var t_controle: float = 0.0
var pos_controle: Vector3 = Vector3.ZERO
var detour: float = 0.0
var detour_signe: float = 1.0
var t_fuite: float = 0.0

func _ready() -> void:
	rng.randomize()
	add_to_group("habitant")
	collision_layer = Joueur.COUCHE_HABITANT
	collision_mask = Joueur.COUCHE_MONDE | Joueur.COUCHE_VEHICULE
	floor_snap_length = 0.5
	var col: CollisionShape3D = CollisionShape3D.new()
	var cap: CapsuleShape3D = CapsuleShape3D.new()
	cap.radius = 0.25
	cap.height = 1.0 if enfant else 1.65
	col.shape = cap
	col.position.y = cap.height * 0.5
	add_child(col)
	if modele_path != "" and ResourceLoader.exists(modele_path):
		modele = (load(modele_path) as PackedScene).instantiate() as Node3D
		# les .glb des PNJ contiennent un corps statique (couche « monde ») : il gênerait le déplacement et les tirs
		for co in modele.find_children("*", "CollisionObject3D", true, false):
			co.get_parent().remove_child(co)
			co.queue_free()
	else:
		modele = Node3D.new()
	add_child(modele)
	for g in modele.find_children("*", "GeometryInstance3D", true, false):
		var gi: GeometryInstance3D = g
		gi.visibility_range_end = 110.0     # au-delà, on ne dessine pas (PC modeste)
	var aps: Array[Node] = modele.find_children("*", "AnimationPlayer", true, false)
	if aps.size() > 0:
		ap = aps[0] as AnimationPlayer
		for a in ap.get_animation_list():
			ap.get_animation(a).loop_mode = Animation.LOOP_NONE if String(a) in UNE_FOIS else Animation.LOOP_LINEAR
	maison = global_position
	modele.rotation.y = rng.randf_range(0.0, TAU)
	_nouvelle_occupation()

func _joue(a: String, fondu: float = 0.25, v: float = 1.0) -> void:
	if ap == null:
		return
	if not ap.has_animation(a):
		a = "Attente"
	if anim_courante == a:
		return
	anim_courante = a
	ap.play(a, fondu, v)

# ---------------------------------------------------------------- vie calme
func _nouvelle_occupation() -> void:
	t_etat = rng.randf_range(5.0, 12.0)
	if rng.randf() < 0.5:
		_cible(maison + Vector3(rng.randf_range(-9.0, 9.0), 0.0, rng.randf_range(-9.0, 9.0)))
		vitesse = 0.8 if age else 1.15
		_joue("Marche_triste" if age else "Marche")
	else:
		vitesse = 0.0
		var choix: Array[String] = ["Attente", "Parler", "Parler", "Triste", "Faire_signe", "Attente"]
		if enfant:
			choix = ["Attente", "Triste", "Parler"]
		anim_calme = choix[rng.randi() % choix.size()]
		_joue(anim_calme)

## Le joueur lui parle (touche E) : renvoie une phrase. Pas d'audio pour l'instant.
func parler(depuis: Vector3) -> String:
	if etat == Etat.BLESSE:
		return "%s : « Aidez-moi... »" % nom_affiche
	if etat != Etat.CALME:
		return "%s : « Ils tirent ! Cache-toi ! »" % nom_affiche
	_regarde(depuis)
	vitesse = 0.0
	t_etat = 4.0
	_joue("Parler")
	return "%s : « %s »" % [nom_affiche, PHRASES[rng.randi() % PHRASES.size()]]

# ---------------------------------------------------------------- alerte
func entendre_tir(pos: Vector3, rayon: float) -> void:
	if etat == Etat.BLESSE or global_position.distance_to(pos) > rayon:
		return
	danger = pos
	t_dernier_tir = horloge
	if etat == Etat.CALME or etat == Etat.RETOUR:
		etat = Etat.SURSAUT
		vitesse = 0.0
		if global_position.distance_to(pos) < 10.0 and rng.randf() < 0.35:
			_joue("Se_baisser", 0.1)
			t_etat = rng.randf_range(0.5, 0.9)
		else:
			_joue("Panique" if rng.randf() < 0.6 else "Peur", 0.1, 1.3)
			t_etat = rng.randf_range(0.3, 0.8)
		_regarde(pos)
	elif etat == Etat.CACHE and not _cache_sur(global_position, pos):
		_fuir()   # le tireur a changé de côté

## Touché par une balle (ne meurt pas : blessé au sol). Le jeu affiche un avertissement au joueur.
func recevoir_tir(_degats: float, point: Vector3, depuis: Vector3) -> void:
	Effets.sang(get_tree().current_scene, point)
	if etat == Etat.BLESSE:
		return
	etat = Etat.BLESSE
	vitesse = 0.0
	_joue("Blesse_ventre" if rng.randf() < 0.5 else "Pleurer_sol", 0.15)
	var m: Node = get_tree().current_scene
	if m != null and m.has_method("civil_touche"):
		m.call("civil_touche", self, depuis)

func _cache_sur(p: Vector3, d: Vector3) -> bool:
	# sûr si un bâtiment est entre la position et le tireur
	for a in abris:
		var c: Vector2 = Vector2(a.x, a.y)
		var vers_moi: Vector2 = Vector2(p.x, p.z) - c
		var vers_tireur: Vector2 = Vector2(d.x, d.z) - c
		if vers_moi.length() < a.z + 3.0 and vers_moi.normalized().dot(vers_tireur.normalized()) < -0.4:
			return true
	return false

func _fuir() -> void:
	etat = Etat.FUITE
	t_fuite = 0.0
	t_controle = 0.0
	pos_controle = global_position
	var meilleur: Vector3 = Vector3.INF
	var score: float = INF
	var moi: Vector2 = Vector2(global_position.x, global_position.z)
	for a in abris:
		var c: Vector2 = Vector2(a.x, a.y)
		if moi.distance_to(c) > 45.0:
			continue
		var oppose: Vector2 = (c - Vector2(danger.x, danger.z)).normalized()
		var cachette: Vector2 = c + oppose * (a.z + 1.3)
		if cachette.distance_to(Vector2(danger.x, danger.z)) < 8.0:
			continue
		var vers_place: Vector2 = (cachette - moi).normalized()
		var vers_tireur: Vector2 = (Vector2(danger.x, danger.z) - moi).normalized()
		var s: float = moi.distance_to(cachette) + 12.0 * maxf(0.0, vers_place.dot(vers_tireur))
		if s < score:
			score = s
			meilleur = Vector3(cachette.x, 0.0, cachette.y)
	if meilleur == Vector3.INF:
		var loin: Vector3 = global_position + (global_position - danger).normalized() * 25.0
		meilleur = loin
	_cible(meilleur)
	vitesse = 2.0 if age else (3.0 if enfant else 3.4)
	var courses: Array[String] = ["Courir", "Courir", "Courir_2", "Fuir_bagage"]
	if age:
		courses = ["Marche_peur", "Boiter"]
	_joue(courses[rng.randi() % courses.size()], 0.15, 1.1)

## Nouvelle destination : chemin calculé sur la carte de navigation (sinon tout droit + contournement).
func _cible(p: Vector3) -> void:
	but = p
	chemin = PackedVector3Array()
	i_chemin = 0
	if nav != null and is_inside_tree():
		chemin = nav.chemin(global_position, p)
		if chemin.size() > 0:
			but = Vector3(chemin[-1].x, p.y, chemin[-1].z)   # point atteignable le plus proche
			i_chemin = 1 if chemin.size() > 1 else 0

func _regarde(p: Vector3) -> void:
	var d: Vector3 = p - global_position
	d.y = 0.0
	if d.length() > 0.01:
		modele.rotation.y = atan2(d.x, d.z)

# ---------------------------------------------------------------- boucle
func _physics_process(dt: float) -> void:
	horloge += dt
	t_etat -= dt
	match etat:
		Etat.CALME:
			if t_etat <= 0.0 or (vitesse > 0.0 and _arrive()):
				_nouvelle_occupation()
		Etat.SURSAUT:
			if t_etat <= 0.0:
				_fuir()
		Etat.FUITE:
			t_fuite += dt
			t_controle += dt
			if t_controle > 1.5:
				if global_position.distance_to(pos_controle) < 0.8:
					detour = 1.0   # bloqué (mur, coin, autre habitant) : on contourne puis on recalcule le chemin
					detour_signe = -detour_signe
					_cible(but)
				pos_controle = global_position
				t_controle = 0.0
			if _arrive() or t_fuite > 18.0:
				etat = Etat.CACHE
				vitesse = 0.0
				var r: float = rng.randf()
				var a: String = "Se_cacher"
				if enfant:
					a = "Pleurer_genoux" if r < 0.5 else "Se_cacher"
				elif r < 0.15:
					a = "Pleurer_sol"
				elif r < 0.3:
					a = "Pleurer_genoux"
				elif r < 0.4:
					a = "Assis_sol"
				_joue(a, 0.3)
				_regarde(danger)
		Etat.CACHE:
			if horloge - t_dernier_tir > 20.0:
				etat = Etat.RETOUR
				t_etat = 3.0
				_joue("Peur", 0.4)
		Etat.RETOUR:
			if t_etat <= 0.0:
				etat = Etat.CALME
				_cible(maison)
				vitesse = 0.9
				_joue("Marche_prudente")
				t_etat = 14.0
		Etat.BLESSE:
			pass
	var v: Vector3 = Vector3.ZERO
	if vitesse > 0.0 and etat != Etat.SURSAUT and etat != Etat.CACHE and etat != Etat.BLESSE and not _arrive():
		var vise: Vector3 = but
		if i_chemin < chemin.size():
			vise = chemin[i_chemin]
			if Vector2(vise.x - global_position.x, vise.z - global_position.z).length() < 0.6:
				i_chemin += 1
				if i_chemin < chemin.size():
					vise = chemin[i_chemin]
		var d: Vector3 = vise - global_position
		d.y = 0.0
		var dir: Vector3 = d.normalized()
		if detour > 0.0:
			detour -= dt
			dir = dir.rotated(Vector3.UP, detour_signe * 1.3)
		v = dir * vitesse
		modele.rotation.y = lerp_angle(modele.rotation.y, atan2(dir.x, dir.z), minf(1.0, dt * 8.0))
	elif etat == Etat.CALME and vitesse > 0.0:
		vitesse = 0.0
		_joue(anim_calme)
	velocity.x = v.x
	velocity.z = v.z
	if v.length() < 0.01 and is_on_floor():
		velocity = Vector3.ZERO   # immobile : pas de glissade
		return
	if not is_on_floor():
		velocity.y -= 9.8 * dt
	else:
		velocity.y = -0.3
	move_and_slide()
	if etat == Etat.CALME and get_slide_collision_count() > 0 and get_wall_normal() != Vector3.ZERO and t_etat < 4.0:
		_nouvelle_occupation()   # bute contre un mur en se promenant : autre occupation
	if sol.is_valid():
		var g: float = float(sol.call(global_position.x, global_position.z))
		if (not is_on_floor() and global_position.y < g - 0.3) or global_position.y < g - 2.0:
			global_position.y = g + 0.3
			velocity = Vector3.ZERO

func _arrive() -> bool:
	return Vector2(global_position.x - but.x, global_position.z - but.z).length() < 0.8
