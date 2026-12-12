class_name SoldatVariante
## Habille un soldat (même modèle) différemment pour simuler beaucoup de soldats :
## treillis (5 camouflages + olive uni), teinte de peau noire, casque / béret / tête nue,
## gilet porte-chargeurs, sac à dos, morphologie (morphs du modèle, vêtements suivent).

const CAMOS: Array = ["camo_foret.jpg", "camo_foret_sombre.jpg", "camo_tigre.jpg", "camo_olive.jpg", "camo_savane.jpg", "camo_vert_clair.jpg"]
const TEX_DIR: String = "res://ASSETS/textures/soldats/"
const TETES: Array = ["casque_olive", "casque_sable", "beret_rouge", "beret_vert", "beret_noir", "tete_nue", "casque_olive", "bonnet"]
## teintes multipliées sur la texture de peau noire (1 = base)
const PEAUX: Array = [Color(1, 1, 1), Color(0.85, 0.83, 0.83), Color(0.92, 0.9, 0.9), Color(0.74, 0.72, 0.72), Color(1.06, 1.03, 1.0)]

static var _tex_cache: Dictionary = {}
static var _chest_cache: Dictionary = {}

static func _tex(n: String) -> Texture2D:
	if not _tex_cache.has(n):
		_tex_cache[n] = load(TEX_DIR + n)
	return _tex_cache[n]

static func _mat(c: Color, rough: float = 0.85) -> StandardMaterial3D:
	var m: StandardMaterial3D = StandardMaterial3D.new()
	m.albedo_color = c
	m.roughness = rough
	return m

## Variante déterministe à partir d'un numéro (0 = tenue d'origine du héros).
## Sur un modèle qui contient « GiletSimple » (Android léger), afficher le gilet simplifié plutôt que le complet.
static var USE_SIMPLE_VEST: bool = true

const VISAGE: Array = [["Head-Type", "Head-InType"], ["Head-Wide", "Head-InWide"], ["Mouth_Big", "Mouth_Small"],
	["Mouth_Type", "Mouth_InType"], ["Eyes-Big", "Eyes-Small"], ["Eyes-Type", "Eyes-InType"], ["Nouse-Big", "Nouse-Small"],
	["Nouse-Type", "Nouse-InType"], ["Ears-Big", "Ears-Small"], ["Ears-Type", "Ears-InType"]]

static func describe(i: int) -> Dictionary:
	var r: RandomNumberGenerator = RandomNumberGenerator.new()
	r.seed = 1000 + i * 7919
	var d: Dictionary = {}
	d["camo"] = CAMOS[i % CAMOS.size()] if i > 0 else CAMOS[0]
	d["camo_bas"] = d["camo"] if r.randf() < 0.75 else CAMOS[r.randi() % CAMOS.size()]   # pantalon dépareillé parfois
	d["peau"] = PEAUX[r.randi() % PEAUX.size()] if i > 0 else PEAUX[0]
	d["tete"] = TETES[r.randi() % TETES.size()] if i > 0 else "casque_olive"
	d["gilet"] = r.randf() < 0.6 if i > 0 else false
	d["sac"] = r.randf() < 0.4 if i > 0 else false
	d["gilet_noir"] = r.randf() < 0.2
	# morphs qui ne changent pas la taille de la tête (Young / Skinny / Older la rétrécissent : casque et béret flotteraient)
	d["morphs"] = {"Muscle": r.randf_range(0.0, 0.35), "Heavy": r.randf_range(0.0, 0.35) if r.randf() < 0.4 else 0.0,
		"Angry": r.randf_range(0.0, 0.6)} if i > 0 else {}
	# visage : morphes du FBX Human ZBuilder (forme de tête, nez, bouche, yeux, oreilles), un côté de chaque paire
	var v: Dictionary = {}
	if i > 0:
		for pair in VISAGE:
			if r.randf() < 0.8:
				var lim: float = 0.6 if String(pair[0]).begins_with("Head-") else 1.0
				v[pair[r.randi() % 2]] = r.randf_range(0.25, lim)
	d["visage"] = v
	# carrure : hauteur et largeur (fonctionne aussi sur les versions légères, qui n'ont pas de morphs)
	var sx: float = r.randf_range(0.93, 1.08)
	var sz: float = lerpf(r.randf_range(0.93, 1.08), sx, 0.6)
	d["taille"] = Vector3(sx, r.randf_range(0.94, 1.06), sz) if i > 0 else Vector3.ONE
	return d

