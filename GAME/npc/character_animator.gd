extends Node
class_name CharacterAnimator
## Système d'animation unique et réutilisable pour les personnages humains (squelette 52 os, noms Godot Humanoid).
## Construit un AnimationTree : machine à états + BlendSpace1D (Idle/Walk/Run et CrouchIdle/CrouchWalk).
## Utilisation : var a := CharacterAnimator.new(); a.setup(modele_instancie); a.set_speed(1.2); a.go("Hide")
## Les animations sont « sur place » (pas de root motion) : c'est le CharacterBody3D qui se déplace.

signal state_finished(state: String)

## Vitesses réelles des cycles (m/s), mesurées à partir de la longueur des pas dans Blender.
const WALK_SPEED: float = 1.24
const RUN_SPEED: float = 3.45
const CROUCH_SPEED: float = 0.66
const CRAWL_SPEED: float = 0.215
const LOOPS: Array[String] = ["Idle", "Walk", "Run", "CrouchIdle", "CrouchWalk", "Sleep", "WeaponRest", "CinematicAim", "ProneFire", "ProneCrawl", "ProneIdle", "CoverStand", "CoverLow"]
## États uniques (une animation) ; Move et Crouch sont des BlendSpace1D.
const SINGLE: Array[String] = ["Jump", "Hide", "Sleep", "WeaponRest", "CinematicAim", "CinematicFire", "HitReaction", "Fall", "GetUp", "TurnLeft", "TurnRight",
	"Dive", "Death", "Vault", "ProneFire", "ProneCrawl",
	"CoverStand", "CoverLow", "CoverPeek", "StandToProne", "ProneToStand", "ProneIdle"]
## « Jump » : bouton SAUT des commandes joueur (10/12).
## Retour automatique à la fin de l'animation.
const AUTO_RETURN: Dictionary = {"Jump": "Move", "CinematicFire": "CinematicAim", "HitReaction": "Move", "GetUp": "Move", "TurnLeft": "Move", "TurnRight": "Move", "Vault": "Move", "Dive": "ProneIdle", "CoverPeek": "CoverStand", "StandToProne": "ProneIdle", "ProneToStand": "Move", "debout_saut": "MoveArme"}
## États couchés : on y entre par StandToProne et on en sort par ProneToStand (fait automatiquement par go()).
const PRONE: Array[String] = ["ProneIdle", "ProneFire", "ProneCrawl", "couche_arme", "couche_rampe"]
## Déplacements « arme tenue à deux mains » (11/12) : marche, course, saut, couché, reptation.
const ARMED_SINGLE: Array[String] = ["debout_saut", "couche_arme", "couche_rampe"]
## Animations de guerre « PNJ » (captures CMU recalées, script guerre.py du fil PNJ) : panique, fuite, se cacher, parler, pleurer...
## L'arme est cachée pendant ces animations (elles ne la tiennent pas).
const PNJ_ANIMS: Array[String] = ["Courir", "Courir_2", "Marche_peur", "Marche_triste", "Marche_prudente", "Boiter", "Blesse_ventre",
	"Fuir_bagage", "Ramper", "Pleurer_debout", "Pleurer_2", "Peur", "Panique", "Triste", "Parler", "Parler_agite", "Dispute",
	"Faire_signe", "Appeler", "Se_baisser", "Se_cacher", "Assis_sol", "Consoler_genou", "Chute_face", "Se_relever",
	"Pleurer_genoux", "Pleurer_sol"]
const PNJ_ONCE: Array[String] = ["Se_baisser", "Chute_face", "Se_relever"]
var pnj_anims: Array[String] = []
## Déplacement du corps pendant les animations Mixamo jouées « sur place » (mètres, repère du personnage :
## x = droite, z = avant). Mesuré sur le bassin des fichiers Mixamo, multiplié par l'échelle 0,892.
const TRAVEL: Dictionary = {"Vault": Vector3(0.0, 0.0, 3.75), "Dive": Vector3(2.8, 0.0, 0.0)}
## Mort : on ne sort plus de cet état (pas de retour automatique).
## États où l'arme n'est pas tenue (elle est cachée).
const NO_WEAPON: Array[String] = ["Sleep"]
const XFADE: float = 0.25

