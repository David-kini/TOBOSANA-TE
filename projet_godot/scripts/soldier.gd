extends Node3D
class_name SoldierVisual
## Visuel partagé joueur / ennemis : modèle, animations, fusil tenu entre les deux mains.

const ANIMS := {
	"idle": "human_000107", "walk": "human_000111", "stealth": "human_000008",
	"crouch": "human_000073", "crawl": "human_000036", "shoot": "human_000108",
	"run_stop": "human_000106", "death": "human_000060", "hit": "human_000026",
	"run_death": "human_000105",
}
const LOOPING := ["idle", "walk", "stealth", "crouch", "crawl", "shoot"]
const LABELS := {
	"idle": "Attente", "walk": "Marche", "stealth": "Furtif", "crouch": "Accroupi",
	"crawl": "Rampe", "shoot": "Tir", "run_stop": "Arret", "death": "Mort",
	"hit": "Impact", "run_death": "Abattu",
}

var anim: AnimationPlayer
var skeleton: Skeleton3D
var model: Node3D
var rifle: Node3D
var muzzle: Node3D
var current := ""
## Armes du héros (mêmes modèles que l'appli soldat). Origine = poignée, canon (ou lame) vers -Z.
const WEAPONS := {
	"fusil_generique": {"label": "Fusil", "path": ""},
	"ak_simple": {"label": "AK simple", "path": "res://ASSETS/models/armes/fusil/fusil_legere.glb", "muzzle": Vector3(0, 0.03, -0.6)},
	"ak_detaille": {"label": "AK detaille", "path": "res://ASSETS/models/armes/fusil/fusil_ak_detaille.glb", "muzzle": Vector3(0, 0.03, -0.6)},
	"machette": {"label": "Machette", "path": "res://ASSETS/models/armes/machette/machette_legere.glb", "blade_dir": Vector3(0.0, -0.5, -0.87)},
}
var weapon_id := "fusil_generique"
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
	_build_rifle()
	if enemy:
		_add_enemy_marks()

func play(key: String, blend := 0.2, speed := 1.0) -> void:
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
		pivot.basis = Basis.looking_at((def["blade_dir"] as Vector3).normalized(), Vector3.LEFT)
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
