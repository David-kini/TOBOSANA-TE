class_name SoldatFardc
## Compagnons d'armes de Patrick (FARDC, armée congolaise). Même modèle que les soldats M23 (SoldatVariante),
## mais une tenue commune qui se reconnaît au premier coup d'œil :
##  - camouflage « feuilles » clair et fin (les M23 ont de grandes taches sombres),
##  - écusson du drapeau de la RDC sur la manche gauche, insigne d'unité sur la manche droite,
##  - équipement vert olive clair.
## Chaque compagnon a ensuite son propre style (coiffure, accessoires, carrure, visage).
## Prénoms donnés par dev (11/12) : Joel, Makwala (sergent), Chafu (mitrailleur), Lemba (radio), Lubuaku (éclaireur),
## Ebembe (infirmier), Zobalazo (recrue).

const KIT_FARDC: Color = Color(0.29, 0.31, 0.19)
const SAC_FARDC: Color = Color(0.36, 0.37, 0.24)

## nom -> description (mêmes clés que SoldatVariante.describe + « extras »)
const PROFILS: Dictionary = {
	"joel": {"prenom": "Joel", "titre": "Joel, frère d'armes de Patrick", "tete": "bandana", "gilet": true, "sac": false,
		"peau": Color(0.86, 0.84, 0.84), "taille": Vector3(0.97, 1.05, 0.97),
		"morphs": {"Muscle": 0.15, "Angry": 0.15},
		"visage": {"Nouse-Type": 0.6, "Mouth_Small": 0.4, "Eyes-Type": 0.5, "Ears-Small": 0.4},
		"extras": ["foulard"], "bandana_couleur": Color(0.12, 0.14, 0.09)},
	"sergent": {"prenom": "Makwala", "titre": "Makwala, sergent chef de groupe", "tete": "beret_vert", "gilet": true, "sac": false,
		"peau": Color(0.78, 0.76, 0.76), "taille": Vector3(1.04, 1.0, 1.04),
		"morphs": {"Muscle": 0.25, "Heavy": 0.2, "Angry": 0.45},
		"visage": {"Head-Wide": 0.4, "Nouse-Big": 0.6, "Mouth_Big": 0.5, "Eyes-Small": 0.5, "Ears-Type": 0.6},
		"extras": ["radio_epaule", "galons"]},
	"mitrailleur": {"prenom": "Chafu", "titre": "Chafu, mitrailleur", "tete": "tete_nue", "gilet": false, "sac": true,
		"peau": Color(0.72, 0.7, 0.7), "taille": Vector3(1.08, 1.02, 1.08),
		"morphs": {"Muscle": 0.35, "Heavy": 0.3, "Angry": 0.3},
		"visage": {"Head-Type": 0.5, "Nouse-Big": 0.8, "Mouth_Type": 0.6, "Eyes-InType": 0.6, "Ears-Big": 0.5},
		"extras": ["cartouchieres"]},
	"radio": {"prenom": "Lemba", "titre": "Lemba, opérateur radio", "tete": "casquette", "gilet": true, "sac": false,
		"peau": Color(0.95, 0.93, 0.92), "taille": Vector3(0.96, 0.98, 0.96),
		"morphs": {"Muscle": 0.05},
		"visage": {"Head-InType": 0.4, "Nouse-Small": 0.6, "Mouth_InType": 0.5, "Eyes-Big": 0.6, "Ears-InType": 0.5},
		"extras": ["radio_dos", "casque_audio"]},
	"eclaireur": {"prenom": "Lubuaku", "titre": "Lubuaku, éclaireur", "tete": "boonie", "gilet": false, "sac": false,
		"peau": Color(0.82, 0.8, 0.8), "taille": Vector3(0.95, 1.03, 0.95),
		"morphs": {"Muscle": 0.1, "Angry": 0.2},
		"visage": {"Head-InWide": 0.3, "Nouse-InType": 0.7, "Mouth_Small": 0.6, "Eyes-InType": 0.4, "Ears-Type": 0.4},
		"extras": ["lunettes", "foulard_beige", "chargeurs_poitrine"]},
	"infirmier": {"prenom": "Ebembe", "titre": "Ebembe, infirmier de combat", "tete": "casque_olive", "gilet": false, "sac": false,
		"peau": Color(1.02, 1.0, 0.98), "taille": Vector3(1.0, 0.99, 1.0),
		"morphs": {"Heavy": 0.12},
		"visage": {"Head-Wide": 0.25, "Nouse-Type": 0.4, "Mouth_Big": 0.3, "Eyes-Big": 0.4, "Ears-Big": 0.3},
		"extras": ["sac_medical", "brassard"]},
	"recrue": {"prenom": "Zobalazo", "titre": "Zobalazo, jeune recrue", "tete": "casque_olive", "gilet": false, "sac": true,
		"peau": Color(0.9, 0.88, 0.88), "taille": Vector3(0.94, 0.97, 0.94),
		"morphs": {},
		"visage": {"Head-InType": 0.3, "Nouse-Small": 0.4, "Mouth_Small": 0.5, "Eyes-Big": 0.8, "Ears-Big": 0.6},
		"camo": "fardc_feuilles_delave.jpg", "camo_bas": "camo_olive.jpg", "extras": []},
	# ---- 2012 : Patrick encore civil et des civils qui prennent les armes (vêtements civils, un peu d'équipement)
	"patrick_civil": {"titre": "Patrick en 2012 (civil armé)", "camp": "CIVIL", "tete": "tete_nue", "gilet": false, "sac": false,
		"peau": Color(0.9, 0.88, 0.88), "taille": Vector3(0.97, 1.0, 0.97), "morphs": {"Muscle": 0.12},
		"visage": {"Head-InType": 0.2, "Nouse-Type": 0.3, "Mouth_Small": 0.3, "Eyes-Big": 0.3},
		"camo": "civil_carreaux_bleu.jpg", "camo_bas": "civil_jean.jpg", "bottes_couleur": Color(0.16, 0.1, 0.06),
		"extras": ["sacoche"]},
	"civil_casquette": {"titre": "Civil armé (casquette rouge)", "camp": "CIVIL", "tete": "casquette", "coiffe_couleur": Color(0.4, 0.07, 0.05),
		"gilet": false, "sac": false, "peau": Color(0.8, 0.78, 0.78), "taille": Vector3(1.02, 0.98, 1.02), "morphs": {"Heavy": 0.15},
		"visage": {"Head-Wide": 0.3, "Nouse-Big": 0.5, "Mouth_Big": 0.4, "Ears-Big": 0.4},
		"camo": "civil_tshirt_jaune.jpg", "camo_bas": "civil_pantalon_kaki.jpg", "bottes_couleur": Color(0.05, 0.05, 0.05),
		"extras": ["une_cartouchiere"]},
	"civil_veste_armee": {"titre": "Civil armé (vieille veste militaire)", "camp": "CIVIL", "tete": "bandana", "bandana_couleur": Color(0.55, 0.1, 0.08),
		"gilet": false, "sac": false, "peau": Color(0.74, 0.72, 0.72), "taille": Vector3(0.96, 1.03, 0.96), "morphs": {"Muscle": 0.2, "Angry": 0.3},
		"visage": {"Head-InWide": 0.3, "Nouse-InType": 0.5, "Eyes-Type": 0.5},
		"camo": "fardc_feuilles_delave.jpg", "camo_bas": "civil_jean.jpg", "bottes_couleur": Color(0.12, 0.09, 0.06),
		"extras": []},
	"civil_wax": {"titre": "Civil armé (chemise en wax)", "camp": "CIVIL", "tete": "bonnet",
		"gilet": false, "sac": true, "sac_couleur": Color(0.25, 0.2, 0.15), "peau": Color(0.96, 0.94, 0.93), "taille": Vector3(0.95, 0.97, 0.95), "morphs": {},
		"visage": {"Head-Type": 0.4, "Mouth_Type": 0.4, "Eyes-Small": 0.4, "Ears-Type": 0.4},
		"camo": "civil_wax_vert.jpg", "camo_bas": "civil_pantalon_noir.jpg", "bottes_couleur": Color(0.05, 0.05, 0.05),
		"extras": []},
	"civil_chemise_noire": {"titre": "Civil armé (porte-chargeurs)", "camp": "CIVIL", "tete": "tete_nue",
		"gilet": false, "sac": false, "peau": Color(0.82, 0.8, 0.8), "taille": Vector3(1.0, 1.02, 1.0), "morphs": {"Muscle": 0.25},
		"visage": {"Head-Wide": 0.2, "Nouse-Big": 0.4, "Mouth_InType": 0.4, "Eyes-InType": 0.4},
		"camo": "civil_chemise_noire.jpg", "camo_bas": "fardc_feuilles_pantalon.jpg", "bottes_couleur": Color(0.05, 0.05, 0.05),
		"extras": ["chargeurs_poitrine"]},
	"civil_ancien": {"titre": "Civil armé (ancien, chemise kaki)", "camp": "CIVIL", "tete": "casquette", "coiffe_couleur": Color(0.6, 0.57, 0.48),
		"gilet": false, "sac": false, "peau": Color(0.86, 0.84, 0.84), "taille": Vector3(1.0, 0.96, 1.0), "morphs": {"Heavy": 0.2},
		"visage": {"Head-Wide": 0.4, "Nouse-Big": 0.7, "Mouth_Big": 0.3, "Eyes-Small": 0.6, "Ears-Big": 0.6},
		"camo": "civil_chemise_kaki.jpg", "camo_bas": "civil_pantalon_kaki.jpg", "bottes_couleur": Color(0.2, 0.13, 0.08),
		"extras": ["foulard_beige"]},
}

