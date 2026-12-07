class_name VehicleStyle
extends Node3D
## Peinture non destructive : remplace les couleurs par nom de matériau, sans toucher au modèle source.

@export var palette: Dictionary = {
	"olive": Color(0.24, 0.28, 0.17),
	"oliveDark": Color(0.17, 0.2, 0.12),
	"sandPaint": Color(0.27, 0.3, 0.19),
	"canvas": Color(0.33, 0.35, 0.25),
	"steel": Color(0.32, 0.33, 0.34),
	"steelDark": Color(0.14, 0.15, 0.16),
	"rubber": Color(0.06, 0.06, 0.06),
	"wood": Color(0.35, 0.25, 0.16),
	"glassTint": Color(0.18, 0.24, 0.27),
}
@export var roughness: float = 0.85
@export var dust: float = 0.12  ## mélange vers la terre rouge, pour poser le véhicule dans le décor

func _ready() -> void:
	var earth: Color = Color(0.5, 0.25, 0.15)
	for n in find_children("*", "MeshInstance3D", true, false):
		var mi: MeshInstance3D = n
		for s in mi.mesh.get_surface_count():
			var src: Material = mi.get_active_material(s)
			if src is BaseMaterial3D:
				var m: BaseMaterial3D = (src as BaseMaterial3D).duplicate()
				var key: String = m.resource_name
				if palette.has(key):
					m.albedo_color = (palette[key] as Color).lerp(earth, dust if key != "glassTint" else 0.0)
				m.roughness = roughness
				m.metallic = 0.0
				mi.set_surface_override_material(s, m)
