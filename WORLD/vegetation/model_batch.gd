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
	var gpath: String = ProjectSettings.globalize_path(file_path)
	if FileAccess.file_exists(gpath):
		if doc.append_from_file(gpath, st) != OK:
			push_warning("Modèle illisible: " + file_path)
			return out
	else:
		# jeu exporté : res:// est dans le .pck, pas sur le disque -> lecture par FileAccess, ressources voisines (.bin, textures) relues depuis le pck
		var bytes: PackedByteArray = _absolutise(FileAccess.get_file_as_bytes(file_path), file_path.get_base_dir())
		if bytes.is_empty() or doc.append_from_buffer(bytes, "res://", st) != OK:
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

## Dans un .pck les chemins « dossier/../autre » ne se résolvent pas : on réécrit les uri du glTF en chemins res:// simplifiés.
static func _absolutise(bytes: PackedByteArray, base: String) -> PackedByteArray:
	if bytes.is_empty():
		return bytes
	var data: Variant = JSON.parse_string(bytes.get_string_from_utf8())
	if not (data is Dictionary):
		return bytes
	for key in ["buffers", "images"]:
		if data.has(key):
			for e in data[key]:
				var u: String = String(e.get("uri", ""))
				if u != "" and not u.begins_with("data:") and not u.begins_with("res://"):
					e["uri"] = base.path_join(u.uri_decode()).simplify_path().trim_prefix("res://")   # relatif à la racine res://
	return JSON.stringify(data).to_utf8_buffer()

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

static var _simples: Dictionary = {}
## Version simplifiée d'un maillage (profils modestes) : niveau de détail calculé par Godot (meshoptimizer),
## le plus détaillé qui reste sous tris_max triangles. Le maillage d'origine n'est pas modifié. Résultat mis en cache.
static func simplifie(mesh: Mesh, tris_max: int) -> Mesh:
	if mesh == null or tris_max <= 0:
		return mesh
	var cle: String = "%d_%d" % [mesh.get_instance_id(), tris_max]
	if _simples.has(cle):
		return _simples[cle]
	var out: ArrayMesh = ArrayMesh.new()
	var change: bool = false
	for si in mesh.get_surface_count():
		var a: Array = mesh.surface_get_arrays(si)
		var mat: Material = mesh.surface_get_material(si)
		var idx: PackedInt32Array = a[Mesh.ARRAY_INDEX] if a[Mesh.ARRAY_INDEX] != null else PackedInt32Array()
		var lods: Dictionary = {}
		if idx.size() / 3 > tris_max:
			var im: ImporterMesh = ImporterMesh.new()
			im.add_surface(Mesh.PRIMITIVE_TRIANGLES, a, [], {}, mat)
			im.generate_lods(25.0, 60.0, [])
			var meilleur: PackedInt32Array = idx
			var choisi: int = -1
			for li in im.get_surface_lod_count(0):
				var l: PackedInt32Array = im.get_surface_lod_indices(0, li)
				meilleur = l
				choisi = li
				if l.size() / 3 <= tris_max:
					break
			if meilleur.size() >= 3:
				a[Mesh.ARRAY_INDEX] = meilleur
				change = true
				# niveaux encore plus simples gardés pour le lointain (LOD automatique de Godot, comme le modèle importé)
				for li in range(choisi + 1, im.get_surface_lod_count(0)):
					lods[im.get_surface_lod_size(0, li)] = im.get_surface_lod_indices(0, li)
		out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a, [], lods)
		out.surface_set_material(si, mat)
	var r: Mesh = out if change else mesh
	_simples[cle] = r
	return r
