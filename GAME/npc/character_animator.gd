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
const SINGLE: Array[String] = ["Hide", "Sleep", "WeaponRest", "CinematicAim", "CinematicFire", "HitReaction", "Fall", "GetUp", "TurnLeft", "TurnRight",
	"Dive", "Death", "Vault", "ProneFire", "ProneCrawl",
	"CoverStand", "CoverLow", "CoverPeek", "StandToProne", "ProneToStand", "ProneIdle"]
## « Jump » (saut sur place) reste dans le .glb mais n'est plus utilisé : jugé inutile pour un jeu de guerre.
## Retour automatique à la fin de l'animation.
const AUTO_RETURN: Dictionary = {"CinematicFire": "CinematicAim", "HitReaction": "Move", "GetUp": "Move", "TurnLeft": "Move", "TurnRight": "Move", "Vault": "Move", "Dive": "ProneIdle", "CoverPeek": "CoverStand", "StandToProne": "ProneIdle", "ProneToStand": "Move"}
## États couchés : on y entre par StandToProne et on en sort par ProneToStand (fait automatiquement par go()).
const PRONE: Array[String] = ["ProneIdle", "ProneFire", "ProneCrawl"]
## Déplacement du corps pendant les animations Mixamo jouées « sur place » (mètres, repère du personnage :
## x = droite, z = avant). Mesuré sur le bassin des fichiers Mixamo, multiplié par l'échelle 0,892.
const TRAVEL: Dictionary = {"Vault": Vector3(0.0, 0.0, 3.75), "Dive": Vector3(2.8, 0.0, 0.0)}
## Mort : on ne sort plus de cet état (pas de retour automatique).
## États où l'arme n'est pas tenue (elle est cachée).
const NO_WEAPON: Array[String] = ["Sleep"]
const XFADE: float = 0.25

var model: Node3D
var player: AnimationPlayer
var tree: AnimationTree
var playback: AnimationNodeStateMachinePlayback
var weapon: Node3D
var muzzle: Node3D
var _last_state: String = ""
var _pending: String = ""   ## état demandé, joué après la transition couché/debout
var _flash: OmniLight3D
var _flash_t: float = 0.0

func setup(model_root: Node3D) -> void:
	model = model_root
	player = _find(model_root, "AnimationPlayer") as AnimationPlayer
	assert(player != null, "Pas d'AnimationPlayer dans le modèle")
	weapon = _find_name(model_root, "Fusil") as Node3D
	muzzle = _find_name(model_root, "BoucheCanon") as Node3D
	for n in LOOPS:
		if player.has_animation(n):
			player.get_animation(n).loop_mode = Animation.LOOP_LINEAR
	tree = AnimationTree.new()
	tree.name = "AnimationTree"
	model_root.add_child(tree)
	tree.anim_player = tree.get_path_to(player)
	tree.tree_root = _build_state_machine()
	tree.active = true
	playback = tree.get("parameters/playback")
	playback.start("Move")
	if muzzle != null:
		_flash = OmniLight3D.new()
		_flash.light_color = Color(1.0, 0.75, 0.4)
		_flash.omni_range = 4.0
		_flash.light_energy = 0.0
		muzzle.add_child(_flash)

func _build_state_machine() -> AnimationNodeStateMachine:
	var sm: AnimationNodeStateMachine = AnimationNodeStateMachine.new()
	var move: AnimationNodeBlendSpace1D = AnimationNodeBlendSpace1D.new()
	move.min_space = 0.0
	move.max_space = RUN_SPEED
	move.add_blend_point(_anim("Idle"), 0.0)
	move.add_blend_point(_anim("Walk"), WALK_SPEED)
	move.add_blend_point(_anim("Run"), RUN_SPEED)
	sm.add_node("Move", move, Vector2(0, 0))
	var crouch: AnimationNodeBlendSpace1D = AnimationNodeBlendSpace1D.new()
	crouch.min_space = 0.0
	crouch.max_space = CROUCH_SPEED
	crouch.add_blend_point(_anim("CrouchIdle"), 0.0)
	crouch.add_blend_point(_anim("CrouchWalk"), CROUCH_SPEED)
	sm.add_node("Crouch", crouch, Vector2(0, 200))
	var i: int = 0
	for n in SINGLE:
		sm.add_node(n, _anim(n), Vector2(300, i * 80))
		i += 1
	var all: Array[String] = ["Move", "Crouch"]
	all.append_array(SINGLE)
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

func fire() -> void:
	go("CinematicFire")
	_flash_t = 0.06

func current() -> String:
	return String(playback.get_current_node())

## Vitesse (m/s, repère du personnage) imposée par l'animation en cours : saut d'obstacle, plongeon, reptation.
func motion_velocity() -> Vector3:
	var s: String = current()
	if s == "ProneCrawl":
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
		set_morphs({"Eyes-Closed": 1.0 if s == "Sleep" else 0.0})
	if _flash != null:
		_flash_t -= delta
		_flash.light_energy = 6.0 if _flash_t > 0.0 else 0.0

## La fin de TurnLeft/TurnRight laisse le bassin tourné de 90° : on tourne le nœud parent d'autant.
func _apply_turn(state: String) -> void:
	var body: Node3D = model.get_parent() as Node3D
	if body != null:
		body.rotate_y(deg_to_rad(90.0 if state == "TurnLeft" else -90.0))

static func _find(root: Node, cls: String) -> Node:
	for c in root.find_children("*", cls, true, false):
		return c
	return null

static func _find_name(root: Node, n: String) -> Node:
	for c in root.find_children(n + "*", "", true, false):
		return c
	return null
