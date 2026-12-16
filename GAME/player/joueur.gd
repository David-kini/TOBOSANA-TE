class_name Joueur
extends CharacterBody3D
## Patrick, à la première personne : marcher, courir, sauter, s'accroupir, tirer (AK), machette, recharger, santé.
## ZQSD/WASD (touches physiques : marche en AZERTY et QWERTY), Maj courir, Espace sauter, C s'accroupir,
## clic gauche tirer, clic droit viser, R recharger, 1 / 2 / molette changer d'arme.

signal tir(origine: Vector3)            ## un coup de feu (les habitants et les soldats l'entendent)
signal touche(degats: float)
signal mort()

const MARCHE: float = 4.2
const COURSE: float = 7.8
const ACCROUPI: float = 2.0
const GRAVITE: float = 20.0
const SANTE_MAX: float = 100.0
const CHARGEUR: int = 30
const COUCHE_MONDE: int = 1
const COUCHE_JOUEUR: int = 2
const COUCHE_HABITANT: int = 4
const COUCHE_ENNEMI: int = 8
const COUCHE_VEHICULE: int = 16

var cam: Camera3D
var yaw: float = 0.0
var pitch: float = 0.0
var sante: float = SANTE_MAX
var munitions: int = CHARGEUR        ## dans le chargeur
var reserve: int = 120               ## balles de réserve
var arme: String = "ak"              ## "ak" ou "machette"
var accroupi: bool = false
var vise: bool = false
var actif: bool = true               ## faux pendant la conduite, la pause ou la mort
var est_mort: bool = false
var sol_secours: Callable            ## hauteur du terrain (x, z) : filet de sécurité si on passe sous le sol
var _cadence: float = 0.0
var _recharge: float = 0.0
var _dernier_coup: float = 100.0
var _recul: float = 0.0
var _balancement: float = 0.0
var _arme_ak: Node3D
var _arme_machette: Node3D
var _pivot_arme: Node3D
var _flash: OmniLight3D
var _flash_mesh: MeshInstance3D
var _flash_t: float = 0.0
var _coup_machette: float = 0.0
var _cs: CollisionShape3D
## Vue : première personne (genre Call of Duty) ou troisième personne derrière l'épaule (genre GTA). Touche V.
var vue_tps: bool = false
var avatar: AvatarPatrick                ## corps de Patrick (créé au premier passage en troisième personne)
var avatar_leger: bool = true            ## modèle Android léger (PC modeste) ou Android normal
## Vue à la 1re personne : le vrai corps de Patrick (même modèle que la 3e personne : chemise à carreaux, mains,
## AK tenu à deux mains), accroché à la caméra. La tête est derrière la caméra, on ne voit que les bras et l'arme.
var bras_fps: AvatarPatrick
var bras_fps_actif: bool = true
var _tete_cachee: TeteCachee          ## faux : anciens bras simplifiés (tests de comparaison)
const BRAS_DECALAGE: Vector3 = Vector3(0.0, -1.56, 0.25)
const BRAS_DECALAGE_MACHETTE: Vector3 = Vector3(0.06, -1.46, 0.16)   ## position du corps par rapport à la caméra
## Commandes tactiles (GAME/ui/commandes_tactiles.gd) : elles s'ajoutent au clavier et à la souris.
var tactile_dir: Vector2 = Vector2.ZERO  ## joystick (x droite, y arrière), longueur 0..1
var tactile_tir: bool = false
var tactile_vise: bool = false
var tactile_course: bool = false
var tactile_saut: bool = false
const EPAULE: float = 0.62               ## décalage de la caméra vers la droite en troisième personne
const RECUL_TPS: float = 2.6
const RECUL_VISEE: float = 1.3
var _recul_cam: float = RECUL_TPS