## Godot n'applique pas les poids de morphes par défaut du glTF : la version complète (morphes non « cuits »)
## s'affichait donc avec le corps de base du Human ZBuilder (ni Male, ni Afro), différent des versions légères
## (où ces morphes sont cuits dans le maillage). On remet ici les poids d'origine du fichier.
const MORPHES_BASE: Dictionary = {"Male": 1.0, "Afro": 1.0, "Muscle": 0.3}

static func morphes_de_base(model: Node3D) -> void:
	for mi in model.find_children("*", "MeshInstance3D", true, false):
		var m: MeshInstance3D = mi
		if m.mesh == null or m.mesh.get_blend_shape_count() == 0 or m.find_blend_shape_by_name("Male") < 0:
			continue
		for k in MORPHES_BASE:
			var idx: int = m.find_blend_shape_by_name(k)
			if idx >= 0:
				m.set_blend_shape_value(idx, MORPHES_BASE[k])

## Sommets tels qu'affichés au repos (maillage de base + morphes avec leurs poids actuels).
static func sommets_affiches(mi: MeshInstance3D) -> PackedVector3Array:
	var v: PackedVector3Array = mi.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
	var am: ArrayMesh = mi.mesh as ArrayMesh
	if am == null or am.get_blend_shape_count() == 0:
		return v
	var bs: Array = am.surface_get_blend_shape_arrays(0)
	var rel: bool = am.blend_shape_mode == Mesh.BLEND_SHAPE_MODE_RELATIVE
	var out: PackedVector3Array = v.duplicate()
	for k in bs.size():
		var w: float = mi.get_blend_shape_value(k)
		if w == 0.0:
			continue
		var t: PackedVector3Array = bs[k][Mesh.ARRAY_VERTEX]
		for i in out.size():
			out[i] += (t[i] if rel else t[i] - v[i]) * w
	return out

static var _crane_cache: Dictionary = {}

## Sommet du crâne (tel qu'affiché) dans le repère du BoneAttachment de la tête : sert à poser bérets et bonnets.
static func sommet_crane(model: Node3D, skel: Skeleton3D) -> Vector3:
	var hum: MeshInstance3D = null
	for h in model.find_children("Humain*", "MeshInstance3D", true, false):
		hum = h
	var hb: int = skel.find_bone("Head")
	if hum == null or hb < 0:
		return Vector3(0, 0.206, -0.03)
	var key: String = str(hum.mesh.get_instance_id())
	for k in hum.mesh.get_blend_shape_count():
		if hum.get_blend_shape_value(k) != 0.0:
			key += ",%d:%.2f" % [k, hum.get_blend_shape_value(k)]
	if not _crane_cache.has(key):
		var top: Vector3 = Vector3(0, -10, 0)
		for p in sommets_affiches(hum):
			if p.y > top.y:
				top = p
		_crane_cache[key] = top
	return skel.get_bone_global_rest(hb).affine_inverse() * (_crane_cache[key] as Vector3)

static func apply(model: Node3D, i: int) -> Dictionary:
	return apply_desc(model, describe(i))

