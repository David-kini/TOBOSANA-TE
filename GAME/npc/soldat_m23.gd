class_name SoldatM23
extends Soldat
## Combattant du M23 (ennemi) : patrouille autour de son poste, repère le joueur (vue + bruit des tirs),
## se rapproche, tire par rafales, réagit quand il est touché, meurt. Tenue tirée parmi les 40 variantes (SoldatVariante).

signal tue(s: SoldatM23)

enum Etat { PATROUILLE, ALERTE, COMBAT, MORT }
var id_soldat: String = ""
var poste: Vector3 = Vector3.ZERO
var cible: Node3D                    ## le joueur (ou son véhicule)
var sol: Callable
var nav: NavigationLocale
## Couvert : point au flanc d'un bâtiment, côté joueur. Phases : "" (pas de couvert), "approche", "cache", "tir".
var couvert: Vector3 = Vector3.INF
var phase: String = ""
var _t_phase: float = 0.0
var _chemin: PackedVector3Array = PackedVector3Array()
var _i_chemin: int = 0
var _etat_cache: String = "Crouch"
var _t_sans_vue: float = 0.0
var hp: float = 100.0
var etat: int = Etat.PATROUILLE
var _but: Vector3 = Vector3.ZERO
var _t_pense: float = 0.0
var _t_attente: float = 0.0
var _derniere_vue: Vector3 = Vector3.ZERO
var _rafale: int = 0
var _t_tir: float = 0.0
var _voit: bool = false
var _t_alerte: float = 0.0
var _rng: RandomNumberGenerator = RandomNumberGenerator.new()
var _etat_tir: String = "CinematicAim"

func _ready() -> void:
	super._ready()
	add_to_group("ennemi")
	collision_layer = Joueur.COUCHE_ENNEMI
	collision_mask = Joueur.COUCHE_MONDE | Joueur.COUCHE_VEHICULE
	floor_snap_length = 0.5
	_rng.seed = hash(id_soldat)
	for g in model.find_children("*", "GeometryInstance3D", true, false):
		(g as GeometryInstance3D).visibility_range_end = 160.0
	if animator.has_hand_anims:
		_etat_tir = "debout_tir"
	if animator.player.has_animation("CoverLow"):
		_etat_cache = "CoverLow"
	elif animator.has_hand_anims:
		_etat_cache = "accroupi_arme"
	_vers_patrouille()

func _marche() -> String:
	return "MoveArme" if animator.has_armed_move else "Move"

func _vers_patrouille() -> void:
	etat = Etat.PATROUILLE
	_but = poste + Vector3(_rng.randf_range(-14.0, 14.0), 0.0, _rng.randf_range(-14.0, 14.0))
	_t_attente = 0.0
	animator.go(_marche())

## Entend un coup de feu (du joueur, ou d'un autre soldat qui a vu le joueur).
func entendre_tir(pos: Vector3, rayon: float) -> void:
	if etat == Etat.MORT or global_position.distance_to(pos) > rayon:
		return
	if etat == Etat.PATROUILLE:
		etat = Etat.ALERTE
		_derniere_vue = pos
		_t_alerte = 0.0

func recevoir_tir(degats: float, point: Vector3, depuis: Vector3) -> void:
	if etat == Etat.MORT:
		return
	var tete: bool = point.y > global_position.y + 1.45
	hp -= degats * (3.0 if tete else 1.0)
	Effets.sang(get_tree().current_scene, point)
	_derniere_vue = depuis
	if hp <= 0.0:
		mourir()
		return
	if etat == Etat.PATROUILLE:
		etat = Etat.ALERTE
	if _rng.randf() < 0.5:
		animator.go("HitReaction")

func mourir() -> void:
	etat = Etat.MORT
	hp = 0.0
	move_dir = Vector3.ZERO
	animator.go("Death")
	collision_layer = 0
	velocity = Vector3.ZERO
	tue.emit(self)

## Tombé sans animation (rechargement d'une sauvegarde où il était déjà mort) : non créé du tout par la population.

