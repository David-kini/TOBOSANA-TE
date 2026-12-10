class_name NightLights
extends Node3D
## Lumières de nuit bon marché : feux de camp et lampadaires.
## - les flammes et les lampes sont des MultiMesh émissifs (un seul appel de dessin chacun, quel que soit le nombre) ;
## - la lumière réelle vient d'un petit lot d'OmniLight3D SANS ombre (MAX_LIGHTS), déplacées toutes les 0,4 s
##   vers les points les plus proches de la caméra : le coût ne dépend pas de la taille de la carte.

const MAX_LIGHTS: int = 8
const FIRE_COLOR: Color = Color(1.0, 0.55, 0.24)
const LAMP_COLOR: Color = Color(1.0, 0.82, 0.52)

var fires: PackedVector3Array = PackedVector3Array()
var lamps: PackedVector3Array = PackedVector3Array()
var night: float = 0.0
var light_count: int = 0

var _pool: Array[OmniLight3D] = []
var _kinds: Array[int] = []        ## 0 = feu, 1 = lampadaire (pour chaque lumière du lot)
var _flame_mm: MultiMeshInstance3D
var _lamp_mm: MultiMeshInstance3D
var _pole_mm: MultiMeshInstance3D
var _timer: float = 0.0
var _last_cam: Vector3 = Vector3(1e9, 0, 0)
var _t: float = 0.0

func setup(p_fires: PackedVector3Array, p_lamps: PackedVector3Array) -> void:
	fires = p_fires
	lamps = p_lamps
	if fires.size() > 0:
		var cone: CylinderMesh = CylinderMesh.new()
		cone.top_radius = 0.02
		cone.bottom_radius = 0.17
		cone.height = 0.42
		cone.radial_segments = 6
		cone.rings = 1
		var fm: StandardMaterial3D = StandardMaterial3D.new()
		fm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		fm.albedo_color = Color(1.0, 0.62, 0.25)
		fm.emission_enabled = true
		fm.emission = Color(1.0, 0.5, 0.15)
		fm.emission_energy_multiplier = 2.0
		cone.material = fm
		_flame_mm = _multimesh(cone, fires, Vector3(0, 0.3, 0), "Flammes")
	if lamps.size() > 0:
		var pole: CylinderMesh = CylinderMesh.new()
		pole.top_radius = 0.06
		pole.bottom_radius = 0.09
		pole.height = 6.0
		pole.radial_segments = 6
		pole.rings = 1
		var pm: StandardMaterial3D = StandardMaterial3D.new()
		pm.albedo_color = Color(0.18, 0.19, 0.2)
		pm.roughness = 0.6
		pm.metallic = 0.6
		pole.material = pm
		_pole_mm = _multimesh(pole, lamps, Vector3(0, 3.0, 0), "MatsLampadaires", false)
		var head: BoxMesh = BoxMesh.new()
		head.size = Vector3(0.7, 0.14, 0.32)
		var hm: StandardMaterial3D = StandardMaterial3D.new()
		hm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		hm.albedo_color = Color(1.0, 0.9, 0.65)
		hm.emission_enabled = true
		hm.emission = Color(1.0, 0.8, 0.5)
		hm.emission_energy_multiplier = 0.0
		head.material = hm
		_lamp_mm = _multimesh(head, lamps, Vector3(0.3, 6.0, 0), "TetesLampadaires", false)
	for i in MAX_LIGHTS:
		var l: OmniLight3D = OmniLight3D.new()
		l.shadow_enabled = false
		l.omni_attenuation = 1.4
		l.visible = false
		add_child(l)
		_pool.append(l)
		_kinds.append(0)
	set_night(0.0)

func _multimesh(mesh: Mesh, pts: PackedVector3Array, offset: Vector3, nm: String, flame_hidden_by_day: bool = true) -> MultiMeshInstance3D:
	var mm: MultiMesh = MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = mesh
	mm.instance_count = pts.size()
	for i in pts.size():
		mm.set_instance_transform(i, Transform3D(Basis.IDENTITY, pts[i] + offset))
	var mi: MultiMeshInstance3D = MultiMeshInstance3D.new()
	mi.multimesh = mm
	mi.name = nm
	mi.visibility_range_end = 450.0
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF if flame_hidden_by_day else GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	add_child(mi)
	return mi

## 0 = plein jour, 1 = nuit noire : flammes et lampes visibles seulement quand il fait sombre.
func set_night(k: float) -> void:
	night = clampf(k, 0.0, 1.0)
	if _flame_mm != null:
		_flame_mm.visible = night > 0.08
	if _pole_mm != null:
		var head_mat: StandardMaterial3D = (_lamp_mm.multimesh.mesh as BoxMesh).material as StandardMaterial3D
		head_mat.emission_energy_multiplier = 3.0 * night
	for l in _pool:
		l.visible = night > 0.08
	_last_cam = Vector3(1e9, 0, 0)

func _process(dt: float) -> void:
	if night <= 0.08:
		return
	_t += dt
	_timer -= dt
	if _timer <= 0.0:
		_timer = 0.4
		_reassign()
	for i in _pool.size():
		var l: OmniLight3D = _pool[i]
		if not l.visible:
			continue
		var base: float = 2.6 if _kinds[i] == 0 else 3.4
		var flick: float = 1.0 + (0.18 * sin(_t * 9.0 + float(i) * 1.7) + 0.10 * sin(_t * 23.0 + float(i))) if _kinds[i] == 0 else 1.0
		l.light_energy = base * flick * night

func _reassign() -> void:
	var cam: Camera3D = get_viewport().get_camera_3d()
	if cam == null:
		return
	var c: Vector3 = cam.global_position
	if c.distance_to(_last_cam) < 3.0:
		return
	_last_cam = c
	var best: Array = []   # [dist2, pos, kind]
	for p in fires:
		best.append([c.distance_squared_to(p), p, 0])
	for p in lamps:
		best.append([c.distance_squared_to(p + Vector3(0.3, 6.0, 0)), p + Vector3(0.3, 5.7, 0), 1])
	best.sort_custom(func(a, b): return a[0] < b[0])
	for i in _pool.size():
		var l: OmniLight3D = _pool[i]
		if i >= best.size() or best[i][0] > 70.0 * 70.0:
			l.visible = false
			continue
		l.visible = true
		var kind: int = best[i][2]
		_kinds[i] = kind
		l.global_position = best[i][1] + (Vector3(0, 0.7, 0) if kind == 0 else Vector3.ZERO)
		l.light_color = FIRE_COLOR if kind == 0 else LAMP_COLOR
		l.omni_range = 16.0 if kind == 0 else 24.0
	light_count = best.size()