## Applique une description complète (utilisé aussi par SoldatFardc pour les compagnons de Patrick).
static func apply_desc(model: Node3D, d: Dictionary) -> Dictionary:
	morphes_de_base(model)
	var skel: Skeleton3D = model.find_children("*", "Skeleton3D", true, false)[0]
	for mi in model.find_children("*", "MeshInstance3D", true, false):
		var m: MeshInstance3D = mi
		var nm: String = String(m.name)
		if nm.begins_with("Veste") or nm.begins_with("Pantalon"):
			var mat: StandardMaterial3D = (m.mesh.surface_get_material(0) as StandardMaterial3D).duplicate()
			mat.albedo_texture = _tex(d["camo"] if nm.begins_with("Veste") else d["camo_bas"])
			# tissu mat (pas de reflet « plastique ») ; métal / rugosité de la texture d'origine ignorés
			mat.roughness = 1.0
			mat.metallic = 0.0
			mat.roughness_texture = null
			mat.metallic_texture = null
			mat.metallic_specular = 0.25
			m.set_surface_override_material(0, mat)
			if nm.begins_with("VesteTorse"):
				m.visible = not d["gilet"]   # sous le gilet : inutile de l'afficher (et jamais de tissu qui traverse)
		elif nm.begins_with("Humain"):
			var ms: StandardMaterial3D = (m.mesh.surface_get_material(0) as StandardMaterial3D).duplicate()
			ms.albedo_color = d["peau"]
			ms.roughness = 0.78
			m.set_surface_override_material(0, ms)
		elif nm.begins_with("Gilet"):
			# gilet tactique en volume (maillage skinné, suit le corps) : visible seulement pour les variantes « gilet ».
			# Android léger : le gilet simplifié (~500 triangles) remplace le gilet complet s'il est présent.
			var has_simple: bool = not model.find_children("GiletSimple*", "MeshInstance3D", true, false).is_empty()
			var want_simple: bool = has_simple and USE_SIMPLE_VEST
			m.visible = d["gilet"] and (nm.begins_with("GiletSimple") == want_simple)
			var gc: Color = Color(0.2, 0.22, 0.15) if d["camo"] != "camo_savane.jpg" else Color(0.38, 0.33, 0.24)
			gc = d.get("kit_couleur", gc)
			if d.get("gilet_noir", false):
				gc = Color(0.07, 0.07, 0.065)
			var gm: StandardMaterial3D = _mat(gc, 0.95)
			gm.albedo_texture = _tex("toile_gilet.jpg")
			gm.uv1_triplanar = true
			gm.uv1_scale = Vector3(6, 6, 6)
			gm.cull_mode = BaseMaterial3D.CULL_DISABLED
			m.set_surface_override_material(0, gm)
		elif nm.begins_with("Rangers"):
			var bm: StandardMaterial3D = _mat(d.get("bottes_couleur", Color(0.045, 0.04, 0.035)), 0.5)
			bm.clearcoat_enabled = true
			bm.clearcoat = 0.3
			m.set_surface_override_material(0, bm)
		elif nm.begins_with("Casque"):
			var t: String = d["tete"]
			m.visible = t.begins_with("casque_")
			if m.visible:
				var hm: StandardMaterial3D = _mat(Color(0.75, 0.72, 0.62) if t == "casque_sable" else Color(0.85, 0.85, 0.85), 0.9)
				hm.albedo_texture = _tex("camo_savane.jpg" if t == "casque_sable" else d.get("camo_casque", d["camo"]))
				hm.uv1_triplanar = true
				hm.uv1_scale = Vector3(3, 3, 3)
				m.set_surface_override_material(0, hm)
			if not m.visible:
				d["crane"] = sommet_crane(model, skel)
				_head_gear(skel, m, t, d["crane"])
		for k in d["morphs"]:
			# le corps garde sa carrure d'origine (il est caché sous le tissu) : seul le visage change ;
			# sinon cou et trapèzes grossissent plus que la veste et la peau ressort
			if nm.begins_with("Humain") and k != "Angry":
				continue
			var idx: int = m.find_blend_shape_by_name(k)
			if idx >= 0:
				# morphe ajouté au poids d'origine (0,3 de Muscle sur la version complète ; déjà cuit sur les légères)
				var base: float = MORPHES_BASE.get(k, 0.0) if m.find_blend_shape_by_name("Male") >= 0 else 0.0
				m.set_blend_shape_value(idx, base + float(d["morphs"][k]))
		if nm.begins_with("Humain"):
			for k in d["visage"]:
				var vi: int = m.find_blend_shape_by_name(k)
				if vi >= 0:
					m.set_blend_shape_value(vi, d["visage"][k])
	if d["gilet"] or d["sac"]:
		_kit(model, skel, d)
	model.scale = d["taille"]
	return d

