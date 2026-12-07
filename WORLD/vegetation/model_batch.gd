class_name ModelBatch
extends RefCounted
## Extrait les maillages d'une scène glTF importée pour les instancier en MultiMesh.
## Retourne une liste de {mesh, xform}, xform = transformation du maillage par rapport à la racine du modèle.

static func parts(scene_path: String) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	var ps: PackedScene = load(scene_path) as PackedScene
	if ps == null:
		push_warning("Modèle introuvable: " + scene_path)
		return out
	var root: Node = ps.instantiate()
	_walk(root, Transform3D.IDENTITY, out)
	root.free()
	return out

static func _walk(n: Node, parent_xf: Transform3D, out: Array[Dictionary]) -> void:
	var xf: Transform3D = parent_xf
	if n is Node3D:
		xf = parent_xf * (n as Node3D).transform
	if n is MeshInstance3D and (n as MeshInstance3D).mesh != null:
		out.append({"mesh": (n as MeshInstance3D).mesh, "xform": xf})
	for c in n.get_children():
		_walk(c, xf, out)

static func triangle_count(parts_list: Array[Dictionary]) -> int:
	var t: int = 0
	for p in parts_list:
		var m: Mesh = p["mesh"]
		for s in m.get_surface_count():
			var arr: Array = m.surface_get_arrays(s)
			var idx: Variant = arr[Mesh.ARRAY_INDEX]
			if idx != null:
				t += (idx as PackedInt32Array).size() / 3
	return t
