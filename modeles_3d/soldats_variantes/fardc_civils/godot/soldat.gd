extends CharacterBody3D
class_name Soldat
## Soldat (PNJ) : modèle Human ZBuilder rigué + treillis + casque + fusil générique, animé par CharacterAnimator.
## Le déplacement est fait ici ; l'animation suit la vitesse réelle (BlendSpace1D), donc les pieds glissent peu.

const MODEL: String = "res://ASSETS/models/characters/soldat/soldat.glb"
const GRAVITY: float = 20.0
## Modèle chargé (le joueur du test utilise le modèle complet « soldat_complet.glb »).
var model_path: String = MODEL
## Tenue / peau / coiffure (SoldatVariante) ; -1 = aucune retouche
var variant: int = -1
## Compagnon FARDC de Patrick (« joel », « sergent »…, voir SoldatFardc.PROFILS) ; prioritaire sur variant
var fardc: String = ""
var look: Dictionary = {}

@export var crouched: bool = false
var animator: CharacterAnimator
var model: Node3D
var move_dir: Vector3 = Vector3.ZERO   ## direction voulue (monde), longueur = vitesse en m/s

func _ready() -> void:
	var cs: CollisionShape3D = CollisionShape3D.new()
	var cap: CapsuleShape3D = CapsuleShape3D.new()
	cap.radius = 0.32
	cap.height = 1.75
	cs.shape = cap
	cs.position.y = 0.875
	add_child(cs)
	model = (load(model_path) as PackedScene).instantiate() as Node3D
	model.rotate_y(PI)   # le modèle regarde vers -Z (avant Godot) après conversion glTF
	add_child(model)
	if fardc != "":
		look = SoldatFardc.apply(model, fardc)
	elif variant >= 0:
		look = SoldatVariante.apply(model, variant)
	else:
		SoldatVariante.morphes_de_base(model)
		for g in model.find_children("Gilet*", "MeshInstance3D", true, false):
			g.visible = false   # sans variante : tenue d'origine, sans gilet
	animator = CharacterAnimator.new()
	animator.name = "CharacterAnimator"
	add_child(animator)
	animator.setup(model)

## États où le personnage se déplace (move_dir appliqué) : y compris marche/course arme en main et fuite des PNJ.
const MOVING_STATES: Array[String] = ["Move", "Crouch", "accroupi_marche", "Jump", "MoveArme", "debout_saut",
	"Courir", "Courir_2", "Marche_peur", "Marche_triste", "Marche_prudente", "Boiter", "Blesse_ventre", "Fuir_bagage"]

func _physics_process(delta: float) -> void:
	if not is_on_floor():
		velocity.y -= GRAVITY * delta
	var flat: Vector3 = Vector3(move_dir.x, 0.0, move_dir.z)
	var st: String = animator.current() if animator != null else ""
	var can_move: bool = st in MOVING_STATES
	if not can_move:
		flat = Vector3.ZERO
	if st != "" and animator.motion_velocity() != Vector3.ZERO:
		var mv: Vector3 = animator.motion_velocity()
		# repère du personnage : avant = -Z du corps, droite = +X
		flat = global_transform.basis.x * mv.x - global_transform.basis.z * mv.z
		velocity.x = flat.x
		velocity.z = flat.z
		move_and_slide()
		animator.set_speed(0.0)
		return
	velocity.x = flat.x
	velocity.z = flat.z
	if flat.length() > 0.05:
		var target: float = atan2(-flat.x, -flat.z)
		rotation.y = lerp_angle(rotation.y, target, clampf(delta * 8.0, 0.0, 1.0))
	move_and_slide()
	if animator != null:
		animator.set_speed(Vector2(velocity.x, velocity.z).length())

func set_crouched(c: bool) -> void:
	crouched = c
	animator.go("Crouch" if c else "Move")