func _ready() -> void:
	collision_layer = COUCHE_JOUEUR
	collision_mask = COUCHE_MONDE | COUCHE_ENNEMI | COUCHE_VEHICULE | COUCHE_HABITANT
	floor_snap_length = 0.4
	floor_max_angle = deg_to_rad(50.0)
	_cs = CollisionShape3D.new()
	var cap: CapsuleShape3D = CapsuleShape3D.new()
	cap.radius = 0.33
	cap.height = 1.8
	_cs.shape = cap
	_cs.position.y = 0.9
	add_child(_cs)
	cam = Camera3D.new()
	cam.position.y = 1.65
	cam.fov = 75.0
	cam.near = 0.04
	cam.far = float(Partie.reglage("camera_loin", 900.0))
	add_child(cam)
	_pivot_arme = Node3D.new()
	cam.add_child(_pivot_arme)
	_arme_ak = _charger_modele("res://ASSETS/models/armes/fusil/fusil_ak_detaille.glb")
	if _arme_ak != null:
		_arme_ak.position = Vector3(0.16, -0.21, -0.36)
		_arme_ak.scale = Vector3.ONE * 0.62   # vue à la 1re personne : arme réduite (sinon elle mange un tiers de l'écran)
		_pivot_arme.add_child(_arme_ak)
		# bras de Patrick (civil : chemise) : main droite sur la poignée, main gauche sous le garde-main
		_bras(_arme_ak, Vector3(0.0, -0.06, 0.03), Vector3(0.10, -0.42, 0.50))
		_bras(_arme_ak, Vector3(-0.01, -0.05, -0.34), Vector3(-0.34, -0.42, 0.05))
	_arme_machette = _charger_modele("res://ASSETS/models/armes/machette/machette_legere.glb")
	if _arme_machette != null:
		_arme_machette.position = Vector3(0.22, -0.24, -0.40)
		_arme_machette.scale = Vector3.ONE * 0.8
		_arme_machette.rotation = Vector3(deg_to_rad(-20.0), deg_to_rad(10.0), 0.0)
		_pivot_arme.add_child(_arme_machette)
		_bras(_arme_machette, Vector3(0.0, -0.02, 0.06), Vector3(0.06, -0.40, 0.45))
	_flash = OmniLight3D.new()
	_flash.light_color = Color(1.0, 0.75, 0.4)
	_flash.omni_range = 5.0
	_flash.light_energy = 0.0
	_flash.position = Vector3(0.16, -0.16, -0.75)
	cam.add_child(_flash)
	_flash_mesh = MeshInstance3D.new()
	var q: QuadMesh = QuadMesh.new()
	q.size = Vector2(0.16, 0.16)
	var m: StandardMaterial3D = StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.albedo_color = Color(1.0, 0.8, 0.35)
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
	q.material = m
	_flash_mesh.mesh = q
	_flash_mesh.position = Vector3(0.16, -0.16, -0.75)
	_flash_mesh.visible = false
	cam.add_child(_flash_mesh)
	choisir_arme(arme)
	regler_vue(Partie.vue == "tps")
	_construire_bras_fps.call_deferred()

## Pose fixe du haut du corps : AK épaulé (pose de tir) ou machette en garde. Le balancement de la marche,
## le recul et la visée viennent du pivot de l'arme (_animer_arme).
func _poser_bras_fps() -> void:
	var an: CharacterAnimator = bras_fps.animator
	if an == null:
		return
	# machette : même pose du bras droit que l'AK (main à hauteur d'épaule, lame vers l'avant), bras gauche au repos
	var voulu: String = "debout_tir"
	if not an.player.has_animation(voulu):
		voulu = an.ready_state(false)
	if an.current() != voulu:
		an.go(voulu)
	bras_fps.position = BRAS_DECALAGE_MACHETTE if arme == "machette" else BRAS_DECALAGE
	if _tete_cachee != null:   # machette à une main : le bras gauche, au repos, passerait devant la caméra
		_tete_cachee.bras_gauche = arme == "machette"

