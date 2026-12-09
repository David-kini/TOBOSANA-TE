class_name CampsRelief
extends RefCounted
## Relief de la zone 3 (ouest de Goma) : champ de lave en pente douce vers le lac Kivu (sud),
## rive qui plonge sous l'eau, volcan au nord à l'horizon. Interprétation, pas un relevé réel.

var shore_z: float = 905.0
var volcano: Vector4 = Vector4(420.0, -1500.0, 560.0, 1100.0)   ## x, z, hauteur, rayon de base

func extra(x: float, z: float) -> float:
	var h: float = (shore_z - z) * 0.012                      # pente douce vers le lac
	if z > shore_z - 60.0:
		var t: float = clampf((z - (shore_z - 60.0)) / 90.0, 0.0, 1.0)
		h -= t * t * 14.0                                       # rive et fond du lac
	# volcan (cône à sommet tronqué) et ses flancs
	var d: float = Vector2(x - volcano.x, z - volcano.y).length() / volcano.w
	if d < 1.0:
		h += volcano.z * minf(1.0, (1.0 - d) * 1.25) * (1.0 - 0.15 * smoothstep(0.0, 0.12, 0.12 - d))
	# coulées anciennes : bourrelets de lave (petites buttes allongées)
	h += 1.4 * sin(x * 0.021 + z * 0.013) * sin(z * 0.017 - x * 0.004)
	return h
