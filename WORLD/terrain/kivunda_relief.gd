class_name KivundaRelief
extends RefCounted
## Relief dessiné de la carte Kivunda : vallée de la Luhoma (nord-sud), colline du village à l'ouest,
## plaine douce à l'est pour la ville, montagnes au nord-est (Plateau de Mulenge, à l'horizon).
## Ajouté au bruit naturel par TerrainGenerator.natural_height_at (fonction pure, pas de couture).

var valley_depth: float = 14.0
var valley_width: float = 150.0
var hill: Vector4 = Vector4(240.0, 660.0, 15.0, 240.0)   ## x, z, hauteur, rayon
var mountains_from_z: float = 1150.0

static func river_x(z: float) -> float:
	return 505.0 + 28.0 * sin(z * 0.0065 + 0.5) + 10.0 * sin(z * 0.017)

func extra(x: float, z: float) -> float:
	var dr: float = x - river_x(z)
	var h: float = -valley_depth * exp(-pow(dr / valley_width, 2.0))
	var dh: float = Vector2(x - hill.x, z - hill.y).length() / hill.w
	h += hill.z * exp(-dh * dh * 1.6)
	# ville : la plaine remonte doucement vers l'est
	if dr > 0.0:
		h += clampf((dr - 160.0) / 400.0, 0.0, 1.0) * 4.0
	# montagnes au nord (hors carte jouable, visibles au loin)
	if z > mountains_from_z - 300.0:
		var t: float = clampf((z - (mountains_from_z - 300.0)) / 600.0, 0.0, 1.0)
		h += t * t * 160.0
	return h
