extends Node3D
class_name SoldierVisual
## Visuel partagé joueur / ennemis : modèle, animations, fusil tenu entre les deux mains.

const ANIMS := {
	"idle": "human_000107", "walk": "human_000111", "stealth": "human_000008",
	"crouch": "human_000073", "crawl": "human_000036", "shoot": "human_000108",
	"run_stop": "human_000106", "death": "human_000060", "hit": "human_000026",
	"run_death": "human_000105",
	# animations faites à la main (Blender, modèle complet) : arme tenue à deux mains
	"stand_ready": "debout_arme", "stand_fire": "debout_tir", "stand_swap": "debout_changer_arme", "stand_machete": "debout_machette",
	"crouch_ready": "accroupi_arme", "crouch_fire": "accroupi_tir", "crouch_swap": "accroupi_changer_arme",
	"crouch_walk": "accroupi_marche", "crouch_machete": "accroupi_machette",
}
const LOOPING := ["idle", "walk", "stealth", "crouch", "crawl", "shoot", "stand_ready", "stand_fire", "stand_machete", "crouch_ready", "crouch_fire", "crouch_walk", "crouch_machete"]
const LABELS := {
	"idle": "Attente", "walk": "Marche", "stealth": "Furtif", "crouch": "Accroupi",
	"crawl": "Rampe", "shoot": "Tir", "run_stop": "Arret", "death": "Mort",
	"hit": "Impact", "run_death": "Abattu",
	"stand_ready": "Debout arme", "stand_fire": "Tir debout", "stand_swap": "Change arme", "stand_machete": "Machette",
	"crouch_ready": "Accroupi arme", "crouch_fire": "Tir accroupi", "crouch_swap": "Change arme",
	"crouch_walk": "Marche accroupie", "crouch_machete": "Machette accr.",
}
## Pour ces animations, l'arme est fixée à la main droite (prise calculée dans Blender) : plus de fusil qui flotte.
const HAND_HELD := ["stand_ready", "stand_fire", "stand_swap", "stand_machete", "crouch_ready", "crouch_fire", "crouch_swap", "crouch_walk", "crouch_machete"]
## Position du fusil (repère du modèle glTF) dans la pose « accroupi_arme », image 0 — exportée depuis Blender.
const RIFLE_REF := Transform3D(Basis(Vector3(-1.0, 0.0, 0.0), Vector3(0.0, 0.984808, 0.173648), Vector3(0.0, 0.173648, -0.984808)), Vector3(-0.196502, -0.121873, 0.255871))
var hand_grip := Transform3D.IDENTITY   # arme relative à l'os RightHand
var has_hand_anims := false
var _pending_weapon := ""
var _swap_done := false

var anim: AnimationPlayer
var skeleton: Skeleton3D
var model: Node3D
var rifle: Node3D
var muzzle: Node3D
var current := ""
## Armes du héros (mêmes modèles que l'appli soldat). Origine = poignée, canon (ou lame) vers -Z.
const WEAPONS := {
	"ak_simple": {"label": "AK simple", "path": "res://ASSETS/models/armes/fusil/fusil_legere.glb", "muzzle": Vector3(0, 0.03, -0.6)},
	"ak_detaille": {"label": "AK detaille", "path": "res://ASSETS/models/armes/fusil/fusil_ak_detaille.glb", "muzzle": Vector3(0, 0.03, -0.6)},
	"machette": {"label": "Machette", "path": "res://ASSETS/models/armes/machette/machette_legere.glb", "blade_dir": Vector3(0.0, -0.5, -0.87), "blade_dir_hand": Vector3(0.0, 0.35, -0.94)},
}
var weapon_id := "ak_detaille"
var _generic: Array = []
var _extra: Node3D
var _rh := -1
var _lh := -1
var _rifle_local := Transform3D.IDENTITY  # fusil relatif à la main droite (dernière prise valide)
var _has_local := false
var _pause_in := -1.0
const FORWARD_HOLD := ["idle", "walk", "stealth", "crouch", "shoot", "hit", "run_stop"]