## Armes disponibles. « hold » : position/orientation de l'arme dans le repère de l'os « Arme » (axe +Z = avant, +Y = haut,
## origine = crosse du fusil générique). La poignée pistolet de la main droite est en (0, -0.058, 0.178).
## Les modèles du dossier armes ont leur origine dans la main et leur canon (ou lame) vers -Z.
## « one_handed » : la main gauche quitte l'arme (bras le long du corps) ; « muzzle » : bout du canon dans le repère de l'arme.
const GRIP_POINT: Vector3 = Vector3(0.0, -0.058, 0.178)
const WEAPONS: Dictionary = {
	"fusil_generique": {"label": "Fusil générique", "path": "", "one_handed": false},
	"ak_simple": {"label": "AK simple", "path": "res://ASSETS/models/armes/fusil/fusil_legere.glb", "one_handed": false, "muzzle": Vector3(0, 0.03, -0.6)},
	"ak_detaille": {"label": "AK détaillé", "path": "res://ASSETS/models/armes/fusil/fusil_ak_detaille.glb", "one_handed": false, "muzzle": Vector3(0, 0.03, -0.6)},
	"machette": {"label": "Machette", "path": "res://ASSETS/models/armes/machette/machette_legere.glb", "one_handed": true, "blade_dir": Vector3(0.0, -0.5, 0.87)},
}
const WEAPON_ORDER: Array[String] = ["ak_detaille", "ak_simple", "machette"]   ## le fusil générique (fictif) reste dans le .glb mais n'est plus proposé
## Animations faites à la main sur le modèle complet : l'arme (os « Arme ») est vraiment tenue à deux mains.
const HAND_STATES: Array[String] = ["debout_arme", "debout_tir", "debout_changer_arme", "debout_machette",
	"accroupi_arme", "accroupi_tir", "accroupi_changer_arme", "accroupi_marche", "accroupi_machette"]
const HAND_LOOPS: Array[String] = ["debout_arme", "debout_tir", "debout_machette", "accroupi_arme", "accroupi_tir", "accroupi_marche", "accroupi_machette",
	"debout_marche", "debout_course", "couche_arme", "couche_rampe"]
const SWAP_STATES: Array[String] = ["debout_changer_arme", "accroupi_changer_arme"]
var has_hand_anims: bool = false
var has_armed_move: bool = false
var _swap_next: String = ""
var _swap_done: bool = false
const LEFT_ARM_BONES: Array[String] = ["LeftShoulder", "LeftUpperArm", "LeftLowerArm", "LeftHand",
	"LeftThumbMetacarpal", "LeftThumbProximal", "LeftThumbDistal", "LeftIndexProximal", "LeftIndexIntermediate", "LeftIndexDistal",
	"LeftMiddleProximal", "LeftMiddleIntermediate", "LeftMiddleDistal", "LeftRingProximal", "LeftRingIntermediate", "LeftRingDistal",
	"LeftLittleProximal", "LeftLittleIntermediate", "LeftLittleDistal"]

var model: Node3D
var player: AnimationPlayer
var tree: AnimationTree
var playback: AnimationNodeStateMachinePlayback
var weapon: Node3D
var weapon_id: String = "fusil_generique"
var _weapon_mesh: Node3D        ## fusil générique d'origine (maillage)
var _extra_weapon: Node3D       ## arme chargée à la place
var _left_arm_rest: LeftArmRest
var muzzle: Node3D
var _last_state: String = ""
var _pending: String = ""   ## état demandé, joué après la transition couché/debout
var _flash: OmniLight3D
var _flash_t: float = 0.0

static var _MACHINES: Dictionary = {}

