class_name SudKivuRelief
extends RefCounted
## Relief de la zone 6 (rive du lac Kivu, Minova–Kalehe) : collines raides en terrasses au nord, bande plate de la
## ville le long de la route, plage puis lac au sud. Interprétation, pas un relevé réel.

static func shore_z(x: float) -> float:
	return 700.0 + 0.18 * (x - 512.0) + 22.0 * sin(x * 0.011 + 0.4)

func extra(x: float, z: float) -> float:
	var sz: float = shore_z(x)
	var h: float = 0.0
	# collines au nord : montent fort à partir de 120 m au-dessus de la route
	var up: float = clampf((sz - 170.0 - z) / 420.0, 0.0, 1.0)
	h += 75.0 * up * up * (3.0 - 2.0 * up)
	h += 9.0 * up * sin(x * 0.02) * sin(z * 0.017)
	# pente douce de la ville vers l'eau, puis plage et fond du lac
	h += clampf((sz - z) / 150.0, 0.0, 1.0) * 4.0
	if z > sz - 15.0:
		var t: float = clampf((z - (sz - 15.0)) / 60.0, 0.0, 1.0)
		h -= t * t * 12.0
	return h