static func noms(camp: String = "") -> Array:
	var r: Array = []
	for k in PROFILS:
		if camp == "" or String(PROFILS[k].get("camp", "FARDC")) == camp:
			r.append(k)
	return r

## Accepte la clé du rôle (« sergent ») ou le prénom (« Makwala », sans tenir compte des majuscules).
static func cle(nom: String) -> String:
	if PROFILS.has(nom):
		return nom
	for k in PROFILS:
		if String(PROFILS[k].get("prenom", "")).to_lower() == nom.to_lower():
			return k
	return nom

static func describe(nom: String) -> Dictionary:
	nom = cle(nom)
	var p: Dictionary = PROFILS[nom]
	var d: Dictionary = {
		"camo": p.get("camo", "fardc_feuilles.jpg"), "camo_bas": p.get("camo_bas", "fardc_feuilles_pantalon.jpg"),
		"camo_casque": "fardc_feuilles_pantalon.jpg",
		"peau": p["peau"], "tete": p["tete"], "gilet": p["gilet"], "sac": p["sac"], "gilet_noir": false,
		"morphs": p["morphs"], "visage": p["visage"], "taille": p["taille"],
		"kit_couleur": KIT_FARDC, "sac_couleur": p.get("sac_couleur", SAC_FARDC), "camp": p.get("camp", "FARDC"), "nom": nom, "prenom": p.get("prenom", ""), "titre": p["titre"],
		"bottes_couleur": p.get("bottes_couleur", Color(0.045, 0.04, 0.035)), "coiffe_couleur": p.get("coiffe_couleur", null),
		"extras": p["extras"], "bandana_couleur": p.get("bandana_couleur", Color(0.2, 0.24, 0.14))}
	return d