func setup(model_root: Node3D) -> void:
	model = model_root
	player = _find(model_root, "AnimationPlayer") as AnimationPlayer
	assert(player != null, "Pas d'AnimationPlayer dans le modèle")
	weapon = _find_name(model_root, "Fusil") as Node3D
	muzzle = _find_name(model_root, "BoucheCanon") as Node3D
	if weapon != null:
		for c in weapon.get_children():
			if c is MeshInstance3D:
				_weapon_mesh = c
	for n in LOOPS:
		if player.has_animation(n):
			player.get_animation(n).loop_mode = Animation.LOOP_LINEAR
	has_hand_anims = player.has_animation("accroupi_arme")
	has_armed_move = player.has_animation("debout_marche") and player.has_animation("couche_rampe")
	for n in PNJ_ANIMS:
		if player.has_animation(n):
			pnj_anims.append(n)
			if not PNJ_ONCE.has(n):
				player.get_animation(n).loop_mode = Animation.LOOP_LINEAR
	for n in HAND_LOOPS:
		if player.has_animation(n):
			player.get_animation(n).loop_mode = Animation.LOOP_LINEAR
	tree = AnimationTree.new()
	tree.name = "AnimationTree"
	model_root.add_child(tree)
	tree.anim_player = tree.get_path_to(player)
	# la machine à états (≈ 60 états, 3 600 transitions) est partagée entre tous les personnages qui ont les mêmes
	# animations : la construire une seule fois évite un à-coup à chaque apparition d'un soldat (monde jouable)
	var cle: String = "%s|%s|%s" % [has_hand_anims, has_armed_move, ",".join(pnj_anims)]
	if not _MACHINES.has(cle):
		_MACHINES[cle] = _build_state_machine()
	tree.tree_root = _MACHINES[cle] as AnimationNodeStateMachine
	tree.active = true
	playback = tree.get("parameters/playback")
	playback.start("Move")
	if muzzle != null:
		_flash = OmniLight3D.new()
		_flash.light_color = Color(1.0, 0.75, 0.4)
		_flash.omni_range = 4.0
		_flash.light_energy = 0.0
		muzzle.add_child(_flash)
	set_weapon("ak_detaille")   # vraie arme par défaut
	if has_hand_anims:
		playback.start("debout_arme")

func _build_state_machine() -> AnimationNodeStateMachine:
	var sm: AnimationNodeStateMachine = AnimationNodeStateMachine.new()
	var move: AnimationNodeBlendSpace1D = AnimationNodeBlendSpace1D.new()
	move.min_space = 0.0
	move.max_space = RUN_SPEED
	move.add_blend_point(_anim("Idle"), 0.0, -1, &"Idle")
	move.add_blend_point(_anim("Walk"), WALK_SPEED, -1, &"Walk")
	move.add_blend_point(_anim("Run"), RUN_SPEED, -1, &"Run")
	sm.add_node("Move", move, Vector2(0, 0))
	var crouch: AnimationNodeBlendSpace1D = AnimationNodeBlendSpace1D.new()
	crouch.min_space = 0.0
	crouch.max_space = CROUCH_SPEED
	crouch.add_blend_point(_anim("CrouchIdle"), 0.0, -1, &"CrouchIdle")
	crouch.add_blend_point(_anim("CrouchWalk"), CROUCH_SPEED, -1, &"CrouchWalk")
	sm.add_node("Crouch", crouch, Vector2(0, 200))
	var i: int = 0
	for n in SINGLE:
		sm.add_node(n, _anim(n), Vector2(300, i * 80))
		i += 1
	var all: Array[String] = ["Move", "Crouch"]
	all.append_array(SINGLE)
	if has_hand_anims:
		for n in HAND_STATES:
			sm.add_node(n, _anim(n), Vector2(600, i * 80))
			i += 1
		all.append_array(HAND_STATES)
	if has_armed_move:
		var ma: AnimationNodeBlendSpace1D = AnimationNodeBlendSpace1D.new()
		ma.min_space = 0.0
		ma.max_space = RUN_SPEED
		ma.add_blend_point(_anim("debout_arme"), 0.0, -1, &"Arret")
		ma.add_blend_point(_anim("debout_marche"), WALK_SPEED, -1, &"Marche")
		ma.add_blend_point(_anim("debout_course"), RUN_SPEED, -1, &"Course")
		sm.add_node("MoveArme", ma, Vector2(900, 0))
		all.append("MoveArme")
		for n in ARMED_SINGLE:
			sm.add_node(n, _anim(n), Vector2(900, i * 80))
			i += 1
		all.append_array(ARMED_SINGLE)
	for n in pnj_anims:
		sm.add_node(n, _anim(n), Vector2(1200, i * 80))
		i += 1
	all.append_array(pnj_anims)
	for a in all:
		for b in all:
			if a == b:
				continue
			var t: AnimationNodeStateMachineTransition = AnimationNodeStateMachineTransition.new()
			t.xfade_time = XFADE
			if AUTO_RETURN.has(a) and AUTO_RETURN[a] == b:
				t.switch_mode = AnimationNodeStateMachineTransition.SWITCH_MODE_AT_END
				t.advance_mode = AnimationNodeStateMachineTransition.ADVANCE_MODE_AUTO
				if a.begins_with("Turn"):
					t.xfade_time = 0.0   # le corps est tourné de 90° au même instant
			sm.add_transition(a, b, t)
	return sm