func setup(scene: PackedScene, enemy := false) -> void:
	model = scene.instantiate()
	add_child(model)
	model.rotation.y = PI  # glTF regarde +Z, Godot avance vers -Z
	# Le modèle Hyper3D est centré sur son origine : on remonte les pieds au niveau du sol
	var low := 0.0
	for mi in model.find_children("*", "MeshInstance3D", true, false):
		if mi.name.begins_with("Icosphere"):
			continue
		var aabb: AABB = mi.get_aabb()
		var gt: Transform3D = model.global_transform.affine_inverse() * mi.global_transform if mi.is_inside_tree() else Transform3D.IDENTITY
		low = min(low, (gt * aabb).position.y)
	model.position.y = -low
	anim = model.find_child("AnimationPlayer", true, false)
	skeleton = model.find_child("Skeleton3D", true, false)
	for n in model.find_children("Icosphere*", "", true, false):
		n.queue_free()
	for key in ANIMS:
		var a: Animation = anim.get_animation(ANIMS[key])
		if a:
			a.loop_mode = Animation.LOOP_LINEAR if key in LOOPING else Animation.LOOP_NONE
	_rh = skeleton.find_bone("RightHand")
	_lh = skeleton.find_bone("LeftHand")
	has_hand_anims = anim.has_animation("accroupi_arme")
	if has_hand_anims:
		anim.play("accroupi_arme")
		anim.seek(0.0, true)
		hand_grip = (_skel_rel() * skeleton.get_bone_global_pose(_rh)).affine_inverse() * RIFLE_REF
		anim.stop()
	_build_rifle()
	set_weapon(weapon_id)
	if enemy:
		_add_enemy_marks()

func _skel_rel() -> Transform3D:
	# squelette exprimé dans le repère du modèle glTF (indépendant de la position du personnage)
	var t := Transform3D.IDENTITY
	var n: Node = skeleton
	while n != null and n != model:
		t = (n as Node3D).transform * t
		n = n.get_parent()
	return t

func has_key(key: String) -> bool:
	return ANIMS.has(key) and anim.has_animation(ANIMS[key])

## Change d'arme avec le geste (ranger / sortir) si le modèle a l'animation, sinon immédiatement.
func request_weapon(id: String, crouched: bool) -> void:
	var key := "crouch_swap" if crouched else "stand_swap"
	if not has_key(key):
		set_weapon(id)
		return
	_pending_weapon = id
	_swap_done = false
	restart(key, 0.15)

func is_swapping() -> bool:
	return current in ["crouch_swap", "stand_swap"] and anim.is_playing()

func play(key: String, blend := 0.2, speed := 1.0) -> void:
	if is_swapping() and not key in ["death", "run_death"]:
		return
	if current == key:
		if _pause_in < 0.0:
			anim.speed_scale = speed
		if speed > 0.0:
			_pause_in = -1.0
		return
	current = key
	anim.speed_scale = 1.0
	anim.play(ANIMS[key], blend)
	# une vitesse 0 gèle aussi le fondu : on laisse finir le fondu, puis on fige
	_pause_in = blend + 0.05 if speed == 0.0 else -1.0
	if speed > 0.0:
		anim.speed_scale = speed

func restart(key: String, blend := 0.1) -> void:
	_pause_in = -1.0
	current = key
	anim.speed_scale = 1.0
	anim.play(ANIMS[key], blend)
	anim.seek(0.0, true)

func is_finished() -> bool:
	return not anim.is_playing()

func _process(_dt: float) -> void:
	if _pause_in >= 0.0:
		_pause_in -= _dt
		if _pause_in < 0.0:
			anim.speed_scale = 0.0
	if skeleton == null or rifle == null:
		return
	if current in HAND_HELD and has_hand_anims:
		rifle.global_transform = model.global_transform * _skel_rel() * skeleton.get_bone_global_pose(_rh) * hand_grip
		if current in ["crouch_swap", "stand_swap"]:
			var r: float = anim.current_animation_position / max(0.01, anim.current_animation_length)
			# l'arme disparaît derrière l'épaule au milieu du geste : on l'échange à ce moment-là
			rifle.visible = not (r > 0.44 and r < 0.56)
			if r >= 0.5 and not _swap_done and _pending_weapon != "":
				_swap_done = true
				set_weapon(_pending_weapon)
				_pending_weapon = ""
		else:
			rifle.visible = true
		return
	rifle.visible = true
	var sk := skeleton.global_transform
	var rpose := sk * skeleton.get_bone_global_pose(_rh)
	var lpose := sk * skeleton.get_bone_global_pose(_lh)
	var d := rpose.origin.distance_to(lpose.origin)
	var fwd := -global_transform.basis.z
	var hand_dir := (lpose.origin - rpose.origin).normalized()
	if (d > 0.18 and d < 0.75 and hand_dir.dot(fwd) > 0.55) or current in FORWARD_HOLD:
		# Prise à deux mains : canon vers la main gauche si elle est devant, sinon droit devant
		var dir := hand_dir if (d > 0.18 and d < 0.75 and hand_dir.dot(fwd) > 0.55) else fwd
		var up := Vector3.UP
		if abs(dir.dot(up)) > 0.95:
			up = global_transform.basis.z
		var t := Transform3D(Basis.looking_at(dir, up), rpose.origin)
		rifle.global_transform = t
		_rifle_local = rpose.affine_inverse() * t
		_has_local = true
	elif _has_local:
		rifle.global_transform = rpose * _rifle_local
	else:
		rifle.global_transform = Transform3D(global_transform.basis, rpose.origin)

