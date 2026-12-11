class_name Effets
extends RefCounted
## Petits effets visuels légers (aucune particule GPU, adaptés à une carte Intel) : traçantes, impacts de balle.

static var _mat_trace: StandardMaterial3D
static var _mat_poussiere: StandardMaterial3D

static func _mat(c: Color) -> StandardMaterial3D:
	var m: StandardMaterial3D = StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.albedo_color = c
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	return m

## Traçante de a vers b, visible 0,06 s.
static func trace(parent: Node, a: Vector3, b: Vector3, couleur: Color = Color(1.0, 0.85, 0.5, 0.8)) -> void:
	if parent == null or a.distance_to(b) < 0.5:
		return
	if _mat_trace == null:
		_mat_trace = _mat(Color(1.0, 0.85, 0.5, 0.8))
	var mi: MeshInstance3D = MeshInstance3D.new()
	var bm: BoxMesh = BoxMesh.new()
	var l: float = minf(a.distance_to(b), 30.0)
	bm.size = Vector3(0.015, 0.015, l)
	var m: StandardMaterial3D = _mat_trace if couleur == Color(1.0, 0.85, 0.5, 0.8) else _mat(couleur)
	bm.material = m
	mi.mesh = bm
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(mi)
	var dir: Vector3 = (b - a).normalized()
	var milieu: Vector3 = a + dir * minf(a.distance_to(b) * 0.5, 15.0 + randf() * 10.0)
	mi.global_position = milieu
	if absf(dir.dot(Vector3.UP)) < 0.99:
		mi.look_at(milieu + dir, Vector3.UP)
	var t: SceneTreeTimer = parent.get_tree().create_timer(0.06)
	t.timeout.connect(mi.queue_free)

## Petit nuage de poussière à l'impact (0,4 s).
static func impact(parent: Node, p: Vector3, n: Vector3) -> void:
	if parent == null:
		return
	if _mat_poussiere == null:
		_mat_poussiere = _mat(Color(0.55, 0.47, 0.38, 0.7))
	var mi: MeshInstance3D = MeshInstance3D.new()
	var s: SphereMesh = SphereMesh.new()
	s.radius = 0.08
	s.height = 0.16
	s.radial_segments = 6
	s.rings = 3
	s.material = _mat_poussiere
	mi.mesh = s
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(mi)
	mi.global_position = p + n * 0.05
	var tw: Tween = mi.create_tween()
	tw.tween_property(mi, "scale", Vector3.ONE * 3.0, 0.4)
	tw.tween_callback(mi.queue_free)

## Tache de sang (impact sur un personnage), plus sombre et plus petite.
static func sang(parent: Node, p: Vector3) -> void:
	if parent == null:
		return
	var mi: MeshInstance3D = MeshInstance3D.new()
	var s: SphereMesh = SphereMesh.new()
	s.radius = 0.05
	s.height = 0.1
	s.radial_segments = 6
	s.rings = 3
	s.material = _mat(Color(0.35, 0.02, 0.02, 0.85))
	mi.mesh = s
	parent.add_child(mi)
	mi.global_position = p
	var tw: Tween = mi.create_tween()
	tw.tween_property(mi, "scale", Vector3.ONE * 2.5, 0.25)
	tw.tween_callback(mi.queue_free)
