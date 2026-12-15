class_name Vehicule
extends CharacterBody3D
## Véhicule conduisible (4x4, pick-up, taxi, moto, microbus, camion) : conduite « arcade » légère.
## Le corps glisse sur le sol (rayon vers le bas : terrain, routes, pont), s'incline selon la pente,
## et bute contre les bâtiments. Créé à partir des véhicules garés des cartes (groupe « vehicule_gare »).
## ZQSD/WASD : accélérer, freiner/reculer, tourner ; Espace : frein à main ; E : descendre.

## Commandes tactiles (joystick : gaz et volant, bouton de saut : frein).
var tactile_gaz: float = 0.0
var tactile_volant: float = 0.0
var tactile_frein: bool = false
var id_vehicule: String = ""
var modele: String = ""
var conducteur: bool = false
var vitesse: float = 0.0
var vitesse_max: float = 22.0      ## m/s (≈ 80 km/h)
var acceleration: float = 7.0
var braquage: float = 1.6
var empattement: float = 3.0
var taille: Vector3 = Vector3(2.0, 1.8, 4.5)
var deplace: bool = false          ## le joueur l'a déplacé (à sauvegarder)
var sol: Callable                  ## hauteur du terrain (x, z) : filet si le terrain n'est pas encore chargé sous le véhicule
var _cs: CollisionShape3D

## Transforme un véhicule garé (StaticBody3D ou Node3D d'une carte) en véhicule conduisible, au même endroit.
static func depuis_gare(n: Node3D, id: String) -> Vehicule:
	var v: Vehicule = Vehicule.new()
	v.id_vehicule = id
	v.modele = String(n.get_meta("modele", n.name))
	v.name = "Vehicule_" + id
	var xf: Transform3D = n.global_transform
	var parent: Node = n.get_parent()
	var boite: AABB = AABB()
	var premiere: bool = true
	for c in n.get_children():
		if c is CollisionShape3D:
			var cs: CollisionShape3D = c
			if cs.shape is BoxShape3D:
				var bb: AABB = AABB(cs.position - (cs.shape as BoxShape3D).size * 0.5, (cs.shape as BoxShape3D).size)
				boite = bb if premiere else boite.merge(bb)
				premiere = false
			continue
		n.remove_child(c)
		v.add_child(c)
	if premiere:
		boite = AABB(Vector3(-1.0, 0.0, -2.2), Vector3(2.0, 1.8, 4.4))
	v.taille = boite.size
	v._cs = CollisionShape3D.new()
	var sh: BoxShape3D = BoxShape3D.new()
	sh.size = Vector3(boite.size.x, maxf(0.6, boite.size.y - 0.4), boite.size.z)
	v._cs.shape = sh
	v._cs.position = boite.get_center() + Vector3(0.0, 0.2, 0.0)
	v.add_child(v._cs)
	if v.modele.contains("moto"):
		v.vitesse_max = 20.0
		v.braquage = 2.2
		v.empattement = 1.4
	elif v.modele.contains("camion") or v.modele.contains("microbus"):
		v.vitesse_max = 16.0
		v.acceleration = 4.5
		v.braquage = 1.1
		v.empattement = 4.5
	parent.remove_child(n)
	n.queue_free()
	parent.add_child(v)
	v.global_transform = xf
	return v

func _ready() -> void:
	add_to_group("vehicule")
	collision_layer = Joueur.COUCHE_VEHICULE
	collision_mask = Joueur.COUCHE_MONDE
	floor_snap_length = 1.0
	set_physics_process(false)   # garé : ne coûte rien

const MODELE_CONDUCTEUR: String = "res://ASSETS/models/characters/pnj/jeune_pere_android_leger.glb"   ## en attendant le modèle de Patrick civil
var _chauffeur: Node3D

func demarrer(oui: bool) -> void:
	conducteur = oui
	set_physics_process(true)
	_montrer_chauffeur(oui)

## Patrick assis au volant (visible depuis la caméra de poursuite).
func _montrer_chauffeur(oui: bool) -> void:
	if _chauffeur == null and oui and ResourceLoader.exists(MODELE_CONDUCTEUR):
		_chauffeur = (load(MODELE_CONDUCTEUR) as PackedScene).instantiate() as Node3D
		# le modèle importé contient des corps de collision (os) : on les retire, sinon ils bloquent le véhicule
		for co in _chauffeur.find_children("*", "CollisionObject3D", true, false):
			co.get_parent().remove_child(co)
			co.queue_free()
		add_child(_chauffeur)
		var moto: bool = modele.contains("moto")
		var grand: bool = modele.contains("camion") or modele.contains("microbus")
		# modèle tourné vers +Z comme le véhicule ; conduite à gauche : côté +X
		_chauffeur.position = Vector3(0.0 if moto else taille.x * 0.2, 0.62 if moto else (1.15 if grand else 0.5), taille.z * (-0.05 if moto else 0.12))
		var aps: Array[Node] = _chauffeur.find_children("*", "AnimationPlayer", true, false)
		if aps.size() > 0:
			var ap: AnimationPlayer = aps[0] as AnimationPlayer
			var a: String = "Assis_sol" if ap.has_animation("Assis_sol") else "Attente"
			ap.get_animation(a).loop_mode = Animation.LOOP_LINEAR
			ap.play(a)
	if _chauffeur != null:
		_chauffeur.visible = oui

