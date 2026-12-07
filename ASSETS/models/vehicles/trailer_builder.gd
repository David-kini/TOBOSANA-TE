class_name TrailerBuilder
extends StaticBody3D
## Remorque de camion construite par code (aucun modèle téléchargé). Origine = point d'attelage, la remorque s'étend vers -Z.

@export var width: float = 2.4
@export var length: float = 4.0
@export var drawbar: float = 1.4
@export var bed_height: float = 1.0
@export var canvas_cover: bool = true

func _ready() -> void:
	var olive: StandardMaterial3D = _mat(Color(0.22, 0.25, 0.16))
	var dark: StandardMaterial3D = _mat(Color(0.12, 0.13, 0.13))
	var tyre: StandardMaterial3D = _mat(Color(0.05, 0.05, 0.05))
	var canvas: StandardMaterial3D = _mat(Color(0.3, 0.32, 0.22))
	var z_mid: float = -drawbar - length * 0.5
	_box(Vector3(width, 0.18, length), Vector3(0, bed_height, z_mid), olive)          # plateau
	_box(Vector3(0.1, 0.7, length), Vector3(-width * 0.5 + 0.05, bed_height + 0.44, z_mid), olive)  # ridelle gauche
	_box(Vector3(0.1, 0.7, length), Vector3(width * 0.5 - 0.05, bed_height + 0.44, z_mid), olive)   # ridelle droite
	_box(Vector3(width, 0.7, 0.1), Vector3(0, bed_height + 0.44, -drawbar - length + 0.05), olive)  # panneau arrière
	_box(Vector3(width, 0.7, 0.1), Vector3(0, bed_height + 0.44, -drawbar - 0.05), olive)           # panneau avant
	_box(Vector3(0.14, 0.14, drawbar + 0.2), Vector3(0, bed_height - 0.2, -drawbar * 0.5), dark)    # timon
	_box(Vector3(0.2, 0.2, 0.2), Vector3(0, bed_height - 0.2, 0.05), dark)                         # anneau d'attelage
	for sx in [-1.0, 1.0]:
		var wheel: MeshInstance3D = MeshInstance3D.new()
		var cyl: CylinderMesh = CylinderMesh.new()
		cyl.top_radius = 0.5
		cyl.bottom_radius = 0.5
		cyl.height = 0.32
		wheel.mesh = cyl
		wheel.material_override = tyre
		wheel.rotation_degrees = Vector3(0, 0, 90)
		wheel.position = Vector3(sx * (width * 0.5 + 0.05), 0.5, z_mid)
		add_child(wheel)
	if canvas_cover:
		var cover: MeshInstance3D = MeshInstance3D.new()
		var half: CylinderMesh = CylinderMesh.new()
		half.top_radius = width * 0.5
		half.bottom_radius = width * 0.5
		half.height = length - 0.2
		half.cap_top = false
		half.cap_bottom = false
		cover.mesh = half
		cover.material_override = canvas
		cover.rotation_degrees = Vector3(90, 0, 0)
		cover.scale = Vector3(1.0, 1.0, 0.55)
		cover.position = Vector3(0, bed_height + 0.75, z_mid)
		add_child(cover)
	var cs: CollisionShape3D = CollisionShape3D.new()
	var bs: BoxShape3D = BoxShape3D.new()
	bs.size = Vector3(width + 0.4, 1.9, length + drawbar)
	cs.shape = bs
	cs.position = Vector3(0, 0.95, -(length + drawbar) * 0.5)
	add_child(cs)

func _mat(c: Color) -> StandardMaterial3D:
	var m: StandardMaterial3D = StandardMaterial3D.new()
	m.albedo_color = c
	m.roughness = 0.9
	return m

func _box(size: Vector3, pos: Vector3, mat: StandardMaterial3D) -> void:
	var mi: MeshInstance3D = MeshInstance3D.new()
	var bm: BoxMesh = BoxMesh.new()
	bm.size = size
	mi.mesh = bm
	mi.material_override = mat
	mi.position = pos
	add_child(mi)
