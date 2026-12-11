extends SceneTree
func _init() -> void:
	for i in range(1, 41):
		var d: Dictionary = SoldatVariante.describe(i)
		print(i, " ", d["taille"], " M=%.2f H=%.2f " % [d["morphs"]["Muscle"], d["morphs"]["Heavy"]], d["tete"], " v=", d["visage"].size())
	quit()