## Yeux du conducteur (caméra à la première personne au volant) : os de la tête du conducteur, un peu en avant.
func oeil_conducteur() -> Vector3:
	var avant: Vector3 = global_transform.basis.z.normalized()
	if _chauffeur != null:
		var sks: Array[Node] = _chauffeur.find_children("*", "Skeleton3D", true, false)
		if sks.size() > 0:
			var sk: Skeleton3D = sks[0] as Skeleton3D
			var i: int = sk.find_bone("Head")
			if i >= 0:
				# voiture : un peu plus bas que la tête du conducteur assis (sinon on voit par-dessus le toit)
				var bas: float = 0.08 if modele.contains("moto") else -0.28
				return sk.to_global(sk.get_bone_global_pose(i).origin) + global_transform.basis.y * bas + avant * 0.2
	return to_global(Vector3(taille.x * 0.2, taille.y * 0.75, taille.z * 0.12))

## Position où le conducteur descend (côté gauche).
func point_sortie() -> Vector3:
	return global_position + global_transform.basis.x * (taille.x * 0.5 + 0.9) + Vector3(0.0, 0.3, 0.0)

func _physics_process(dt: float) -> void:
	var gaz: float = 0.0
	var dir: float = 0.0
	var frein: bool = false
	if conducteur:
		if Input.is_physical_key_pressed(KEY_W): gaz += 1.0
		if Input.is_physical_key_pressed(KEY_S): gaz -= 1.0
		if Input.is_physical_key_pressed(KEY_A): dir += 1.0
		if Input.is_physical_key_pressed(KEY_D): dir -= 1.0
		frein = Input.is_physical_key_pressed(KEY_SPACE) or tactile_frein
		gaz = clampf(gaz + tactile_gaz, -1.0, 1.0)
		dir = clampf(dir + tactile_volant, -1.0, 1.0)
	conduire(dt, gaz, dir, frein)

## Une étape de conduite (public : utilisé par les tests automatiques).
func conduire(dt: float, gaz: float, dir: float, frein: bool) -> void:
	if gaz > 0.0:
		vitesse += (acceleration if vitesse >= 0.0 else acceleration * 2.0) * gaz * dt
	elif gaz < 0.0:
		vitesse += (acceleration * 1.8 if vitesse > 0.0 else acceleration * 0.6) * gaz * dt
	else:
		vitesse = move_toward(vitesse, 0.0, 3.0 * dt)
	if frein:
		vitesse = move_toward(vitesse, 0.0, 14.0 * dt)
	vitesse = clampf(vitesse, -6.0, vitesse_max)
	if absf(vitesse) > 0.3:
		rotation.y += dir * braquage * dt * clampf(vitesse / 6.0, -1.0, 1.0) * (3.0 / empattement)
	var avant: Vector3 = -Basis(Vector3.UP, rotation.y).z
	# les modèles regardent vers +Z (comme les cartes les posent) : avant = +Z local
	avant = Basis(Vector3.UP, rotation.y).z
	velocity = avant * vitesse
	if not is_on_floor():
		velocity.y = -9.8
	else:
		velocity.y = -1.0
	move_and_slide()
	if get_slide_collision_count() > 0:
		for i in get_slide_collision_count():
			var c: KinematicCollision3D = get_slide_collision(i)
			var n: Vector3 = c.get_normal()
			if absf(n.y) < 0.5:
				# choc : on perd la part de vitesse qui va dans le mur (on peut longer un mur ou repartir en arrière)
				var dans_mur: float = -avant.dot(Vector3(n.x, 0.0, n.z).normalized()) * signf(vitesse)
				if dans_mur > 0.2:
					vitesse *= 1.0 - 0.8 * dans_mur
				break
	_poser_au_sol(dt)
	if absf(vitesse) > 0.5:
		deplace = true
	if not conducteur and absf(vitesse) < 0.05:
		vitesse = 0.0
		set_physics_process(false)

func _poser_au_sol(dt: float) -> void:
	var esp: PhysicsDirectSpaceState3D = get_world_3d().direct_space_state
	var b: Basis = Basis(Vector3.UP, rotation.y)
	var hl: float = taille.z * 0.4
	var pts: Array[Vector3] = [global_position + b.z * hl, global_position - b.z * hl]
	var hs: Array[float] = []
	for p in pts:
		var q: PhysicsRayQueryParameters3D = PhysicsRayQueryParameters3D.create(p + Vector3(0.0, 2.5, 0.0), p - Vector3(0.0, 6.0, 0.0))
		q.collision_mask = Joueur.COUCHE_MONDE
		q.exclude = [get_rid()]
		var r: Dictionary = esp.intersect_ray(q)
		if not r.is_empty():
			hs.append(float((r["position"] as Vector3).y))
		elif sol.is_valid():
			hs.append(float(sol.call(p.x, p.z)))
		else:
			hs.append(global_position.y)
	var pente: float = atan2(hs[0] - hs[1], hl * 2.0)
	rotation.x = lerpf(rotation.x, -pente, clampf(8.0 * dt, 0.0, 1.0))
	rotation.z = lerpf(rotation.z, 0.0, clampf(8.0 * dt, 0.0, 1.0))
	var h: float = (hs[0] + hs[1]) * 0.5
	if sol.is_valid():
		var g: float = float(sol.call(global_position.x, global_position.z))
		if global_position.y < g - 1.0:   # passé sous le terrain (pas encore chargé) : on remonte
			global_position.y = g + 0.2
			velocity.y = 0.0
	if global_position.y < h - 0.3 or global_position.y > h + 0.6:
		global_position.y = lerpf(global_position.y, h + 0.02, clampf(10.0 * dt, 0.0, 1.0))

func etat() -> Dictionary:
	return {"id": id_vehicule, "pos": [global_position.x, global_position.y, global_position.z], "yaw": rotation.y}

func appliquer(d: Dictionary) -> void:
	var p: Array = d.get("pos", [0.0, 0.0, 0.0])
	global_position = Vector3(float(p[0]), float(p[1]) + 0.1, float(p[2]))
	rotation = Vector3(0.0, float(d.get("yaw", rotation.y)), 0.0)
	vitesse = 0.0
	deplace = true