static func apply(model: Node3D, nom: String) -> Dictionary:
	var d: Dictionary = SoldatVariante.apply_desc(model, describe(nom))
	var skel: Skeleton3D = model.find_children("*", "Skeleton3D", true, false)[0]
	var casque: MeshInstance3D = null
	for c in model.find_children("Casque*", "MeshInstance3D", true, false):
		casque = c
	if casque != null:
		d["crane"] = SoldatVariante.sommet_crane(model, skel)
		_coiffure(casque, d)
	for e in d["extras"]:
		_extra(model, skel, casque, String(e), d)
	return d

# ---------------------------------------------------------------- utilitaires
static func _mat(c: Color, rough: float = 0.9) -> StandardMaterial3D:
	var m: StandardMaterial3D = StandardMaterial3D.new()
	m.albedo_color = c
	m.roughness = rough
	return m

static func _camo_mat(n: String, scale: float) -> StandardMaterial3D:
	var m: StandardMaterial3D = _mat(Color(1, 1, 1), 1.0)
	m.albedo_texture = SoldatVariante._tex(n)
	m.uv1_triplanar = true
	m.uv1_scale = Vector3(scale, scale, scale)
	return m

static func _box(parent: Node3D, size: Vector3, mat: Material, xf: Transform3D) -> MeshInstance3D:
	var mi: MeshInstance3D = MeshInstance3D.new()
	var b: BoxMesh = BoxMesh.new()
	b.size = size
	mi.mesh = b
	mi.material_override = mat
	mi.transform = xf
	parent.add_child(mi)
	return mi