func _anim(n: String) -> AnimationNodeAnimation:
	var a: AnimationNodeAnimation = AnimationNodeAnimation.new()
	a.animation = n
	return a

## Vitesse horizontale (m/s) : choisit Idle/Walk/Run ou CrouchIdle/CrouchWalk selon l'état.
func set_speed(v: float) -> void:
	tree.set("parameters/Move/blend_position", clampf(v, 0.0, RUN_SPEED))
	tree.set("parameters/Crouch/blend_position", clampf(v, 0.0, CROUCH_SPEED))
	if has_armed_move:
		tree.set("parameters/MoveArme/blend_position", clampf(v, 0.0, RUN_SPEED))

## Va vers un état ("Move", "Crouch", "Hide", "Sleep", ...). La transition est un fondu de XFADE s.
func go(state: String) -> void:
	_pending = ""
	var cur: String = current()
	if state == "CinematicFire" and cur == "CinematicFire":
		playback.start("CinematicFire")
		return
	var lying: bool = PRONE.has(cur) or cur == "StandToProne" or cur == "Dive"
	if PRONE.has(state) and not lying and state != cur:
		playback.travel("StandToProne")   # se coucher d'abord
		if state != "ProneIdle":
			_pending = state
	elif lying and not PRONE.has(state) and state not in ["ProneToStand", "Death", "HitReaction"]:
		playback.travel("ProneToStand")   # se relever d'abord
		if state != "Move":
			_pending = state
	else:
		playback.travel(state)

## Change d'arme (voir WEAPONS). Renvoie false si le modèle est introuvable (l'arme actuelle est alors conservée).
func set_weapon(id: String) -> bool:
	if not WEAPONS.has(id) or weapon == null:
		return false
	var def: Dictionary = WEAPONS[id]
	var path: String = def["path"]
	if path != "" and not ResourceLoader.exists(path):
		push_warning("Arme introuvable : " + path)
		return false
	if _extra_weapon != null:
		_extra_weapon.queue_free()
		_extra_weapon = null
	if _flash != null and _flash.get_parent() != null:
		_flash.get_parent().remove_child(_flash)
	# certains modèles (soldats v9) ont le maillage « Fusil » lui-même comme nœud d'arme : on ne peut pas le cacher
	# (il cacherait l'arme chargée, son enfant), on le retire donc du rendu par ses calques
	var fusil_lui_meme: MeshInstance3D = weapon as MeshInstance3D
	if fusil_lui_meme != null:
		fusil_lui_meme.layers = 1 if path == "" else 0
	if path == "":
		if _weapon_mesh != null:
			_weapon_mesh.visible = true
		muzzle = _find_name(model, "BoucheCanon") as Node3D
	else:
		if _weapon_mesh != null:
			_weapon_mesh.visible = false
		var pivot: Node3D = Node3D.new()
		pivot.name = "ArmeChargee"
		var inst: Node3D = (load(path) as PackedScene).instantiate() as Node3D
		pivot.add_child(inst)
		var basis: Basis
		if def.has("blade_dir"):
			basis = Basis.looking_at((def["blade_dir"] as Vector3).normalized(), Vector3.RIGHT)
		else:
			basis = Basis(Vector3.UP, PI)    # canon -Z -> +Z
		pivot.transform = Transform3D(basis, GRIP_POINT)
		weapon.add_child(pivot)
		_extra_weapon = pivot
		var mz: Node3D = Node3D.new()
		mz.name = "BoucheArme"
		mz.position = def.get("muzzle", Vector3(0, 0, -0.5))
		pivot.add_child(mz)
		muzzle = mz
	if _flash != null and muzzle != null:
		muzzle.add_child(_flash)
	weapon_id = id
	_set_one_handed(def["one_handed"])
	_fit_blade()
	return true

