class_name AvatarPatrick
extends Node3D
## Corps de Patrick vu en troisième personne (caméra derrière l'épaule, genre GTA).
## Modèle léger des soldats (même que les M23 sur la version choisie) habillé en civil par SoldatFardc « patrick_civil »
## (chemise à carreaux bleue, jean). Aucun corps physique : c'est le Joueur (CharacterBody3D) qui se déplace,
## l'avatar ne fait que suivre et jouer les animations (arme tenue à deux mains, accroupi, tir, machette, mort).

const MODELE_NORMAL: String = "res://ASSETS/models/characters/soldat/soldat_android_normal_v9.glb"
const MODELE_LEGER: String = "res://ASSETS/models/characters/soldat/soldat_android_leger_v9.glb"
## Version navigateur (profil WEB, 16/12) : copie du modèle léger simplifiée (~12 000 triangles au lieu de ~19 000,
## animations allégées). Ajoutée à côté : le modèle léger et le modèle normal restent inchangés.
const MODELE_WEB: String = "res://ASSETS/models/characters/soldat/soldat_web_v9.glb"

var model: Node3D
var animator: CharacterAnimator
var _t_tir: float = 0.0
var _mort: bool = false

## leger : profils « PC modeste » (même choix que pour les soldats M23).
func construire(leger: bool) -> void:
	var p: String = MODELE_LEGER if leger else MODELE_NORMAL
	if Partie.profil == "WEB" and ResourceLoader.exists(MODELE_WEB):
		p = MODELE_WEB
	if not ResourceLoader.exists(p):
		push_warning("Modèle de Patrick introuvable : " + p)
		return
	model = (load(p) as PackedScene).instantiate() as Node3D
	model.rotate_y(PI)   # le modèle regarde vers -Z (avant Godot) après conversion glTF
	add_child(model)
	for co in model.find_children("*", "CollisionObject3D", true, false):
		co.get_parent().remove_child(co)
		co.queue_free()
	SoldatFardc.apply(model, "patrick_civil")
	animator = CharacterAnimator.new()
	animator.name = "CharacterAnimator"
	add_child(animator)
	animator.setup(model)
	animator.set_weapon("ak_detaille")
	animator.go(_marche())

func _marche() -> String:
	return "MoveArme" if animator.has_armed_move else "Move"

func choisir_arme(a: String) -> void:
	if animator == null:
		return
	animator.set_weapon("machette" if a == "machette" else "ak_detaille")

## Un tir : la pose de tir est gardée un court instant.
func tirer() -> void:
	_t_tir = 0.35
	if animator != null and animator._flash != null and animator.weapon_id != "machette":
		animator._flash_t = 0.06

## Bout du canon (traçante des balles en troisième personne).
func bouche() -> Vector3:
	if animator != null and animator.muzzle != null:
		return animator.muzzle.global_position
	return global_position + Vector3(0.0, 1.4, 0.0)

func mourir() -> void:
	_mort = true
	if animator != null:
		animator.go("Death")

func revivre() -> void:
	_mort = false
	if animator != null:
		animator.go(_marche())

## Appelé chaque image par le Joueur : vitesse horizontale (m/s), accroupi, visée.
func animer(dt: float, vitesse: float, accroupi: bool, vise: bool, court: bool) -> void:
	if animator == null or _mort:
		return
	_t_tir = maxf(0.0, _t_tir - dt)
	var bouge: bool = vitesse > 0.3
	var voulu: String
	if accroupi:
		voulu = "accroupi_marche" if bouge and animator.has_hand_anims else animator.ready_state(true)
		if bouge and not animator.has_hand_anims:
			voulu = "Crouch"
		if not bouge and _t_tir > 0.0 and animator.has_hand_anims and animator.weapon_id != "machette":
			voulu = "accroupi_tir"
	elif bouge or court:
		voulu = _marche()
	elif animator.has_hand_anims:
		if _t_tir > 0.0 and animator.weapon_id != "machette":
			voulu = "debout_tir"
		elif vise or _t_tir > 0.0:
			voulu = animator.ready_state(false)
		else:
			voulu = animator.ready_state(false)
	else:
		voulu = _marche()
	if not animator.player.has_animation(voulu) and voulu not in ["Move", "MoveArme", "Crouch"]:
		voulu = _marche()
	if animator.current() != voulu and animator.current() not in ["HitReaction"]:
		animator.go(voulu)
	# les cycles de marche/course ont leurs vitesses propres : on ramène la vitesse du joueur sur leur plage
	animator.set_speed(vitesse * CharacterAnimator.RUN_SPEED / Joueur.COURSE if not accroupi else minf(vitesse, CharacterAnimator.CROUCH_SPEED))