static func _cyl(parent: Node3D, r_top: float, r_bot: float, h: float, mat: Material, xf: Transform3D, seg: int = 16) -> MeshInstance3D:
	var mi: MeshInstance3D = MeshInstance3D.new()
	var c: CylinderMesh = CylinderMesh.new()
	c.top_radius = r_top
	c.bottom_radius = r_bot
	c.height = h
	c.radial_segments = seg
	c.rings = 1
	mi.mesh = c
	mi.material_override = mat
	mi.transform = xf
	parent.add_child(mi)
	return mi

static func _sphere(parent: Node3D, r: float, h: float, hemi: bool, mat: Material, xf: Transform3D) -> MeshInstance3D:
	var mi: MeshInstance3D = MeshInstance3D.new()
	var s: SphereMesh = SphereMesh.new()
	s.radius = r
	s.height = h
	s.is_hemisphere = hemi
	s.radial_segments = 20
	s.rings = 8
	mi.mesh = s
	mi.material_override = mat
	mi.transform = xf
	parent.add_child(mi)
	return mi

static func _torus(parent: Node3D, r_in: float, r_out: float, mat: Material, xf: Transform3D) -> MeshInstance3D:
	var mi: MeshInstance3D = MeshInstance3D.new()
	var t: TorusMesh = TorusMesh.new()
	t.inner_radius = r_in
	t.outer_radius = r_out
	t.rings = 20
	t.ring_segments = 8
	mi.mesh = t
	mi.material_override = mat
	mi.transform = xf
	parent.add_child(mi)
	return mi

## Rattache un nœud à un os ; renvoie [attache, inverse du repos de l'os] (positions données dans le repère du modèle au repos).
static func _attache(skel: Skeleton3D, noms_os: Array) -> Array:
	for n in noms_os:
		var b: int = skel.find_bone(n)
		if b >= 0:
			var att: BoneAttachment3D = BoneAttachment3D.new()
			att.bone_name = n
			skel.add_child(att)
			return [att, skel.get_bone_global_rest(b).affine_inverse(), skel.get_bone_global_rest(b)]
	return []

static var _crane_cache: Dictionary = {}