func _physics_process(dt: float) -> void:
	if etat == Etat.MORT:
		if not is_on_floor():
			velocity = Vector3(0.0, velocity.y - GRAVITY * dt, 0.0)
			move_and_slide()
		return
	_t_pense -= dt
	if _t_pense <= 0.0:
		_t_pense = 0.25
		_penser()
	match etat:
		Etat.PATROUILLE:
			var d: Vector3 = _but - global_position
			d.y = 0.0
			if d.length() < 1.0:
				move_dir = Vector3.ZERO
				_t_attente += dt
				if _t_attente > 3.0:
					_vers_patrouille()
			else:
				move_dir = d.normalized() * 1.25
		Etat.ALERTE:
			_t_alerte += dt
			var d2: Vector3 = _derniere_vue - global_position
			d2.y = 0.0
			if animator.current() != _marche():
				animator.go(_marche())
			move_dir = d2.normalized() * 3.2 if d2.length() > 6.0 else Vector3.ZERO
			if _t_alerte > 25.0:
				_vers_patrouille()
		Etat.COMBAT:
			_combat(dt)
	super._physics_process(dt)
	if sol.is_valid():
		var g: float = float(sol.call(global_position.x, global_position.z))
		if (not is_on_floor() and global_position.y < g - 0.3) or global_position.y < g - 2.0:
			global_position.y = g + 0.3
			velocity = Vector3.ZERO

## Combat : rejoindre un couvert (flanc d'un bâtiment), s'y cacher accroupi, sortir tirer une rafale, se recacher.
func _combat(dt: float) -> void:
	var vers: Vector3 = cible.global_position - global_position
	_t_phase -= dt
	match phase:
		"approche":
			if animator.current() != _marche():
				animator.go(_marche())
			if _suivre(couvert, 3.4) or _t_phase <= 0.0:
				phase = "cache"
				_t_phase = _rng.randf_range(1.2, 2.5)
				move_dir = Vector3.ZERO
			return
		"cache":
			move_dir = Vector3.ZERO
			rotation.y = lerp_angle(rotation.y, atan2(-vers.x, -vers.z), clampf(dt * 6.0, 0.0, 1.0))
			if animator.current() != _etat_cache and animator.current() != "HitReaction":
				animator.go(_etat_cache)
			if _t_phase <= 0.0:
				phase = "tir"
				_t_phase = _rng.randf_range(2.0, 3.5)
				_t_tir = 0.35
				_rafale = 0
			return
	# "tir" (au couvert ou à découvert)
	move_dir = Vector3.ZERO
	rotation.y = lerp_angle(rotation.y, atan2(-vers.x, -vers.z), clampf(dt * 6.0, 0.0, 1.0))
	if animator.current() != _etat_tir and animator.current() != "HitReaction":
		animator.go(_etat_tir)
	_t_tir -= dt
	if _t_tir <= 0.0 and _voit:
		_tirer()
	if phase == "tir" and _t_phase <= 0.0:
		phase = "cache"
		_t_phase = _rng.randf_range(1.5, 3.0)

## Suit le chemin de navigation vers p ; renvoie vrai à l'arrivée.
func _suivre(p: Vector3, v: float) -> bool:
	var vise: Vector3 = p
	if _i_chemin < _chemin.size():
		vise = _chemin[_i_chemin]
		if Vector2(vise.x - global_position.x, vise.z - global_position.z).length() < 0.6:
			_i_chemin += 1
	var d: Vector3 = vise - global_position
	d.y = 0.0
	if Vector2(p.x - global_position.x, p.z - global_position.z).length() < 0.8:
		move_dir = Vector3.ZERO
		return true
	move_dir = d.normalized() * v
	return false

