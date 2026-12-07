class_name BuildingStyle
extends Node3D
## Réglages de style non destructifs : le modèle source n'est jamais modifié, seuls des matériaux dupliqués sont ajustés.

@export var tint: Color = Color(1.0, 0.96, 0.9)  ## teinte chaude légère multipliée à la texture d'origine
@export var roughness_scale: float = 1.0
@export var normal_strength: float = 1.0

func _ready() -> void:
	for n in find_children("*", "MeshInstance3D", true, false):
		var mi: MeshInstance3D = n
		for s in mi.mesh.get_surface_count():
			var mat: Material = mi.get_active_material(s)
			if mat is BaseMaterial3D:
				var m: BaseMaterial3D = (mat as BaseMaterial3D).duplicate()
				m.albedo_color = tint
				m.roughness = clampf(m.roughness * roughness_scale, 0.0, 1.0)
				m.normal_scale = normal_strength
				mi.set_surface_override_material(s, m)