## Sommet du crâne dans le repère du casque (les versions légères ont un crâne un peu plus haut que la version complète).
static func _sommet_crane(model: Node3D, skel: Skeleton3D, casque: MeshInstance3D) -> Vector3:
	var hum: MeshInstance3D = null
	for h in model.find_children("Humain*", "MeshInstance3D", true, false):
		hum = h
	var hb: int = skel.find_bone("Head")
	if hum == null or hb < 0:
		return Vector3(0, 0.1, 0)
	var key: String = str(hum.mesh.get_instance_id())
	if not _crane_cache.has(key):
		var v: PackedVector3Array = SoldatVariante.sommets_affiches(hum)
		var top: Vector3 = Vector3(0, -10, 0)
		for p in v:
			if p.y > top.y:
				top = p
		_crane_cache[key] = top
	var t: Vector3 = _crane_cache[key]
	# sommet (repère du modèle au repos) -> repère de l'os Head -> repère du parent du casque (BoneAttachment Head)
	return skel.get_bone_global_rest(hb).affine_inverse() * t

# ---------------------------------------------------------------- coiffures (repère du casque : origine au bord, +Z devant)
static func _coiffure(casque: MeshInstance3D, d: Dictionary) -> void:
	var t: String = d["tete"]
	var parent: Node3D = casque.get_parent() as Node3D
	var o: Vector3 = casque.position
	match t:
		"bandana":
			var m: StandardMaterial3D = _mat(d["bandana_couleur"], 0.95)
			# hauteur réglée sur le sommet du crâne de ce modèle (5 mm de tissu au-dessus)
			var sommet: float = (d["crane"] as Vector3).y + 0.016
			var dy: float = sommet - (o.y - 0.036 + 0.116 * 0.88)
			o.y += dy
			_sphere(parent, 0.116, 0.116, true, m, Transform3D(Basis(Vector3(1, 0, 0), deg_to_rad(-12)).scaled(Vector3(0.92, 0.88, 1.03)), o + Vector3(0, -0.036, -0.012)))
			print_verbose("bandana crane ", d["crane"], " dy ", dy)
			# nœud et pans à l'arrière
			_box(parent, Vector3(0.04, 0.03, 0.025), m, Transform3D(Basis.IDENTITY, o + Vector3(0, -0.035, -0.112)))
			_box(parent, Vector3(0.022, 0.08, 0.006), m, Transform3D(Basis(Vector3(0, 0, 1), deg_to_rad(12)), o + Vector3(0.012, -0.085, -0.118)))
			_box(parent, Vector3(0.022, 0.07, 0.006), m, Transform3D(Basis(Vector3(0, 0, 1), deg_to_rad(-15)), o + Vector3(-0.012, -0.08, -0.116)))
		"boonie":
			var cm: StandardMaterial3D = _camo_mat("fardc_feuilles_pantalon.jpg", 6.0)
			_cyl(parent, 0.095, 0.112, 0.075, cm, Transform3D(Basis.IDENTITY.scaled(Vector3(0.92, 1, 1.05)), o + Vector3(0, 0.025, -0.012)))
			_sphere(parent, 0.095, 0.04, true, cm, Transform3D(Basis.IDENTITY.scaled(Vector3(0.92, 1, 1.05)), o + Vector3(0, 0.06, -0.012)))
			_cyl(parent, 0.19, 0.19, 0.008, cm, Transform3D(Basis(Vector3(1, 0, 0), deg_to_rad(-4)).scaled(Vector3(0.95, 1, 1.0)), o + Vector3(0, -0.012, -0.008)), 24)
			_cyl(parent, 0.114, 0.114, 0.014, _mat(Color(0.2, 0.2, 0.13)), Transform3D(Basis.IDENTITY.scaled(Vector3(0.92, 1, 1.05)), o + Vector3(0, 0.0, -0.012)))
		"casquette":
			var cm2: StandardMaterial3D = _camo_mat("fardc_feuilles_pantalon.jpg", 6.0) if d.get("coiffe_couleur") == null else _mat(d["coiffe_couleur"], 0.9)
			# calotte posée sur le sommet du crâne (1,5 cm de marge)
			var cy: float = (d["crane"] as Vector3).y + 0.015 - 0.1 * 0.9
			_sphere(parent, 0.116, 0.1, true, cm2, Transform3D(Basis(Vector3(1, 0, 0), deg_to_rad(-6)).scaled(Vector3(0.92, 0.9, 1.04)), Vector3(o.x, cy, o.z - 0.01)))
			o.y = cy + 0.004
			_box(parent, Vector3(0.15, 0.008, 0.075), cm2, Transform3D(Basis(Vector3(1, 0, 0), deg_to_rad(10)), o + Vector3(0, -0.006, 0.128)))