## Béret / bonnet : posés dans le repère du casque (enfant du même BoneAttachment « Head »).
## Casque : demi-sphère de rayon ~0,123 dont l'origine est au niveau du bord, Y vers le haut, +Z vers l'avant.
static func _head_gear(skel: Skeleton3D, casque: MeshInstance3D, t: String, crane: Vector3 = Vector3(0, 0.18, 0)) -> void:
	if t == "tete_nue" or not (t == "bonnet" or t.begins_with("beret")):
		return   # autres coiffures (bandana, chapeau de brousse, casquette) : posées par SoldatFardc
	var parent: Node3D = casque.get_parent() as Node3D
	var o: Vector3 = casque.position
	# hauteur calée sur le crâne affiché (sinon le sommet du crâne traverse le béret sur certaines versions)
	if t == "bonnet":
		o.y += maxf(0.0, crane.y + 0.028 - (o.y - 0.02 + 0.118))
	else:
		o.y += maxf(0.0, crane.y + 0.018 - (o.y + 0.022 + 0.055))
	var mi: MeshInstance3D = MeshInstance3D.new()
	var sp: SphereMesh = SphereMesh.new()
	if t == "bonnet":
		sp.radius = 0.11
		sp.height = 0.118
		sp.is_hemisphere = true
		mi.mesh = sp
		mi.material_override = _mat(Color(0.07, 0.08, 0.06), 0.97)
		mi.transform = Transform3D(Basis(Vector3(1, 0, 0), deg_to_rad(-8)).scaled(Vector3(0.9, 1.0, 1.06)), o + Vector3(0, -0.02, -0.014))
		parent.add_child(mi)
		return
	sp.radius = 0.124
	sp.height = 0.11
	mi.mesh = sp
	var col: Color = {"beret_rouge": Color(0.42, 0.03, 0.04), "beret_vert": Color(0.1, 0.17, 0.08), "beret_noir": Color(0.04, 0.04, 0.04)}[t]
	mi.material_override = _mat(col, 0.97)
	# penché vers la droite du soldat (-X, le modèle regarde +Z) et légèrement vers l'arrière
	var b: Basis = Basis(Vector3(0, 0, 1), deg_to_rad(16)) * Basis(Vector3(1, 0, 0), deg_to_rad(-8))
	mi.transform = Transform3D(b.scaled(Vector3(0.92, 1, 1)), o + Vector3(-0.02, 0.022, -0.012))
	parent.add_child(mi)
	var band: MeshInstance3D = MeshInstance3D.new()
	var cy: CylinderMesh = CylinderMesh.new()
	cy.top_radius = 0.106
	cy.bottom_radius = 0.108
	cy.height = 0.032
	band.mesh = cy
	band.material_override = _mat(Color(0.05, 0.035, 0.025), 0.5)
	band.transform = Transform3D(Basis(Vector3(1, 0, 0), deg_to_rad(-3)).scaled(Vector3(0.9, 1, 1.0)), o + Vector3(0, -0.008, -0.008))
	parent.add_child(band)
	# insigne
	var ins: MeshInstance3D = MeshInstance3D.new()
	var bx: BoxMesh = BoxMesh.new()
	bx.size = Vector3(0.016, 0.02, 0.005)
	ins.mesh = bx
	var im: StandardMaterial3D = _mat(Color(0.55, 0.45, 0.2), 0.4)
	im.metallic = 0.7
	ins.material_override = im
	ins.transform = Transform3D(Basis.IDENTITY, o + Vector3(0.03, -0.004, 0.106))
	parent.add_child(ins)