## Machette : dans les animations faites à la main, la lame part vers l'avant et un peu vers le haut.
func _fit_blade() -> void:
	if _extra_weapon == null or not WEAPONS[weapon_id].has("blade_dir"):
		return
	var d: Vector3 = Vector3(0.0, 0.35, 0.94) if is_hand_state() else (WEAPONS[weapon_id]["blade_dir"] as Vector3)
	_extra_weapon.basis = Basis.looking_at(d.normalized(), Vector3.RIGHT)

## Changement d'arme AVEC le geste (modèle complet) : l'arme est rangée puis la nouvelle sortie ; l'échange se fait à mi-geste.
func request_weapon(crouched: bool) -> String:
	var i: int = WEAPON_ORDER.find(_swap_next if _swap_next != "" else weapon_id)
	var nid: String = WEAPON_ORDER[(i + 1) % WEAPON_ORDER.size()]
	if not has_hand_anims:
		set_weapon(nid)
		return nid
	_swap_next = nid
	_swap_done = false
	var st: String = "accroupi_changer_arme" if crouched else "debout_changer_arme"
	if current() == st:
		playback.start(st)
	else:
		playback.travel(st)
	return nid

## État « arme en main » adapté à l'arme actuelle (machette : main gauche libre).
func ready_state(crouched: bool) -> String:
	var base: String = "accroupi_" if crouched else "debout_"
	return base + ("machette" if weapon_id == "machette" else "arme")

func is_hand_state() -> bool:
	return HAND_STATES.has(current())

func cycle_weapon() -> String:
	var i: int = WEAPON_ORDER.find(weapon_id)
	for k in WEAPON_ORDER.size():
		var nid: String = WEAPON_ORDER[(i + 1 + k) % WEAPON_ORDER.size()]
		if set_weapon(nid):
			return nid
	return weapon_id

func _set_one_handed(on: bool) -> void:
	var sk: Skeleton3D = _find(model, "Skeleton3D") as Skeleton3D
	if sk == null:
		return
	if _left_arm_rest == null:
		_left_arm_rest = LeftArmRest.new()
		_left_arm_rest.name = "LeftArmRest"
		sk.add_child(_left_arm_rest)
	_left_arm_rest.active = on

func fire() -> void:
	go("CinematicFire")
	_flash_t = 0.0 if weapon_id == "machette" else 0.06

func current() -> String:
	return String(playback.get_current_node())

## Vitesse (m/s, repère du personnage) imposée par l'animation en cours : saut d'obstacle, plongeon, reptation.
func motion_velocity() -> Vector3:
	var s: String = current()
	if s == "ProneCrawl" or s == "couche_rampe":
		return Vector3(0.0, 0.0, CRAWL_SPEED)
	if TRAVEL.has(s) and player.has_animation(s):
		return TRAVEL[s] / player.get_animation(s).length
	return Vector3.ZERO