# ---------------------------------------------------------------- accessoires
static func _extra(model: Node3D, skel: Skeleton3D, casque: MeshInstance3D, e: String, d: Dictionary) -> void:
	var kit: StandardMaterial3D = _mat(KIT_FARDC, 0.95)
	match e:
		"foulard", "foulard_beige":
			var a: Array = _attache(skel, ["Neck"])
			if a.is_empty(): return
			var rest: Transform3D = a[2]
			var col: Color = Color(0.13, 0.15, 0.1) if e == "foulard" else Color(0.55, 0.49, 0.36)
			var xf: Transform3D = a[1] * Transform3D(Basis(Vector3(1, 0, 0), deg_to_rad(-14)).scaled(Vector3(1.0, 1.5, 0.95)), rest.origin + Vector3(0, -0.03, -0.004))
			_torus(a[0], 0.056, 0.078, _mat(col, 0.97), xf)
		"lunettes":
			if casque == null: return
			var p: Node3D = casque.get_parent() as Node3D
			var o: Vector3 = casque.position
			var vm: StandardMaterial3D = _mat(Color(0.02, 0.02, 0.025), 0.15)
			vm.metallic = 0.3
			for sx in [-1.0, 1.0]:
				_box(p, Vector3(0.042, 0.026, 0.006), vm, Transform3D(Basis(Vector3(0, 1, 0), deg_to_rad(-10 * sx)), o + Vector3(0.034 * sx, -0.072, 0.084)))
				_box(p, Vector3(0.004, 0.006, 0.1), vm, Transform3D(Basis.IDENTITY, o + Vector3(0.071 * sx, -0.066, 0.034)))
			_box(p, Vector3(0.026, 0.006, 0.006), vm, Transform3D(Basis.IDENTITY, o + Vector3(0, -0.064, 0.088)))
		"casque_audio":
			if casque == null: return
			var p2: Node3D = casque.get_parent() as Node3D
			var o2: Vector3 = casque.position
			var hm: StandardMaterial3D = _mat(Color(0.06, 0.06, 0.055), 0.6)
			for sx in [-1.0, 1.0]:
				_cyl(p2, 0.032, 0.032, 0.028, hm, Transform3D(Basis(Vector3(0, 0, 1), PI / 2), o2 + Vector3(0.088 * sx, -0.06, -0.005)))
			# micro
			_box(p2, Vector3(0.006, 0.006, 0.08), hm, Transform3D(Basis(Vector3(0, 1, 0), deg_to_rad(-25)), o2 + Vector3(0.075, -0.09, 0.05)))
		"bracelet":
			var a2: Array = _attache(skel, ["LeftHand"])
			if a2.is_empty(): return
			_torus(a2[0], 0.03, 0.038, _mat(Color(0.5, 0.08, 0.05), 0.8), a2[1] * Transform3D(Basis(Vector3(0, 0, 1), PI / 2), (a2[2] as Transform3D).origin))
		_:
			_extra_corps(model, skel, e, d, kit)