func _mat(c: Color, rough := 0.8) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = c
	m.roughness = rough
	return m

func _box(parent: Node3D, size: Vector3, pos: Vector3, mat: Material, rot := Vector3.ZERO) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var bm := BoxMesh.new()
	bm.size = size
	mi.mesh = bm
	mi.material_override = mat
	mi.position = pos
	mi.rotation_degrees = rot
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(mi)
	return mi

func _build_rifle() -> void:
	# Fusil générique simple (pas d'arme réelle reproduite) : origine = poignée (main droite), canon vers -Z
	rifle = Node3D.new()
	rifle.name = "Fusil"
	add_child(rifle)
	var metal := _mat(Color(0.12, 0.12, 0.12), 0.5)
	var wood := _mat(Color(0.36, 0.2, 0.1), 0.7)
	_box(rifle, Vector3(0.05, 0.07, 0.42), Vector3(0, 0.02, -0.15), metal)        # carcasse
	_box(rifle, Vector3(0.022, 0.022, 0.38), Vector3(0, 0.04, -0.55), metal)     # canon
	_box(rifle, Vector3(0.055, 0.05, 0.22), Vector3(0, 0.0, -0.36), wood)        # garde-main
	_box(rifle, Vector3(0.045, 0.2, 0.06), Vector3(0, -0.11, -0.2), metal, Vector3(-20, 0, 0))  # chargeur
	_box(rifle, Vector3(0.04, 0.1, 0.04), Vector3(0, -0.06, 0.0), wood, Vector3(15, 0, 0))     # poignée
	_box(rifle, Vector3(0.045, 0.09, 0.26), Vector3(0, -0.01, 0.17), wood)       # crosse
	_generic = rifle.get_children()
	muzzle = Node3D.new()
	muzzle.position = Vector3(0, 0.04, -0.75)
	rifle.add_child(muzzle)

func set_weapon(id: String) -> void:
	if not WEAPONS.has(id) or rifle == null:
		return
	var def: Dictionary = WEAPONS[id]
	if _extra != null:
		_extra.queue_free()
		_extra = null
	for c in _generic:
		c.visible = def["path"] == ""
	weapon_id = id
	if def["path"] == "":
		muzzle.position = Vector3(0, 0.04, -0.75)
		return
	var pivot := Node3D.new()
	pivot.add_child((load(def["path"]) as PackedScene).instantiate())
	if def.has("blade_dir"):
		# modèle complet : la main tient la machette lame vers l'avant (pose faite dans Blender)
		var bd: Vector3 = def["blade_dir_hand"] if has_hand_anims else def["blade_dir"]
		pivot.basis = Basis.looking_at(bd.normalized(), Vector3.LEFT)
	rifle.add_child(pivot)
	_extra = pivot
	for mi in pivot.find_children("*", "MeshInstance3D", true, false):
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	muzzle.position = def.get("muzzle", Vector3(0, 0, -0.5))

func _add_enemy_marks() -> void:
	# Brassard rouge + repère au-dessus de la tête pour reconnaître les ennemis sur petit écran
	var red := _mat(Color(0.8, 0.05, 0.05))
	var ba := BoneAttachment3D.new()
	ba.bone_name = "LeftArm"
	skeleton.add_child(ba)
	var band := MeshInstance3D.new()
	var cyl := CylinderMesh.new()
	cyl.top_radius = 0.065
	cyl.bottom_radius = 0.065
	cyl.height = 0.07
	cyl.radial_segments = 8
	band.mesh = cyl
	band.material_override = red
	band.position = Vector3(0, 0.12, 0)
	ba.add_child(band)
	var mark := MeshInstance3D.new()
	var pm := PrismMesh.new()
	pm.size = Vector3(0.18, 0.18, 0.04)
	mark.mesh = pm
	var um := StandardMaterial3D.new()
	um.albedo_color = Color(1, 0.15, 0.1)
	um.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	um.billboard_mode = BaseMaterial3D.BILLBOARD_FIXED_Y
	mark.material_override = um
	mark.rotation_degrees = Vector3(0, 0, 180)
	mark.position = Vector3(0, 2.15, 0)
	mark.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mark)
