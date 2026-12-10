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

## Charge un glTF NON importé (ex. .arbre : même format que .gltf) avec GLTFDocument. Résultat mis en cache.
## Les feuilles passent en découpe alpha (plus rapide et ombres correctes que le mélange).
static var _runtime_cache: Dictionary = {}

static func parts_runtime(file_path: String) -> Array[Dictionary]:
	if _runtime_cache.has(file_path):
		return _runtime_cache[file_path]
	var out: Array[Dictionary] = []
	var doc: GLTFDocument = GLTFDocument.new()
	var st: GLTFState = GLTFState.new()
	if doc.append_from_file(ProjectSettings.globalize_path(file_path), st) != OK:
		push_warning("Modèle introuvable: " + file_path)
		return out
	var root: Node = doc.generate_scene(st)
	_walk(root, Transform3D.IDENTITY, out)
	for part in out:
		var m: Mesh = part["mesh"]
		for i in m.get_surface_count():
			var mat: Material = m.surface_get_material(i)
			if mat is BaseMaterial3D and (mat as BaseMaterial3D).transparency == BaseMaterial3D.TRANSPARENCY_ALPHA:
				var bm: BaseMaterial3D = mat
				bm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
				bm.alpha_scissor_threshold = 0.5
				bm.cull_mode = BaseMaterial3D.CULL_DISABLED
	root.free()
	_runtime_cache[file_path] = out
	return out

static func _walk(n: Node, parent_xf: Transform3D, out: Array[Dictionary]) -> void:
	var xf: Transform3D = parent_xf
	if n is Node3D:
		xf = parent_xf * (n as Node3D).transform
	if n is MeshInstance3D and (n as MeshInstance3D).mesh != null:
		out.append({"mesh": (n as MeshInstance3D).mesh, "xform": xf, "name": String(n.name)})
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
