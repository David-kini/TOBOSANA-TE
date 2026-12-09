class_name PingaRelief
extends RefCounted
## Relief dessiné des Hauteurs de Pinga : crête habitée (est-ouest) au centre, collines au nord,
## vallée du ruisseau au sud, montagnes boisées tout autour à l'horizon. Interprétation, pas un relevé réel.

var ridge_z: float = 480.0
var ridge_h: float = 40.0

static func stream_z(x: float) -> float:
	return 790.0 + 30.0 * sin(x * 0.006 + 1.1) + 9.0 * sin(x * 0.019)

func extra(x: float, z: float) -> float:
	# crête : bosse large le long de z = ridge_z, qui descend vers la vallée du ruisseau
	var dz: float = (z - ridge_z) / 210.0
	var h: float = ridge_h * exp(-dz * dz)
	# collines au nord (hameau du nord à mi-pente)
	h += 38.0 * exp(-pow(Vector2(x - 420.0, z - 120.0).length() / 260.0, 2.0))
	# collines boisées à l'est et à l'ouest (les hauteurs) : relief lisible depuis le centre
	h += 30.0 * exp(-pow(Vector2(x - 960.0, z - 250.0).length() / 240.0, 2.0)) + 26.0 * exp(-pow(Vector2(x - 40.0, z - 300.0).length() / 220.0, 2.0))
	# vallée du ruisseau
	var ds: float = z - stream_z(x)
	h -= 10.0 * exp(-pow(ds / 90.0, 2.0))
	# remontée au-delà du ruisseau (hameau sud)
	if ds > 0.0:
		h += clampf(ds / 200.0, 0.0, 1.0) * 12.0
	# montagnes à l'horizon (hors carte jouable)
	var edge: float = maxf(maxf(-x, x - 1024.0), maxf(-z, z - 1024.0))
	if edge > -150.0:
		var t: float = clampf((edge + 150.0) / 500.0, 0.0, 1.0)
		h += t * t * 140.0
	return h