## Couleur de peau / morphologie : poids des morphs (Male, Female, Afro, Muscle, Heavy, Skinny, Older, Young, Angry, Joy, Eyes-Closed, Mouth-Open).
func set_morphs(weights: Dictionary) -> void:
	for mi in model.find_children("*", "MeshInstance3D", true, false):
		var m: MeshInstance3D = mi
		for k in weights:
			var idx: int = m.find_blend_shape_by_name(k)
			if idx >= 0:
				m.set_blend_shape_value(idx, weights[k])

func _process(delta: float) -> void:
	if playback == null:
		return
	var s: String = current()
	if weapon != null and not SWAP_STATES.has(s):
		weapon.visible = not pnj_anims.has(s)
	if SWAP_STATES.has(s) and weapon != null:
		var pos: float = playback.get_current_play_position()
		var ln: float = maxf(0.01, playback.get_current_length())
		weapon.visible = not (pos / ln > 0.44 and pos / ln < 0.56)
		if pos / ln >= 0.5 and not _swap_done and _swap_next != "":
			_swap_done = true
			set_weapon(_swap_next)
			_swap_next = ""
		if pos >= ln - 0.06:
			playback.travel(ready_state(s.begins_with("accroupi")))
	if s != _last_state:
		if _last_state != "":
			state_finished.emit(_last_state)
			if _last_state.begins_with("Turn") and s == "Move":
				_apply_turn(_last_state)
		_last_state = s
		if _pending != "" and (s == "ProneIdle" or s == "Move"):
			var p: String = _pending
			_pending = ""
			playback.travel(p)
		if weapon != null:
			weapon.visible = not NO_WEAPON.has(s)
		# la main gauche est posée par l'animation elle-même dans les états « arme en main »
		if _left_arm_rest != null:
			_left_arm_rest.active = WEAPONS[weapon_id]["one_handed"] and not HAND_STATES.has(s)
		_fit_blade()
		set_morphs({"Eyes-Closed": 1.0 if s == "Sleep" else 0.0})
	if _flash != null:
		_flash_t -= delta
		_flash.light_energy = 6.0 if _flash_t > 0.0 else 0.0

## La fin de TurnLeft/TurnRight laisse le bassin tourné de 90° : on tourne le nœud parent d'autant.
func _apply_turn(state: String) -> void:
	var body: Node3D = model.get_parent() as Node3D
	if body != null:
		body.rotate_y(deg_to_rad(90.0 if state == "TurnLeft" else -90.0))

## Une arme à une main (machette) : le bras gauche est ramené à sa pose de repos (le long du corps) après l'animation.
class LeftArmRest extends SkeletonModifier3D:
	const ARM_IN_DEG: float = 22.0
	var _idx: PackedInt32Array = PackedInt32Array()
	func _process_modification() -> void:
		var sk: Skeleton3D = get_skeleton()
		if sk == null:
			return
		if _idx.is_empty():
			for n in CharacterAnimator.LEFT_ARM_BONES:
				var i: int = sk.find_bone(n)
				if i >= 0:
					_idx.append(i)
		for i in _idx:
			sk.set_bone_pose_rotation(i, sk.get_bone_rest(i).basis.get_rotation_quaternion())
		# l'épaule gauche en pose de repos écarte le bras : on le rapproche du corps (rotation autour de l'axe avant du personnage)
		var ua: int = sk.find_bone("LeftUpperArm")
		if ua >= 0:
			var pg: Quaternion = sk.get_bone_global_rest(sk.get_bone_parent(ua)).basis.get_rotation_quaternion()
			var delta: Quaternion = Quaternion(Vector3(0, 0, 1), deg_to_rad(-ARM_IN_DEG))
			sk.set_bone_pose_rotation(ua, pg.inverse() * delta * pg * sk.get_bone_rest(ua).basis.get_rotation_quaternion())

static func _find(root: Node, cls: String) -> Node:
	for c in root.find_children("*", cls, true, false):
		return c
	return null

static func _find_name(root: Node, n: String) -> Node:
	for c in root.find_children(n + "*", "", true, false):
		return c
	return null