## Corps de Patrick pour la vue à la 1re personne (créé après _ready : le monde règle avatar_leger avant).
func _construire_bras_fps() -> void:
	if not bras_fps_actif or bras_fps != null:
		return
	bras_fps = AvatarPatrick.new()
	bras_fps.name = "BrasPatrick"
	_pivot_arme.add_child(bras_fps)
	bras_fps.construire(Partie.profil == "WEB")   # vu de tout près : modèle normal (mains plus fines), un seul personnage donc peu coûteux
	if bras_fps.model == null:
		bras_fps.queue_free()
		bras_fps = null
		return
	bras_fps.position = BRAS_DECALAGE
	var sk: Skeleton3D = bras_fps.model.find_children("*", "Skeleton3D", true, false)[0] if not bras_fps.model.find_children("*", "Skeleton3D", true, false).is_empty() else null
	if sk != null:   # tête réduite à rien après l'animation : la caméra est à sa place
		_tete_cachee = TeteCachee.new()
		_tete_cachee.name = "TeteCachee"
		sk.add_child(_tete_cachee)
	for gi in bras_fps.find_children("*", "GeometryInstance3D", true, false):
		(gi as GeometryInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		(gi as GeometryInstance3D).extra_cull_margin = 2.0
	bras_fps.choisir_arme(arme)
	_poser_bras_fps()
	for n in [_arme_ak, _arme_machette]:   # l'arme tenue par le modèle remplace l'arme seule et les bras simplifiés
		if n != null:
			n.visible = false
			n.process_mode = Node.PROCESS_MODE_DISABLED

## Bascule première / troisième personne.
func regler_vue(tps: bool) -> void:
	vue_tps = tps
	if tps and avatar == null:
		avatar = AvatarPatrick.new()
		avatar.name = "AvatarPatrick"
		add_child(avatar)
		avatar.construire(avatar_leger)
		avatar.choisir_arme(arme)
		if est_mort:
			avatar.mourir()
	if avatar != null:
		avatar.visible = tps
		avatar.process_mode = Node.PROCESS_MODE_INHERIT if tps else Node.PROCESS_MODE_DISABLED
	_pivot_arme.visible = not tps
	if not tps:
		cam.position = Vector3(0.0, 1.0 if accroupi else 1.65, 0.0)
		cam.near = 0.04
	else:
		cam.near = 0.1
		_recul_cam = RECUL_TPS

func _charger_modele(p: String) -> Node3D:
	if not ResourceLoader.exists(p):
		push_warning("Modèle d'arme introuvable : " + p)
		return null
	var n: Node3D = (load(p) as PackedScene).instantiate() as Node3D
	for mi in n.find_children("*", "GeometryInstance3D", true, false):
		(mi as GeometryInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return n

const COULEUR_MANCHE: Color = Color(0.20, 0.26, 0.40)   ## chemise bleu sombre (Patrick civil, en attendant son modèle)
const COULEUR_PEAU: Color = Color(0.26, 0.16, 0.11)

## Avant-bras (manche) + main, en primitives très légères (~200 triangles), attachés à l'arme : ils suivent ses mouvements.
func _bras(arme_n: Node3D, main: Vector3, coude: Vector3) -> void:
	var mm: StandardMaterial3D = StandardMaterial3D.new()
	mm.albedo_color = COULEUR_MANCHE
	mm.roughness = 0.9
	var mp: StandardMaterial3D = StandardMaterial3D.new()
	mp.albedo_color = COULEUR_PEAU
	mp.roughness = 0.6
	var poignet: Vector3 = main + (coude - main).normalized() * 0.09
	var manche: MeshInstance3D = MeshInstance3D.new()
	var cap: CapsuleMesh = CapsuleMesh.new()
	cap.radius = 0.055
	cap.height = poignet.distance_to(coude) + 0.11
	cap.radial_segments = 10
	cap.rings = 2
	cap.material = mm
	manche.mesh = cap
	arme_n.add_child(manche)
	manche.position = (poignet + coude) * 0.5
	manche.basis = _base_vers(coude - poignet)
	var avant_bras: MeshInstance3D = MeshInstance3D.new()
	var cap2: CapsuleMesh = CapsuleMesh.new()
	cap2.radius = 0.038
	cap2.height = 0.16
	cap2.radial_segments = 8
	cap2.rings = 2
	cap2.material = mp
	avant_bras.mesh = cap2
	arme_n.add_child(avant_bras)
	avant_bras.position = main + (coude - main).normalized() * 0.07
	avant_bras.basis = _base_vers(coude - main)
	var m: MeshInstance3D = MeshInstance3D.new()
	# poing arrondi (sphère aplatie) plutôt qu'une boîte
	var sm: SphereMesh = SphereMesh.new()
	sm.radius = 0.05
	sm.height = 0.12
	sm.radial_segments = 10
	sm.rings = 6
	sm.material = mp
	m.mesh = sm
	arme_n.add_child(m)
	m.position = main
	m.basis = _base_vers(coude - main).scaled(Vector3(1.0, 1.0, 0.8))
	# pouce posé le long de l'arme
	var pouce: MeshInstance3D = MeshInstance3D.new()
	var cp: CapsuleMesh = CapsuleMesh.new()
	cp.radius = 0.016
	cp.height = 0.07
	cp.radial_segments = 6
	cp.rings = 1
	cp.material = mp
	pouce.mesh = cp
	arme_n.add_child(pouce)
	pouce.position = main + Vector3(0.0, 0.035, -0.03)
	pouce.basis = _base_vers(Vector3(0.0, 0.3, -1.0))
	pouce.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	for g in [manche, avant_bras, m]:
		(g as GeometryInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF

## Base dont l'axe Y suit la direction d.
static func _base_vers(d: Vector3) -> Basis:
	var y: Vector3 = d.normalized()
	var x: Vector3 = y.cross(Vector3.FORWARD if absf(y.dot(Vector3.FORWARD)) < 0.95 else Vector3.RIGHT).normalized()
	var z: Vector3 = x.cross(y).normalized()
	return Basis(x, y, z)

func choisir_arme(a: String) -> void:
	arme = a
	if _arme_ak != null:
		_arme_ak.visible = a == "ak" and bras_fps == null
	if _arme_machette != null:
		_arme_machette.visible = a == "machette" and bras_fps == null
	if bras_fps != null:
		bras_fps.choisir_arme(a)
	if avatar != null:
		avatar.choisir_arme(a)
	_recharge = 0.0

func visible_premiere_personne(v: bool) -> void:
	_pivot_arme.visible = v

func _unhandled_input(e: InputEvent) -> void:
	if not actif or est_mort:
		return
	if e is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		var mm: InputEventMouseMotion = e
		var k: float = 0.0022 * Partie.sensibilite * (0.55 if vise else 1.0)
		yaw -= mm.relative.x * k
		pitch = clampf(pitch - mm.relative.y * k, -1.45, 1.45)
	elif e is InputEventMouseButton and e.pressed:
		var mb: InputEventMouseButton = e
		if mb.button_index == MOUSE_BUTTON_WHEEL_UP or mb.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			choisir_arme("machette" if arme == "ak" else "ak")
	if e.is_echo() or not e.is_pressed():
		return
	# touches réglables (Paramètres > Touches)
	if e.is_action_pressed("recharger"):
		recharger()
	elif e.is_action_pressed("arme_ak"):
		choisir_arme("ak")
	elif e.is_action_pressed("arme_machette"):
		choisir_arme("machette")
	elif e.is_action_pressed("accroupir"):
		accroupi = not accroupi
	elif e.is_action_pressed("camera"):
		regler_vue(not vue_tps)
		Partie.vue = "tps" if vue_tps else "fps"
		Partie.ecrire_options()

## Regard au doigt (commandes tactiles) : déplacement en pixels.
func regarder(delta: Vector2) -> void:
	if not actif or est_mort:
		return
	var k: float = 0.0042 * Partie.sens_tactile * (0.55 if vise else 1.0)
	yaw -= delta.x * k
	pitch = clampf(pitch - delta.y * k, -1.45, 1.45)

func recharger() -> void:
	if arme != "ak" or _recharge > 0.0 or munitions >= CHARGEUR or reserve <= 0:
		return
	_recharge = 2.2

func _physics_process(dt: float) -> void:
	_dernier_coup += dt
	if est_mort:
		return
	if _dernier_coup > 5.0 and sante < SANTE_MAX:
		sante = minf(SANTE_MAX, sante + 10.0 * dt)   # la santé revient doucement quand on est à l'abri
	rotation.y = yaw
	cam.rotation.x = pitch
	if not actif:
		return
	var d: Vector2 = Vector2.ZERO
	if Input.is_action_pressed("avancer"): d.y -= 1.0
	if Input.is_action_pressed("reculer"): d.y += 1.0
	if Input.is_action_pressed("gauche"): d.x -= 1.0
	if Input.is_action_pressed("droite"): d.x += 1.0
	d = d.normalized()
	if d == Vector2.ZERO:
		d = tactile_dir.limit_length(1.0)   # joystick : on peut marcher doucement
	var court: bool = (Input.is_action_pressed("courir") or tactile_course) and not vise and d.y < 0.0
	if court:
		accroupi = false
	var vitesse: float = ACCROUPI if accroupi else (COURSE if court else MARCHE)
	if vise:
		vitesse = minf(vitesse, 2.6)
	if not vue_tps:
		cam.position.y = lerpf(cam.position.y, 1.0 if accroupi else 1.65, 10.0 * dt)
	var dir: Vector3 = global_transform.basis * Vector3(d.x, 0.0, d.y)
	velocity.x = dir.x * vitesse
	velocity.z = dir.z * vitesse
	if is_on_floor():
		velocity.y = 6.0 if (Input.is_action_pressed("sauter") or tactile_saut) and not accroupi else -0.5
		tactile_saut = false
	else:
		velocity.y -= GRAVITE * dt
	move_and_slide()
	if sol_secours.is_valid():
		var g: float = float(sol_secours.call(global_position.x, global_position.z))
		if (not is_on_floor() and global_position.y < g - 0.3) or global_position.y < g - 2.5:   # sous le terrain (pas encore chargé) : on remonte
			global_position.y = g + 0.5
			velocity = Vector3.ZERO
	# arme : viser, tirer, recharger
	vise = ((Input.is_action_pressed("viser") and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED) or tactile_vise) and arme == "ak"
	cam.fov = lerpf(cam.fov, (50.0 if vise else 75.0) if not vue_tps else (60.0 if vise else 72.0), 12.0 * dt)
	_cadence -= dt
	if _recharge > 0.0:
		_recharge -= dt
		if _recharge <= 0.0:
			var n: int = mini(CHARGEUR - munitions, reserve)
			munitions += n
			reserve -= n
	if ((Input.is_action_pressed("tirer") and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED) or tactile_tir) and _cadence <= 0.0:
		tirer()
	_animer_arme(dt, d.length() > 0.0, court)
	if bras_fps != null and not vue_tps:
		_poser_bras_fps()
	if vue_tps:
		_camera_tps(dt)
		if avatar != null:
			avatar.animer(dt, Vector2(velocity.x, velocity.z).length(), accroupi, vise, court)

## Caméra derrière l'épaule droite ; elle se rapproche si un mur ou un toit est entre elle et Patrick.
func _camera_tps(dt: float) -> void:
	var h: float = 1.15 if accroupi else 1.6
	var pivot_local: Vector3 = Vector3(EPAULE, h, 0.0)
	var voulu: float = RECUL_VISEE if vise else RECUL_TPS
	var arriere_local: Vector3 = Basis(Vector3.RIGHT, pitch) * Vector3(0.0, 0.0, 1.0)
	var a: Vector3 = to_global(pivot_local)
	var b: Vector3 = to_global(pivot_local + arriere_local * (voulu + 0.25))
	var q: PhysicsRayQueryParameters3D = PhysicsRayQueryParameters3D.create(a, b)
	q.collision_mask = COUCHE_MONDE | COUCHE_VEHICULE
	q.exclude = [get_rid()]
	var hit: Dictionary = get_world_3d().direct_space_state.intersect_ray(q)
	if not hit.is_empty():
		voulu = maxf(0.3, a.distance_to(hit["position"] as Vector3) - 0.25)
	# on se rapproche tout de suite (pas de caméra dans le mur), on recule en douceur
	_recul_cam = voulu if voulu < _recul_cam else lerpf(_recul_cam, voulu, clampf(6.0 * dt, 0.0, 1.0))
	cam.position = pivot_local + arriere_local * _recul_cam
	if sol_secours.is_valid():
		var g: float = float(sol_secours.call(cam.global_position.x, cam.global_position.z))
		if cam.global_position.y < g + 0.3:
			cam.global_position.y = g + 0.3

## Un tir (ou un coup de machette). Public pour les tests automatiques.
func tirer() -> void:
	if est_mort:
		return
	if arme == "machette":
		_cadence = 0.55
		_coup_machette = 0.35
		if vue_tps and avatar != null:
			avatar.tirer()
		elif bras_fps != null:
			bras_fps.tirer()
		var hit: Dictionary = _rayon(2.4)
		if not hit.is_empty() and (hit["collider"] as Object).has_method("recevoir_tir"):
			(hit["collider"] as Object).call("recevoir_tir", 70.0, hit["position"], global_position)
		return
	if _recharge > 0.0:
		return
	if munitions <= 0:
		recharger()
		_cadence = 0.25
		return
	munitions -= 1
	_cadence = 0.1
	_recul = minf(_recul + 1.0, 3.0)
	_flash_t = 0.05
	var dispersion: float = (0.004 if vise else 0.014) + (0.02 if velocity.length() > 5.0 else 0.0)
	var hit2: Dictionary = _rayon(400.0, dispersion)
	tir.emit(global_position)
	pitch = clampf(pitch + 0.006, -1.45, 1.45)   # petit relèvement du canon
	var fin: Vector3 = cam.global_position - cam.global_transform.basis.z * 120.0
	if not hit2.is_empty():
		fin = hit2["position"]
		var col: Object = hit2["collider"]
		if col.has_method("recevoir_tir"):
			col.call("recevoir_tir", 34.0, hit2["position"], global_position)
		else:
			Effets.impact(get_tree().current_scene, fin, hit2["normal"])
	if vue_tps and avatar != null:
		avatar.tirer()
		Effets.trace(get_tree().current_scene, avatar.bouche(), fin)
	elif bras_fps != null:
		bras_fps.tirer()
		Effets.trace(get_tree().current_scene, bras_fps.bouche(), fin)
	else:
		Effets.trace(get_tree().current_scene, _flash.global_position, fin)

func _rayon(portee: float, dispersion: float = 0.0) -> Dictionary:
	var o: Vector3 = cam.global_position
	var dir: Vector3 = -cam.global_transform.basis.z
	if vue_tps:
		# troisième personne : le rayon suit la visée de la caméra mais part à hauteur de Patrick
		# (sinon la machette ne toucherait rien et un obstacle derrière lui arrêterait les balles)
		o += dir * maxf(0.0, dir.dot(global_position + Vector3(0.0, 1.4, 0.0) - o))
	if dispersion > 0.0:
		dir = (dir + cam.global_transform.basis.x * randf_range(-dispersion, dispersion) + cam.global_transform.basis.y * randf_range(-dispersion, dispersion)).normalized()
	var q: PhysicsRayQueryParameters3D = PhysicsRayQueryParameters3D.create(o, o + dir * portee)
	q.collision_mask = COUCHE_MONDE | COUCHE_HABITANT | COUCHE_ENNEMI | COUCHE_VEHICULE
	q.exclude = [get_rid()]
	return get_world_3d().direct_space_state.intersect_ray(q)

func _animer_arme(dt: float, bouge: bool, court: bool) -> void:
	_recul = maxf(0.0, _recul - dt * 12.0)
	_balancement += dt * (11.0 if court else 7.0) * (1.0 if bouge else 0.0)
	var amp: float = (0.025 if court else 0.012) * (1.0 if bouge else 0.0)
	var p: Vector3 = Vector3(sin(_balancement) * amp, -absf(cos(_balancement)) * amp, _recul * 0.03)
	if vise:
		p += Vector3(-0.16, 0.085, 0.06)
	if _recharge > 0.0:
		p += Vector3(0.0, -0.18 * sin(clampf(_recharge / 2.2, 0.0, 1.0) * PI), 0.0)
	if court:
		_pivot_arme.rotation = _pivot_arme.rotation.lerp(Vector3(-0.25, 0.5, 0.0), 8.0 * dt)
	else:
		_pivot_arme.rotation = _pivot_arme.rotation.lerp(Vector3.ZERO, 10.0 * dt)
	if _coup_machette > 0.0:
		_coup_machette -= dt
		var k: float = sin(clampf(1.0 - _coup_machette / 0.35, 0.0, 1.0) * PI)
		_pivot_arme.rotation = Vector3(-1.1 * k, 0.4 * k, -0.6 * k)
	_pivot_arme.position = _pivot_arme.position.lerp(p, 18.0 * dt)
	_flash_t -= dt
	_flash.light_energy = 3.0 if _flash_t > 0.0 and not vue_tps else 0.0
	_flash_mesh.visible = _flash_t > 0.0 and not vise and not vue_tps and bras_fps == null
	if bras_fps != null and not vue_tps:   # la lumière du tir part du vrai canon
		_flash.global_position = bras_fps.bouche()

## Appelé par les soldats ennemis.
func recevoir_degats(n: float, _depuis: Vector3) -> void:
	if est_mort:
		return
	sante -= n
	_dernier_coup = 0.0
	touche.emit(n)
	if sante <= 0.0:
		sante = 0.0
		est_mort = true
		if avatar != null:
			avatar.mourir()
		mort.emit()

func temps_depuis_coup() -> float:
	return _dernier_coup

func ramasser_munitions(n: int) -> void:
	reserve = mini(reserve + n, 300)

func reanimer() -> void:
	est_mort = false
	if avatar != null:
		avatar.revivre()
	sante = SANTE_MAX
	_dernier_coup = 100.0
	velocity = Vector3.ZERO

func etat() -> Dictionary:
	return {"pos": [global_position.x, global_position.y, global_position.z], "yaw": yaw, "pitch": pitch, "sante": sante,
		"munitions": munitions, "reserve": reserve, "arme": arme, "accroupi": accroupi}

func appliquer(d: Dictionary) -> void:
	var p: Array = d.get("pos", [0.0, 0.0, 0.0])
	global_position = Vector3(float(p[0]), float(p[1]) + 0.2, float(p[2]))
	velocity = Vector3.ZERO
	yaw = float(d.get("yaw", 0.0))
	pitch = float(d.get("pitch", 0.0))
	sante = maxf(1.0, float(d.get("sante", SANTE_MAX)))
	munitions = int(d.get("munitions", CHARGEUR))
	reserve = int(d.get("reserve", 120))
	accroupi = bool(d.get("accroupi", false))
	est_mort = false
	if avatar != null:
		avatar.revivre()
	choisir_arme(String(d.get("arme", "ak")))


## Réduit la tête (et le cou) à zéro après l'animation : en vue à la 1re personne, la caméra est dans la tête.
class TeteCachee extends SkeletonModifier3D:
	var bras_gauche: bool = false
	var _os: PackedInt32Array = PackedInt32Array()
	var _gauche: int = -2
	func _process_modification() -> void:
		var sk: Skeleton3D = get_skeleton()
		if sk == null:
			return
		if _os.is_empty():
			for n in ["Head", "Neck"]:
				var i: int = sk.find_bone(n)
				if i >= 0:
					_os.append(i)
		for i in _os:
			sk.set_bone_pose_scale(i, Vector3.ONE * 0.001)
		if _gauche == -2:
			_gauche = sk.find_bone("LeftShoulder")
		if bras_gauche and _gauche >= 0:
			sk.set_bone_pose_scale(_gauche, Vector3.ONE * 0.001)