## Gilet porte-chargeurs (sur la poitrine) et sac à dos, attachés à l'os Spine2.
static func _kit(model: Node3D, skel: Skeleton3D, d: Dictionary) -> void:
	var bone: int = skel.find_bone("Spine2")
	if bone < 0:
		bone = skel.find_bone("UpperChest")
	if bone < 0:
		return
	var br: Transform3D = skel.get_bone_global_rest(bone)
	var veste: MeshInstance3D = null
	for mi in model.find_children("Veste*", "MeshInstance3D", true, false):
		veste = mi
	if veste == null:
		return
	var key: String = veste.mesh.resource_path + str(veste.mesh.get_instance_id()) + str(veste.get_blend_shape_value(0) if veste.mesh.get_blend_shape_count() > 0 else 0.0)
	if not _chest_cache.has(key):
		_chest_cache[key] = _chest_depth_v(sommets_affiches(veste), br.origin.y)
	var cd: Vector2 = _chest_cache[key]   # x = avant (z max), y = arrière (z min)
	var att: BoneAttachment3D = BoneAttachment3D.new()
	att.bone_name = skel.get_bone_name(bone)
	skel.add_child(att)
	var inv: Transform3D = br.affine_inverse()
	var y0: float = br.origin.y
	var kit_col: Color = Color(0.2, 0.22, 0.15) if d["camo"] != "camo_savane.jpg" else Color(0.38, 0.33, 0.24)
	kit_col = d.get("kit_couleur", kit_col)
	if d["gilet"] and model.find_children("Gilet*", "MeshInstance3D", true, false).is_empty():
		var plate: MeshInstance3D = MeshInstance3D.new()
		var bm: BoxMesh = BoxMesh.new()
		bm.size = Vector3(0.24, 0.21, 0.035)
		plate.mesh = bm
		plate.material_override = _mat(kit_col)
		plate.transform = inv * Transform3D(Basis(Vector3(1, 0, 0), deg_to_rad(-6)), Vector3(0, y0 - 0.035, cd.x - 0.006))
		att.add_child(plate)
		for k in 3:
			var p: MeshInstance3D = MeshInstance3D.new()
			var pm: BoxMesh = BoxMesh.new()
			pm.size = Vector3(0.065, 0.10, 0.032)
			p.mesh = pm
			p.material_override = _mat(kit_col * 0.85)
			p.transform = inv * Transform3D(Basis(Vector3(1, 0, 0), deg_to_rad(-6)), Vector3(-0.072 + k * 0.072, y0 - 0.085, cd.x + 0.022))
			att.add_child(p)
	if d["sac"]:
		# sac à dos arrondi (capsule aplatie) + rabat + sac de couchage roulé, couleur toile
		var toile: Color = Color(0.33, 0.33, 0.22) if d["camo"] != "camo_savane.jpg" else Color(0.45, 0.4, 0.3)
		toile = d.get("sac_couleur", toile)
		var bag: MeshInstance3D = MeshInstance3D.new()
		var cap: CapsuleMesh = CapsuleMesh.new()
		cap.radius = 0.10
		cap.height = 0.34
		bag.mesh = cap
		bag.material_override = _mat(toile, 0.95)
		bag.transform = inv * Transform3D(Basis(Vector3(1, 0, 0), deg_to_rad(6)).scaled(Vector3(1.1, 1.0, 0.5)), Vector3(0, y0 - 0.15, cd.y - 0.045))
		att.add_child(bag)
		var poche: MeshInstance3D = MeshInstance3D.new()
		var pc: CapsuleMesh = CapsuleMesh.new()
		pc.radius = 0.06
		pc.height = 0.16
		poche.mesh = pc
		poche.material_override = _mat(toile * 0.9, 0.95)
		poche.transform = inv * Transform3D(Basis.IDENTITY.scaled(Vector3(1.2, 1.0, 0.6)), Vector3(0, y0 - 0.22, cd.y - 0.11))
		att.add_child(poche)
		var roll: MeshInstance3D = MeshInstance3D.new()
		var cm: CylinderMesh = CylinderMesh.new()
		cm.top_radius = 0.045
		cm.bottom_radius = 0.045
		cm.height = 0.30
		roll.mesh = cm
		roll.material_override = _mat(Color(0.22, 0.24, 0.17), 0.95)
		roll.transform = inv * Transform3D(Basis(Vector3(0, 0, 1), PI / 2), Vector3(0, y0 + 0.03, cd.y - 0.06))
		att.add_child(roll)

## Profondeur de la poitrine (avant / arrière) à la hauteur de l'os, depuis les sommets de la veste.
static func _chest_depth(mesh: Mesh, y: float) -> Vector2:
	return _chest_depth_v(mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX], y)

static func _chest_depth_v(v: PackedVector3Array, y: float) -> Vector2:
	var zmax: float = -10.0
	var zmin: float = 10.0
	for p in v:
		if absf(p.y - (y - 0.05)) < 0.06 and absf(p.x) < 0.12:
			zmax = maxf(zmax, p.z)
			zmin = minf(zmin, p.z)
	if zmax < -5.0:
		return Vector2(0.14, -0.14)
	return Vector2(zmax, zmin)