## Cherche un couvert : flanc d'un bâtiment proche, à 10-60 m du joueur, pas plus loin que 22 m.
func _choisir_couvert() -> void:
	phase = "tir"
	_t_phase = 3.0
	if nav == null:
		return
	var moi: Vector2 = Vector2(global_position.x, global_position.z)
	var j: Vector2 = Vector2(cible.global_position.x, cible.global_position.z)
	var best: Vector2 = Vector2.INF
	var score: float = INF
	for b in nav.abris_pres(moi, 22.0):
		var c: Vector2 = Vector2(b.x, b.y)
		var vj: Vector2 = (j - c).normalized()
		for signe in [-1.0, 1.0]:
			var cote: Vector2 = vj.rotated(float(signe) * deg_to_rad(80.0))
			var p: Vector2 = c + cote * (b.z + 1.0)
			var dj: float = p.distance_to(j)
			if dj < 10.0 or dj > 60.0:
				continue
			var s: float = p.distance_to(moi) + 0.3 * absf(dj - 25.0)
			if s < score:
				score = s
				best = p
	if best == Vector2.INF or score > 30.0:
		return
	couvert = Vector3(best.x, float(sol.call(best.x, best.y)) if sol.is_valid() else global_position.y, best.y)
	_chemin = nav.chemin(global_position, couvert)
	_i_chemin = 1 if _chemin.size() > 1 else 0
	phase = "approche"
	_t_phase = 8.0

func _penser() -> void:
	if cible == null or not is_instance_valid(cible):
		return
	var tete: Vector3 = global_position + Vector3(0.0, 1.6, 0.0)
	var cp: Vector3 = cible.global_position + Vector3(0.0, 1.3, 0.0)
	var dist: float = tete.distance_to(cp)
	_voit = false
	if dist < 75.0:
		var avant: Vector3 = -global_transform.basis.z
		var vers: Vector3 = (cp - tete).normalized()
		var champ: bool = etat != Etat.PATROUILLE or avant.dot(vers) > 0.2 or dist < 10.0
		if champ and dist < (55.0 if etat == Etat.PATROUILLE else 75.0):
			var q: PhysicsRayQueryParameters3D = PhysicsRayQueryParameters3D.create(tete, cp)
			q.collision_mask = Joueur.COUCHE_MONDE
			_voit = get_world_3d().direct_space_state.intersect_ray(q).is_empty()
	if _voit:
		_t_sans_vue = 0.0
		_derniere_vue = cible.global_position
		if etat != Etat.COMBAT:
			etat = Etat.COMBAT
			_t_tir = _rng.randf_range(0.6, 1.4)   # temps de réaction
			_rafale = 0
			_choisir_couvert()
	elif etat == Etat.COMBAT:
		_t_sans_vue += 0.25
		# au couvert, on ne voit pas toujours le joueur : on n'abandonne qu'après 6 s sans le voir
		if phase == "" or _t_sans_vue > 6.0 or dist > 80.0:
			etat = Etat.ALERTE
			phase = ""
			_t_alerte = 0.0

func _tirer() -> void:
	var m: Node = get_tree().current_scene
	_rafale += 1
	_t_tir = 0.13 if _rafale < 3 else _rng.randf_range(1.0, 2.2)
	if _rafale >= 3:
		_rafale = 0
	if animator._flash != null:
		animator._flash_t = 0.06
	var depart: Vector3 = animator.muzzle.global_position if animator.muzzle != null else global_position + Vector3(0.0, 1.4, 0.0)
	var cp: Vector3 = cible.global_position + Vector3(0.0, 1.3, 0.0)
	var dist: float = depart.distance_to(cp)
	var chance: float = clampf(0.5 - dist / 140.0, 0.08, 0.5)
	if cible is Joueur:
		var j: Joueur = cible as Joueur
		if j.accroupi:
			chance *= 0.6
		if Vector2(j.velocity.x, j.velocity.z).length() > 5.0:
			chance *= 0.7
	else:
		chance *= 0.5   # dans un véhicule en mouvement
	var touche: bool = _rng.randf() < chance
	var fin: Vector3 = cp if touche else cp + Vector3(_rng.randf_range(-1.5, 1.5), _rng.randf_range(-0.8, 1.2), _rng.randf_range(-1.5, 1.5))
	Effets.trace(m, depart, fin, Color(1.0, 0.7, 0.4, 0.7))
	if m != null and m.has_method("ennemi_a_tire"):
		m.call("ennemi_a_tire", self, touche)

func etat_sauvegarde() -> Dictionary:
	return {"id": id_soldat, "hp": hp}