static func _extra_corps(model: Node3D, skel: Skeleton3D, e: String, d: Dictionary, kit: StandardMaterial3D) -> void:
	var a: Array = _attache(skel, ["Spine2", "UpperChest", "Chest"])
	if a.is_empty(): return
	var att: Node3D = a[0]
	var inv: Transform3D = a[1]
	var y0: float = (a[2] as Transform3D).origin.y
	var cd: Vector2 = Vector2(0.14, -0.14)
	for mi in model.find_children("Veste*", "MeshInstance3D", true, false):
		cd = SoldatVariante._chest_depth_v(SoldatVariante.sommets_affiches(mi), y0)
	var front: float = cd.x + (0.03 if d["gilet"] else 0.0)
	match e:
		"cartouchieres", "une_cartouchiere":
			# deux bandes de munitions croisées sur la poitrine (laiton + maillons sombres)
			var laiton: StandardMaterial3D = _mat(Color(0.62, 0.48, 0.2), 0.35)
			laiton.metallic = 0.8
			var noir: StandardMaterial3D = _mat(Color(0.08, 0.08, 0.07), 0.5)
			for sx in ([1.0] if e == "une_cartouchiere" else [-1.0, 1.0]):
				var ang: float = deg_to_rad(38.0 * sx)
				var b: Basis = Basis(Vector3(0, 0, 1), ang)
				var c: Vector3 = Vector3(0, y0 + 0.01, front + 0.03 + (0.008 if sx > 0 else 0.0))
				_box(att, Vector3(0.055, 0.3, 0.014), noir, inv * Transform3D(b, c))
				for k in 7:
					var off: Vector3 = b * Vector3(0, -0.12 + k * 0.04, 0.0)
					_cyl(att, 0.008, 0.008, 0.06, laiton, inv * Transform3D(b * Basis(Vector3(0, 0, 1), PI / 2), c + off + Vector3(0, 0, 0.01)), 6)
			# sangle dorsale (même bande, dans le dos)
			_box(att, Vector3(0.05, 0.36, 0.012), noir, inv * Transform3D(Basis(Vector3(0, 0, 1), deg_to_rad(-38)), Vector3(0, y0 - 0.01, cd.y - 0.01)))
		"sacoche":
			# sacoche en toile portée en bandoulière (épaule droite -> hanche gauche)
			var tm: StandardMaterial3D = _mat(Color(0.32, 0.24, 0.16), 0.95)
			_box(att, Vector3(0.035, 0.36, 0.01), tm, inv * Transform3D(Basis(Vector3(0, 0, 1), deg_to_rad(-34)), Vector3(0, y0 + 0.0, front + 0.006)))
			_box(att, Vector3(0.035, 0.36, 0.01), tm, inv * Transform3D(Basis(Vector3(0, 0, 1), deg_to_rad(-34)), Vector3(0, y0 + 0.0, cd.y - 0.006)))
			var h2: Array = _attache(skel, ["Hips"])
			if not h2.is_empty():
				_box(h2[0], Vector3(0.07, 0.17, 0.2), tm, h2[1] * Transform3D(Basis.IDENTITY, (h2[2] as Transform3D).origin + Vector3(0.17, -0.02, 0.0)))
		"radio_dos":
			var rm: StandardMaterial3D = _mat(Color(0.22, 0.24, 0.16), 0.8)
			_box(att, Vector3(0.24, 0.3, 0.11), rm, inv * Transform3D(Basis(Vector3(1, 0, 0), deg_to_rad(6)), Vector3(0, y0 - 0.1, cd.y - 0.07)))
			_box(att, Vector3(0.2, 0.06, 0.02), _mat(Color(0.08, 0.08, 0.07), 0.6), inv * Transform3D(Basis.IDENTITY, Vector3(0, y0 + 0.02, cd.y - 0.13)))
			var ant: StandardMaterial3D = _mat(Color(0.05, 0.05, 0.05), 0.5)
			_cyl(att, 0.003, 0.006, 0.95, ant, inv * Transform3D(Basis(Vector3(0, 0, 1), deg_to_rad(-12)).rotated(Vector3(1, 0, 0), deg_to_rad(-8)), Vector3(0.14, y0 + 0.42, cd.y - 0.1)), 6)
			# combiné sur la bretelle gauche
			_box(att, Vector3(0.04, 0.09, 0.03), ant, inv * Transform3D(Basis.IDENTITY, Vector3(0.09, y0 + 0.07, front + 0.012)))
		"radio_epaule":
			var bl: StandardMaterial3D = _mat(Color(0.06, 0.06, 0.055), 0.5)
			_box(att, Vector3(0.05, 0.11, 0.03), bl, inv * Transform3D(Basis(Vector3(0, 0, 1), deg_to_rad(-10)), Vector3(0.095, y0 + 0.06, front + 0.018)))
			_cyl(att, 0.004, 0.004, 0.12, bl, inv * Transform3D(Basis.IDENTITY, Vector3(0.1, y0 + 0.17, front + 0.015)), 6)
		"chargeurs_poitrine":
			# petit porte-chargeurs sans gilet (chest rig) : 3 poches + sangles
			_box(att, Vector3(0.24, 0.1, 0.035), kit, inv * Transform3D(Basis(Vector3(1, 0, 0), deg_to_rad(-6)), Vector3(0, y0 - 0.09, front + 0.012)))
			for k in 3:
				_box(att, Vector3(0.062, 0.12, 0.035), _mat(KIT_FARDC * 0.85, 0.95), inv * Transform3D(Basis(Vector3(1, 0, 0), deg_to_rad(-6)), Vector3(-0.07 + k * 0.07, y0 - 0.07, front + 0.03)))
			for sx in [-1.0, 1.0]:
				_box(att, Vector3(0.035, 0.26, 0.012), kit, inv * Transform3D(Basis(Vector3(0, 0, 1), deg_to_rad(-6 * sx)), Vector3(0.08 * sx, y0 + 0.06, front + 0.004)))
		"galons":
			# trois chevrons jaunes sur la poitrine (grade de sergent)
			var jm: StandardMaterial3D = _mat(Color(0.85, 0.7, 0.15), 0.5)
			for k in 3:
				for sx in [-1.0, 1.0]:
					_box(att, Vector3(0.028, 0.006, 0.004), jm, inv * Transform3D(Basis(Vector3(0, 0, 1), deg_to_rad(30 * sx)), Vector3(-0.07 + 0.011 * sx, y0 + 0.03 + k * 0.012, front + 0.055)))
		"sac_medical", "brassard":
			if e == "brassard":
				var b2: Array = _attache(skel, ["LeftUpperArm"])
				if b2.is_empty(): return
				var r2: Transform3D = b2[2]
				# brassard blanc à croix verte (pas de croix rouge : emblème protégé)
				_box(b2[0], Vector3(0.09, 0.05, 0.004), _mat(Color(0.9, 0.9, 0.86), 0.9), b2[1] * Transform3D(Basis(Vector3(0, 1, 0), PI / 2), r2.origin + Vector3(0.11, -0.09, 0.0)))
				return
			var h: Array = _attache(skel, ["Hips"])
			if h.is_empty(): return
			var hr: Transform3D = h[2]
			var sm: StandardMaterial3D = _mat(Color(0.3, 0.33, 0.2), 0.95)
			_box(h[0], Vector3(0.1, 0.2, 0.24), sm, h[1] * Transform3D(Basis.IDENTITY, hr.origin + Vector3(0.17, -0.05, -0.01)))
			# bandoulière
			_box(att, Vector3(0.04, 0.42, 0.012), sm, inv * Transform3D(Basis(Vector3(0, 0, 1), deg_to_rad(35)), Vector3(0, y0 - 0.02, front + 0.008)))
			# croix verte sur le rabat
			_box(h[0], Vector3(0.004, 0.06, 0.02), _mat(Color(0.9, 0.9, 0.86)), h[1] * Transform3D(Basis.IDENTITY, hr.origin + Vector3(0.222, -0.03, -0.01)))
			_box(h[0], Vector3(0.004, 0.02, 0.06), _mat(Color(0.9, 0.9, 0.86)), h[1] * Transform3D(Basis.IDENTITY, hr.origin + Vector3(0.222, -0.03, -0.01)))
