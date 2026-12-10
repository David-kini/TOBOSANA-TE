"""
maisons_africaines.py : génère 10 maisons de village de l'Est de la RDC (Kivu) pour « L'EST N'OUBLIE PAS ».

Chaque maison est construite en géométrie réelle (murs épais avec ouvertures, linteaux, portes, volets,
toits en tôle ou en chaume avec débord, vérandas, soubassement), texturée avec des textures photo
Poly Haven (CC0) et exportée en glTF (textures partagées) pour Godot 4. Option : rendus de contrôle Cycles.

Utilisation
  Blender 4.x :   blender -b -P maisons_africaines.py -- --textures DOSSIER --out DOSSIER [--render DOSSIER] [--only 3]
  Module bpy :    python3.11 maisons_africaines.py --textures DOSSIER --out DOSSIER [--render DOSSIER]
  Dans Blender (onglet Scripting) : régler TEXTURES_DIR et OUT_DIR ci-dessous puis « Run Script ».

DOSSIER de textures : un sous-dossier par texture Poly Haven, ex. corrugated_iron/corrugated_iron_Diffuse_1k.jpg
(dans le dépôt : ASSETS/source/polyhaven/textures). Sans textures, le script utilise des couleurs unies.

Unités : mètres. Origine de chaque maison : centre au sol. Les fondations descendent sous le sol (0,6 m)
pour poser la maison sur un terrain en pente sans qu'elle flotte.
"""
import bpy
import bmesh
import math
import os
import random
import sys
import argparse
from mathutils import Vector, Matrix

TEXTURES_DIR = ""   # utilisé si --textures n'est pas donné (ex. dans l'interface de Blender)
OUT_DIR = ""        # idem pour --out

# ---------------------------------------------------------------------------
# Matériaux : clé -> (texture Poly Haven, taille d'une répétition en m, teinte multipliée, rugosité, métal)
# ---------------------------------------------------------------------------
MATS = {
    "pise":          ("red_plaster_weathered", 2.2, (0.62, 0.46, 0.35), 0.95, 0.0),  # terre crépie (case en pisé)
    "pise_sombre":   ("red_plaster_weathered", 2.2, (0.42, 0.30, 0.23), 0.95, 0.0),  # éclaboussures de boue en bas du mur
    "brique":        ("large_red_bricks", 1.0, (0.78, 0.60, 0.50), 0.9, 0.0),       # briques cuites
    "adobe":         ("brown_brick_02", 1.3, (0.80, 0.62, 0.50), 0.95, 0.0),         # briques de terre séchée
    "crepi_creme":   ("plastered_wall_02", 2.5, (1.0, 0.92, 0.78), 0.9, 0.0),
    "crepi_ocre":    ("plastered_wall_02", 2.5, (0.95, 0.72, 0.45), 0.9, 0.0),
    "crepi_vert":    ("plastered_wall_02", 2.5, (0.62, 0.78, 0.62), 0.9, 0.0),
    "crepi_bleu":    ("blue_plaster_weathered", 2.5, (1.0, 1.0, 1.0), 0.9, 0.0),
    "crepi_blanc":   ("white_stucco_02", 2.5, (0.95, 0.94, 0.90), 0.9, 0.0),
    "crepi_abime":   ("damaged_plaster", 2.5, (0.95, 0.90, 0.85), 0.95, 0.0),
    "brique_peinte": ("painted_worn_brick", 2.0, (1.0, 1.0, 1.0), 0.9, 0.0),
    "soubassement":  ("concrete_floor_painted", 2.0, (0.75, 0.70, 0.65), 0.9, 0.0),
    "ciment":        ("concrete_floor_painted", 2.5, (1.0, 0.97, 0.92), 0.85, 0.0),
    "tole":          ("worn_corrugated_iron", 1.4, (0.72, 0.70, 0.66), 0.55, 0.6),
    "tole_neuve":    ("corrugated_iron", 1.4, (0.80, 0.82, 0.82), 0.4, 0.8),
    "tole_rouille":  ("rusty_corrugated_iron", 1.4, (1.0, 1.0, 1.0), 0.7, 0.3),
    "chaume":        ("thatch_roof_angled", 2.0, (0.78, 0.62, 0.42), 1.0, 0.0),
    "chaume_clair":  ("reed_roof_04", 2.0, (0.85, 0.75, 0.6), 1.0, 0.0),
    "planches":      ("weathered_planks", 1.6, (1.0, 1.0, 1.0), 0.9, 0.0),
    "bois_brut":     ("rough_wood", 1.2, (1.0, 1.0, 1.0), 0.9, 0.0),
    "bois_peint_bleu": ("rough_wood", 1.2, (0.45, 0.65, 0.95), 0.8, 0.0),
    "bois_peint_vert": ("rough_wood", 1.2, (0.45, 0.85, 0.55), 0.8, 0.0),
    "planches_horiz": ("wood_planks", 1.6, (0.9, 0.85, 0.8), 0.9, 0.0),
    "rideau_metal":  ("painted_metal_shutter", 1.5, (1.0, 1.0, 1.0), 0.6, 0.5),
    "porte_metal":   ("rusted_shutter", 1.5, (1.0, 1.0, 1.0), 0.6, 0.5),
    "rouille":       ("rust_coarse_01", 1.5, (1.0, 1.0, 1.0), 0.8, 0.4),
    "pierre":        ("concrete_floor_painted", 0.8, (0.55, 0.53, 0.50), 0.95, 0.0),
    "suie":          ("rust_coarse_01", 1.5, (0.18, 0.16, 0.15), 1.0, 0.0),
    # couleurs unies (petits objets)
    "jaune_plastique": (None, 1.0, (0.85, 0.50, 0.01), 0.5, 0.0),
    "bleu_plastique":  (None, 1.0, (0.08, 0.25, 0.65), 0.5, 0.0),
    "marmite":         (None, 1.0, (0.08, 0.08, 0.08), 0.4, 0.8),
    "vitre_sale":      (None, 1.0, (0.15, 0.17, 0.17), 0.2, 0.0),
    "corde":           (None, 1.0, (0.55, 0.45, 0.30), 1.0, 0.0),
    "tissu_rouge":     (None, 1.0, (0.60, 0.10, 0.08), 1.0, 0.0),
    "tissu_jaune":     (None, 1.0, (0.85, 0.65, 0.15), 1.0, 0.0),
}


# ---------------------------------------------------------------------------
# Outils de base
# ---------------------------------------------------------------------------
class Ctx:
    tex_dir = ""
    rng = random.Random(1)
    mat_cache = {}


def mat(key):
    if key in Ctx.mat_cache:
        return Ctx.mat_cache[key]
    tex, tile, tint, rough, metal = MATS[key]
    m = bpy.data.materials.new(key)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    base = None
    if tex and Ctx.tex_dir:
        d = os.path.join(Ctx.tex_dir, tex)
        diff = os.path.join(d, f"{tex}_Diffuse_1k.jpg")
        nor = os.path.join(d, f"{tex}_nor_gl_1k.jpg")
        arm = os.path.join(d, f"{tex}_arm_1k.jpg")
        if os.path.exists(diff):
            base = nt.nodes.new("ShaderNodeTexImage")
            base.image = bpy.data.images.load(diff, check_existing=True)
            if tint != (1.0, 1.0, 1.0):
                mix = nt.nodes.new("ShaderNodeMix")
                mix.data_type = "RGBA"
                mix.blend_type = "MULTIPLY"
                mix.inputs[0].default_value = 1.0
                nt.links.new(base.outputs["Color"], mix.inputs[6])
                mix.inputs[7].default_value = (*tint, 1.0)
                nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
            else:
                nt.links.new(base.outputs["Color"], bsdf.inputs["Base Color"])
            if os.path.exists(nor):
                n_img = nt.nodes.new("ShaderNodeTexImage")
                n_img.image = bpy.data.images.load(nor, check_existing=True)
                n_img.image.colorspace_settings.name = "Non-Color"
                nmap = nt.nodes.new("ShaderNodeNormalMap")
                nmap.inputs["Strength"].default_value = 2.0 if "corrugated" in tex or "thatch" in tex or "reed" in tex else 1.2
                nt.links.new(n_img.outputs["Color"], nmap.inputs["Color"])
                nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
            if os.path.exists(arm):
                a_img = nt.nodes.new("ShaderNodeTexImage")
                a_img.image = bpy.data.images.load(arm, check_existing=True)
                a_img.image.colorspace_settings.name = "Non-Color"
                sep = nt.nodes.new("ShaderNodeSeparateColor")
                nt.links.new(a_img.outputs["Color"], sep.inputs["Color"])
                nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
                nt.links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])
    if base is None:
        bsdf.inputs["Base Color"].default_value = (*_fallback_color(key, tint), 1.0)
    m["tile_m"] = tile
    Ctx.mat_cache[key] = m
    return m


def _fallback_color(key, tint):
    base = {"pise": (0.55, 0.33, 0.22), "brique": (0.55, 0.25, 0.18), "adobe": (0.6, 0.42, 0.28),
            "tole": (0.55, 0.56, 0.56), "tole_rouille": (0.45, 0.22, 0.12), "chaume": (0.55, 0.45, 0.28),
            "planches": (0.35, 0.28, 0.22)}.get(key.split("_")[0], (0.6, 0.6, 0.6))
    return tuple(b * t for b, t in zip(base, tint))


def new_obj(name, bm, material_keys):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    for k in material_keys:
        ob.data.materials.append(mat(k))
    return ob


def box(name, size, loc, mkey, rot_z=0.0, rot=None):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    m = Matrix.Translation(Vector(loc))
    if rot is not None:
        m = m @ rot
    else:
        m = m @ Matrix.Rotation(rot_z, 4, "Z")
    bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
    return new_obj(name, bm, [mkey])


def cyl(name, r, h, loc, mkey, seg=12, r2=None, rot=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=h)
    m = Matrix.Translation(Vector(loc))
    if rot is not None:
        m = m @ rot
    bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
    return new_obj(name, bm, [mkey])


def rock(name, r, loc, mkey="pierre"):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r)
    for v in bm.verts:
        v.co *= 0.75 + 0.5 * Ctx.rng.random()
        v.co.z *= 0.6
    bmesh.ops.translate(bm, vec=Vector(loc), verts=bm.verts)
    return new_obj(name, bm, [mkey])


def apply_boolean(ob, cutters, op="DIFFERENCE"):
    """Soustrait les objets « cutters » de ob (solveur EXACT), applique, supprime les cutters."""
    if not cutters:
        return ob
    for c in cutters:
        mod = ob.modifiers.new("b", "BOOLEAN")
        mod.operation = op
        mod.solver = "EXACT"
        mod.object = c
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    me = bpy.data.meshes.new_from_object(ev)
    ob.modifiers.clear()
    old = ob.data
    ob.data = me
    bpy.data.meshes.remove(old)
    for c in cutters:
        bpy.data.objects.remove(c, do_unlink=True)
    return ob


def join(objs, name):
    objs = [o for o in objs if o is not None]
    main = objs[0]
    with bpy.context.temp_override(active_object=main, object=main, selected_objects=objs, selected_editable_objects=objs):
        bpy.ops.object.join()
    main.name = name
    main.data.name = name
    return main


def world_uv(ob):
    """UV en mètres réels, projetées sur le plan de chaque face (murs : u horizontal ; toits : v dans la pente).
    La taille de répétition dépend du matériau de la face."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    uv = bm.loops.layers.uv.verify()
    tiles = [m.get("tile_m", 2.0) if m else 2.0 for m in ob.data.materials]
    up = Vector((0, 0, 1))
    for f in bm.faces:
        n = f.normal
        ref = up if abs(n.z) < 0.92 else Vector((0, 1, 0))
        t = ref.cross(n)
        if t.length < 1e-6:
            t = Vector((1, 0, 0))
        t.normalize()
        b = n.cross(t)
        tile = tiles[f.material_index] if f.material_index < len(tiles) else 2.0
        for lp in f.loops:
            co = lp.vert.co
            lp[uv].uv = (co.dot(t) / tile, co.dot(b) / tile)
    bm.to_mesh(ob.data)
    bm.free()


# ---------------------------------------------------------------------------
# Éléments d'architecture
# ---------------------------------------------------------------------------
def walls_rect(w, d, h, t, mkey, z0=-0.6):
    """Anneau de murs rectangulaire (épaisseur t), de z0 (fondation enterrée) à h."""
    hh = h - z0
    outer = box("murs", (w, d, hh), (0, 0, z0 + hh / 2), mkey)
    inner = box("int", (w - 2 * t, d - 2 * t, hh + 1), (0, 0, z0 + hh / 2), mkey)
    return apply_boolean(outer, [inner])


def walls_round(r, h, t, mkey, z0=-0.6, seg=28):
    hh = h - z0
    outer = cyl("murs", r, hh, (0, 0, z0 + hh / 2), mkey, seg=seg)
    inner = cyl("int", r - t, hh + 1, (0, 0, z0 + hh / 2), mkey, seg=seg)
    return apply_boolean(outer, [inner])


class Opening:
    """Ouverture dans un mur. side : 'S' (y-), 'N' (y+), 'E' (x+), 'O' (x-). pos : décalage le long du mur."""
    def __init__(self, side, pos, width, height, sill, kind):
        self.side, self.pos, self.width, self.height, self.sill, self.kind = side, pos, width, height, sill, kind


def side_frame(side, w, d):
    """Repère du mur : origine au milieu de la face extérieure, axe u le long du mur, normale vers l'extérieur."""
    if side == "S":
        return Vector((0, -d / 2, 0)), Vector((1, 0, 0)), Vector((0, -1, 0))
    if side == "N":
        return Vector((0, d / 2, 0)), Vector((-1, 0, 0)), Vector((0, 1, 0))
    if side == "E":
        return Vector((w / 2, 0, 0)), Vector((0, 1, 0)), Vector((1, 0, 0))
    return Vector((-w / 2, 0, 0)), Vector((0, -1, 0)), Vector((-1, 0, 0))


def frame_matrix(u, n):
    """Matrice de rotation qui envoie X->u, Y->-n (vers l'intérieur), Z->Z."""
    inward = -n
    return Matrix(((u.x, inward.x, 0, 0), (u.y, inward.y, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)))


def cut_openings(wall, ops, w, d, t, round_r=None):
    cutters = []
    for o in ops:
        if round_r is not None:
            ang = o.pos
            c = Vector((math.cos(ang) * round_r, math.sin(ang) * round_r, o.sill + o.height / 2))
            rot = Matrix.Rotation(ang + math.pi / 2, 4, "Z")
            cutters.append(box("cut", (o.width, t * 4, o.height), c, "pise", rot=rot))
        else:
            origin, u, n = side_frame(o.side, w, d)
            c = origin + u * o.pos - n * (t / 2) + Vector((0, 0, o.sill + o.height / 2))
            cutters.append(box("cut", (o.width, t * 3, o.height), c, "pise", rot=frame_matrix(u, n)))
    return apply_boolean(wall, cutters)


def opening_details(ops, w, d, t, style, round_r=None, lintel_key="bois_brut"):
    """Linteaux, cadres, portes, volets, barreaux, appuis de fenêtre."""
    parts = []
    rnd = Ctx.rng
    for o in ops:
        if round_r is not None:
            ang = o.pos
            origin = Vector((math.cos(ang) * round_r, math.sin(ang) * round_r, 0))
            n = Vector((math.cos(ang), math.sin(ang), 0))
            u = Vector((-math.sin(ang), math.cos(ang), 0))
        else:
            origin, u, n = side_frame(o.side, w, d)
            origin = origin + u * o.pos
        R = frame_matrix(u, n)
        top = o.sill + o.height
        # linteau en bois qui dépasse de chaque côté
        parts.append(box("linteau", (o.width + 0.5, t * 0.9, 0.12), origin - n * (t / 2) + Vector((0, 0, top + 0.06)), lintel_key, rot=R))
        if o.kind == "porte":
            # cadre
            for s in (-1, 1):
                parts.append(box("cadre", (0.07, 0.12, o.height), origin + u * (s * (o.width / 2 - 0.035)) - n * 0.08 + Vector((0, 0, o.sill + o.height / 2)), "bois_brut", rot=R))
            door_key = style.get("porte", "planches")
            if door_key is None:
                continue  # porte arrachée (maison endommagée)
            ajar = style.get("porte_entrouverte", 0.0)
            hinge = origin + u * (-o.width / 2 + 0.06) - n * 0.12
            rot = Matrix.Rotation(ajar, 4, "Z") @ R
            dw = o.width - 0.12
            c = hinge + (Matrix.Rotation(ajar, 4, "Z") @ u) * (dw / 2) + Vector((0, 0, o.sill + o.height / 2 - 0.01))
            parts.append(box("porte", (dw, 0.05, o.height - 0.04), c, door_key, rot=rot))
            # marche en ciment devant la porte
            parts.append(box("marche", (o.width + 0.4, 0.45, 0.18), origin + n * 0.22 + Vector((0, 0, 0.0)), "ciment", rot=R))
        elif o.kind == "fenetre":
            parts.append(box("appui", (o.width + 0.12, t + 0.08, 0.06), origin - n * (t / 2 - 0.04) + Vector((0, 0, o.sill - 0.03)), "ciment" if style.get("appui_ciment") else "bois_brut", rot=R))
            # vitre sombre / intérieur
            parts.append(box("fond", (o.width, 0.02, o.height), origin - n * (t * 0.75) + Vector((0, 0, o.sill + o.height / 2)), "vitre_sale", rot=R))
            if style.get("barreaux"):
                for i in range(1, 5):
                    x = -o.width / 2 + i * o.width / 5
                    parts.append(cyl("barreau", 0.012, o.height, origin + u * x - n * (t * 0.3) + Vector((0, 0, o.sill + o.height / 2)), "rouille", seg=6))
            vkey = style.get("volets")
            if vkey:
                # deux volets accrochés aux bords de la fenêtre ; angle 180° = rabattu contre le mur
                for s in (-1, 1):
                    theta = math.radians(rnd.uniform(150, 178)) if rnd.random() > 0.25 else math.radians(rnd.uniform(25, 60))
                    hinge = origin + u * (s * o.width / 2) + n * 0.03
                    dvec = (-s * u) * math.cos(theta) + n * math.sin(theta)
                    vw = o.width / 2 - 0.02
                    c = hinge + dvec * (vw / 2) + Vector((0, 0, o.sill + o.height / 2))
                    parts.append(box("volet", (vw, 0.035, o.height - 0.02), c, vkey, rot=frame_matrix(dvec, Vector((-dvec.y, dvec.x, 0)))))
        elif o.kind == "rideau":
            # devanture de boutique : rideau métallique à moitié levé
            frac = style.get("rideau_ouvert", 0.6)
            hgt = o.height * (1 - frac)
            parts.append(box("rideau", (o.width, 0.04, hgt), origin - n * 0.06 + Vector((0, 0, top - hgt / 2)), "rideau_metal", rot=R))
            parts.append(box("caisson", (o.width + 0.1, 0.25, 0.22), origin + n * 0.05 + Vector((0, 0, top + 0.11)), "rouille", rot=R))
            if not style.get("rideau_entree"):
                # boutique non visitable : fond sombre et comptoir juste derrière le rideau
                parts.append(box("fond", (o.width, 0.02, o.height), origin - n * (t * 0.9) + Vector((0, 0, o.sill + o.height / 2)), "vitre_sale", rot=R))
                parts.append(box("comptoir", (o.width - 0.2, 0.5, 0.9), origin - n * (t + 0.3) + Vector((0, 0, 0.45)), "planches_horiz", rot=R))
    return parts


def plinth_rect(w, d, mkey, h=0.45, e=0.03):
    return walls_rect(w + 2 * e, d + 2 * e, h, 0.06 + e, mkey, z0=-0.62)


def floor_slab(w, d, mkey="ciment", h=0.12):
    return box("dalle", (w, d, 0.6 + h), (0, 0, -0.6 + (0.6 + h) / 2), mkey)


def _solid_from_faces(name, verts, faces, mkey, thickness, subdiv=0, eave_z=None, eave_jitter=0.0):
    """Crée un objet à partir de faces puis lui donne une épaisseur (vers le bas).
    subdiv > 0 : subdivision ; eave_jitter : le bord bas (z proche de eave_z) devient irrégulier et tombant (chaume)."""
    bm = bmesh.new()
    bv = [bm.verts.new(v) for v in verts]
    for f in faces:
        bm.faces.new([bv[i] for i in f])
    if subdiv:
        bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=subdiv, use_grid_fill=True)
    if eave_jitter and eave_z is not None:
        ph = Ctx.rng.uniform(0, 6.28)
        for v in bm.verts:
            k = max(0.0, 1.0 - (v.co.z - eave_z) / 0.45)
            if k > 0:
                # ondulation douce le long du bord + petite variation : bord de chaume naturel
                wave = 0.5 + 0.5 * math.sin(v.co.x * 2.3 + v.co.y * 1.7 + ph) * math.sin(v.co.x * 0.9 - v.co.y * 2.9)
                v.co.z -= k * eave_jitter * (0.4 + 0.8 * wave + 0.3 * Ctx.rng.random())
    bm.normal_update()
    ob = new_obj(name, bm, [mkey])
    mod = ob.modifiers.new("e", "SOLIDIFY")
    mod.thickness = thickness
    mod.offset = -1.0
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    ob.modifiers.clear()
    old = ob.data
    ob.data = me
    bpy.data.meshes.remove(old)
    return ob


def roof_gable(w, d, h, rise, over, mkey, thick=0.03, ridge_axis="X", gable_key=None, rocks=0, missing=None):
    """Toit à deux pans (faîtage selon X). Pignons triangulaires remplis avec gable_key. missing : liste de bandes (0..1) sans tôle."""
    parts = []
    if ridge_axis == "Y":
        w, d = d, w
    hw, hd = w / 2 + over, d / 2 + over
    z_eave = h - over * rise / (d / 2)
    top = h + rise
    pans = []
    for s in (-1, 1):
        verts = [(-hw, s * hd, z_eave), (hw, s * hd, z_eave), (hw, 0, top), (-hw, 0, top)]
        faces = [(0, 1, 2, 3)] if s < 0 else [(3, 2, 1, 0)]
        if missing and s < 0:
            # tôles arrachées : on découpe le pan en bandes le long du faîtage
            segs = []
            n_strips = 8
            for i in range(n_strips):
                x0 = -hw + 2 * hw * i / n_strips
                x1 = -hw + 2 * hw * (i + 1) / n_strips
                if i in missing:
                    continue
                segs.append(_solid_from_faces("pan", [(x0, s * hd, z_eave), (x1, s * hd, z_eave), (x1, 0, top), (x0, 0, top)], [(0, 1, 2, 3)] if s < 0 else [(3, 2, 1, 0)], mkey, thick))
            pans.extend(segs)
            continue
        pans.append(_solid_from_faces("pan", verts, faces, mkey, thick))
    parts.extend(pans)
    # faîtière
    parts.append(_solid_from_faces("faitiere", [(-hw, -0.18, top - 0.08), (hw, -0.18, top - 0.08), (hw, 0, top + 0.03), (-hw, 0, top + 0.03)], [(0, 1, 2, 3)], mkey, 0.02))
    parts.append(_solid_from_faces("faitiere", [(-hw, 0, top + 0.03), (hw, 0, top + 0.03), (hw, 0.18, top - 0.08), (-hw, 0.18, top - 0.08)], [(0, 1, 2, 3)], mkey, 0.02))
    # chevrons visibles sous le débord
    for x in [(-w / 2) + i * (w / max(2, int(w / 0.9))) for i in range(int(w / 0.9) + 1)]:
        for s in (-1, 1):
            length = math.hypot(hd, rise + over * rise / (d / 2))
            ang = math.atan2(top - z_eave, hd)
            c = Vector((x, s * hd / 2, (top + z_eave) / 2 - 0.08))
            R = Matrix.Rotation(-s * ang, 4, "X")
            parts.append(box("chevron", (0.06, length, 0.08), c, "bois_brut", rot=R))
    # pignons
    if gable_key:
        for s in (-1, 1):
            x = s * (w / 2 - 0.01)
            verts = [(x, -d / 2, h), (x, d / 2, h), (x, 0, top - 0.05)]
            ob = _solid_from_faces("pignon", verts, [(0, 1, 2) if s > 0 else (2, 1, 0)], gable_key, 0.25)
            parts.append(ob)
    for i in range(rocks):
        s = Ctx.rng.choice((-1, 1))
        x = Ctx.rng.uniform(-hw + 0.3, hw - 0.3)
        f = Ctx.rng.uniform(0.2, 0.85)
        y = s * hd * (1 - f)
        z = z_eave + (top - z_eave) * f + 0.06
        parts.append(rock("caillou", Ctx.rng.uniform(0.08, 0.16), (x, y, z)))
    if ridge_axis == "Y":
        R = Matrix.Rotation(math.pi / 2, 4, "Z")
        for p in parts:
            p.matrix_world = R @ p.matrix_world
    return parts


def roof_hip(w, d, h, rise, over, mkey, thick=0.03, ragged=0.0, rocks=0, subdiv=0, eave_jitter=0.0):
    """Toit à quatre pans."""
    hw, hd = w / 2 + over, d / 2 + over
    slope = rise / (min(w, d) / 2)
    z_eave = h - over * slope
    top = h + rise
    r = (max(w, d) - min(w, d)) / 2
    if w >= d:
        a, b = (-r, 0, top), (r, 0, top)
    else:
        a, b = (0, -r, top), (0, r, top)
    c = [(-hw, -hd, z_eave), (hw, -hd, z_eave), (hw, hd, z_eave), (-hw, hd, z_eave)]
    if ragged:
        c = [(x + Ctx.rng.uniform(-ragged, ragged), y + Ctx.rng.uniform(-ragged, ragged), z + Ctx.rng.uniform(-ragged, ragged)) for x, y, z in c]
    verts = c + [a, b]
    if w >= d:
        faces = [(0, 1, 5, 4), (1, 2, 5), (2, 3, 4, 5), (3, 0, 4)]
    else:
        faces = [(0, 1, 4), (1, 2, 5, 4), (2, 3, 5), (3, 0, 4, 5)]
    parts = [_solid_from_faces("toit", verts, faces, mkey, thick, subdiv=subdiv, eave_z=z_eave, eave_jitter=eave_jitter)]
    for i in range(rocks):
        x = Ctx.rng.uniform(-w / 3, w / 3)
        y = Ctx.rng.choice((-1, 1)) * Ctx.rng.uniform(d * 0.1, d * 0.4)
        z = top - (abs(y) / (d / 2)) * rise + 0.08
        parts.append(rock("caillou", Ctx.rng.uniform(0.08, 0.15), (x, y, z)))
    return parts


def roof_thatch_hip(w, d, h, rise, over):
    """Chaume épais (0,35 m) : pans subdivisés, bord inférieur irrégulier et tombant, faîte arrondi."""
    parts = roof_hip(w, d, h, rise, over, "chaume", thick=0.35, ragged=0.0, subdiv=10, eave_jitter=0.12)
    return parts


def roof_lean_to(w, d, h_front, h_back, over, mkey, thick=0.03, gable_key=None, rocks=0):
    """Toit à un pan : haut à l'avant (y-), bas à l'arrière (y+)."""
    hw, hd = w / 2 + over, d / 2 + over
    slope = (h_front - h_back) / d
    zf = h_front + over * slope
    zb = h_back - over * slope
    parts = [_solid_from_faces("toit", [(-hw, -hd, zf), (hw, -hd, zf), (hw, hd, zb), (-hw, hd, zb)], [(0, 1, 2, 3)], mkey, thick)]
    if gable_key:
        for s in (-1, 1):
            x = s * (w / 2 - 0.01)
            verts = [(x, -d / 2, h_back), (x, d / 2, h_back), (x, -d / 2, h_front)]
            parts.append(_solid_from_faces("pignon", verts, [(0, 1, 2) if s > 0 else (2, 1, 0)], gable_key, 0.12))
    for i in range(rocks):
        x = Ctx.rng.uniform(-w / 2.5, w / 2.5)
        y = Ctx.rng.uniform(-d / 2.5, d / 2.5)
        z = h_front - (y + d / 2) * slope + 0.08
        parts.append(rock("caillou", Ctx.rng.uniform(0.08, 0.15), (x, y, z)))
    return parts


def roof_cone(r, h, rise, over, mkey="chaume", thick=0.32, seg=40):
    """Toit conique de case ronde, bord irrégulier, petit chapeau au sommet."""
    bm = bmesh.new()
    R = r + over
    z_eave = h - over * rise / r
    top = h + rise
    ring = []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        rr = R * (1 + Ctx.rng.uniform(-0.03, 0.03))
        ring.append(bm.verts.new((math.cos(a) * rr, math.sin(a) * rr, z_eave - Ctx.rng.uniform(0.0, 0.18))))
    # deux anneaux intermédiaires : le chaume se bombe un peu, le bord tombe
    rings = [ring]
    for k, (fr, bulge) in enumerate(((0.75, 0.06), (0.45, 0.05))):
        rr = []
        for i in range(seg):
            a = 2 * math.pi * i / seg
            rad = R * fr
            z = z_eave + (top - z_eave) * (1 - fr) + bulge + Ctx.rng.uniform(-0.02, 0.02)
            rr.append(bm.verts.new((math.cos(a) * rad, math.sin(a) * rad, z)))
        rings.append(rr)
    apex = bm.verts.new((0, 0, top))
    for k in range(len(rings) - 1):
        a_, b_ = rings[k], rings[k + 1]
        for i in range(seg):
            bm.faces.new((a_[i], a_[(i + 1) % seg], b_[(i + 1) % seg], b_[i]))
    last = rings[-1]
    for i in range(seg):
        bm.faces.new((last[i], last[(i + 1) % seg], apex))
    bm.normal_update()
    ob = new_obj("toit", bm, [mkey])
    mod = ob.modifiers.new("e", "SOLIDIFY")
    mod.thickness = thick
    mod.offset = -1.0
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    ob.modifiers.clear()
    ob.data = me
    parts = [ob]
    parts.append(cyl("chapeau", 0.12, 0.5, (0, 0, top + 0.1), "chaume", seg=8, r2=0.02))
    return parts


def veranda(w, depth, h, side_y, posts, mkey_roof, over=0.25, slab=True, post_key="bois_brut", rise=0.35):
    """Véranda devant la façade (y = side_y < 0) : poteaux légèrement tordus, poutre, auvent, dalle."""
    parts = []
    y0 = side_y
    y1 = side_y - depth
    for i in range(posts):
        x = -w / 2 + 0.15 + i * (w - 0.3) / (posts - 1)
        tilt = Matrix.Rotation(Ctx.rng.uniform(-0.04, 0.04), 4, "X") @ Matrix.Rotation(Ctx.rng.uniform(-0.04, 0.04), 4, "Y")
        parts.append(box("poteau", (0.12, 0.12, h + 0.6), (x, y1 + 0.12, (h - 0.6) / 2), post_key, rot=tilt))
    parts.append(box("poutre", (w + 0.1, 0.14, 0.14), (0, y1 + 0.12, h - 0.02), post_key))
    hw = w / 2 + over
    parts.append(_solid_from_faces("auvent", [(-hw, y1 - over, h - 0.05), (hw, y1 - over, h - 0.05), (hw, y0 + 0.05, h + rise), (-hw, y0 + 0.05, h + rise)], [(0, 1, 2, 3)], mkey_roof, 0.03))
    if slab:
        parts.append(box("dalle_veranda", (w + 0.2, depth + 0.1, 0.75), (0, (y0 + y1) / 2, -0.6 + 0.75 / 2 + 0.02), "ciment"))
    return parts


# ---------------------------------------------------------------------------
# Petits objets de la vie quotidienne
# ---------------------------------------------------------------------------
def jerrycan(loc, rot=0.0, color="jaune_plastique"):
    R = Matrix.Rotation(rot, 4, "Z")
    parts = [box("bidon", (0.32, 0.18, 0.42), Vector(loc) + Vector((0, 0, 0.21)), color, rot=R)]
    parts.append(box("poignee", (0.18, 0.04, 0.05), Vector(loc) + R @ Vector((0.0, 0, 0.47)), color, rot=R))
    parts.append(cyl("bouchon", 0.03, 0.06, Vector(loc) + R @ Vector((0.11, 0, 0.45)), color, seg=8))
    return parts


def bench(loc, length=1.6, rot=0.0):
    R = Matrix.Rotation(rot, 4, "Z")
    p = Vector(loc)
    parts = [box("banc", (length, 0.3, 0.05), p + Vector((0, 0, 0.42)), "planches_horiz", rot=R)]
    for s in (-1, 1):
        parts.append(box("pied", (0.06, 0.25, 0.42), p + R @ Vector((s * (length / 2 - 0.15), 0, 0.21)), "bois_brut", rot=R))
    return parts


def three_stone_fire(loc):
    p = Vector(loc)
    parts = []
    for i in range(3):
        a = i * 2 * math.pi / 3
        parts.append(rock("pierre_foyer", 0.14, p + Vector((math.cos(a) * 0.22, math.sin(a) * 0.22, 0.08))))
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=14, v_segments=8, radius=0.2)
    for v in bm.verts:
        v.co.z *= 0.75
        if v.co.z > 0.12:
            v.co.z = 0.12
    bmesh.ops.translate(bm, vec=p + Vector((0, 0, 0.3)), verts=bm.verts)
    parts.append(new_obj("marmite", bm, ["marmite"]))
    parts.append(cyl("cendres", 0.35, 0.02, p + Vector((0, 0, 0.01)), "suie", seg=12))
    return parts


def barrel(loc):
    return [cyl("fut", 0.29, 0.88, Vector(loc) + Vector((0, 0, 0.44)), "bleu_plastique", seg=16)]


def clothesline(a, b, h=1.7):
    a, b = Vector(a), Vector(b)
    parts = [cyl("piquet", 0.04, h, a + Vector((0, 0, h / 2)), "bois_brut", seg=6), cyl("piquet", 0.04, h, b + Vector((0, 0, h / 2)), "bois_brut", seg=6)]
    d = b - a
    mid = (a + b) / 2 + Vector((0, 0, h - 0.08))
    ang = math.atan2(d.y, d.x)
    R = Matrix.Rotation(ang, 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "Y")
    parts.append(cyl("corde", 0.006, d.length, mid, "corde", seg=4, rot=R))
    for i, key in enumerate(("tissu_rouge", "tissu_jaune", "tissu_rouge")):
        t = 0.25 + i * 0.25
        p = a + d * t + Vector((0, 0, h - 0.45))
        parts.append(box("pagne", (0.7, 0.01, 0.75), p, key, rot_z=ang))
    return parts


def rubble(center, n=14, spread=1.2):
    c = Vector(center)
    return [rock("gravats", Ctx.rng.uniform(0.06, 0.2), c + Vector((Ctx.rng.uniform(-spread, spread), Ctx.rng.uniform(-spread * 0.6, spread * 0.6), 0.04)), Ctx.rng.choice(("brique", "pierre"))) for _ in range(n)]


# ---------------------------------------------------------------------------
# Les 10 maisons
# ---------------------------------------------------------------------------
def house_rect(w, d, h, t, wall_key, ops, style, plinth_key=None):
    parts = [floor_slab(w - 0.05, d - 0.05)]
    wall = walls_rect(w, d, h, t, wall_key)
    wall = cut_openings(wall, ops, w, d, t)
    parts.append(wall)
    if plinth_key:
        pl = plinth_rect(w, d, plinth_key)
        pl = cut_openings(pl, [o for o in ops if o.kind in ("porte", "rideau")], w + 0.06, d + 0.06, 0.12)
        parts.append(pl)
    parts += opening_details(ops, w, d, t, style)
    return parts


def maison_01():
    """Case rectangulaire en pisé, toit de chaume à quatre pans."""
    w, d, h, t = 6.0, 4.4, 2.3, 0.3
    ops = [Opening("S", 0.0, 0.9, 1.9, 0.0, "porte"), Opening("S", -1.9, 0.6, 0.6, 1.0, "fenetre"), Opening("S", 1.9, 0.6, 0.6, 1.0, "fenetre"), Opening("N", 0.8, 0.6, 0.6, 1.0, "fenetre")]
    p = house_rect(w, d, h, t, "pise", ops, {"porte": "planches", "volets": "planches", "porte_entrouverte": 0.5}, plinth_key="pise_sombre")
    p += roof_thatch_hip(w, d, h, 1.7, 0.7)
    p += jerrycan((1.0, -d / 2 - 0.6, 0), 0.3) + jerrycan((1.45, -d / 2 - 0.5, 0), -0.2)
    p += three_stone_fire((-2.2, -d / 2 - 2.2, 0))
    return p


def maison_02():
    """Case ronde en pisé, toit conique en chaume."""
    r, h, t = 2.4, 2.1, 0.28
    ops = [Opening(None, -math.pi / 2, 0.85, 1.8, 0.0, "porte"), Opening(None, 0.3, 0.5, 0.5, 1.0, "fenetre")]
    p = [cyl("dalle", r - 0.02, 0.72, (0, 0, -0.6 + 0.36), "ciment", seg=28)]
    wall = walls_round(r, h, t, "pise")
    wall = cut_openings(wall, ops, 0, 0, t, round_r=r - t / 2)
    p.append(wall)
    pl = walls_round(r + 0.03, 0.45, 0.1, "pise_sombre", z0=-0.62)
    pl = cut_openings(pl, ops[:1], 0, 0, 0.12, round_r=r)
    p.append(pl)
    p += opening_details(ops, 0, 0, t, {"porte": "planches", "volets": "bois_brut", "porte_entrouverte": 0.9}, round_r=r)
    p += roof_cone(r, h, 2.2, 0.75)
    p += three_stone_fire((2.8, -2.0, 0)) + jerrycan((-1.0, -r - 0.5, 0), 0.6)
    return p


def maison_03():
    """Maison en briques cuites, toit en tôle à deux pans avec pierres posées dessus."""
    w, d, h, t = 7.0, 5.0, 2.6, 0.25
    ops = [Opening("S", -0.6, 0.9, 2.0, 0.0, "porte"), Opening("S", 1.8, 1.0, 1.0, 0.95, "fenetre"), Opening("S", -2.5, 1.0, 1.0, 0.95, "fenetre"), Opening("E", 0.0, 0.8, 0.9, 1.0, "fenetre"), Opening("N", 1.5, 0.85, 1.95, 0.0, "porte")]
    p = house_rect(w, d, h, t, "brique", ops, {"porte": "porte_metal", "volets": "bois_peint_bleu", "barreaux": True, "appui_ciment": True}, plinth_key="soubassement")
    p += roof_gable(w, d, h, 1.1, 0.5, "tole", gable_key="brique", rocks=7)
    p += barrel((3.9, -1.5, 0)) + jerrycan((3.8, -0.7, 0), 1.2, "bleu_plastique")
    return p


def maison_04():
    """Maison crépie ocre avec véranda à poteaux, soubassement sombre, tôle rouillée à quatre pans."""
    w, d, h, t = 8.0, 6.0, 2.8, 0.25
    ops = [Opening("S", 0.0, 1.0, 2.1, 0.0, "porte"), Opening("S", -2.4, 1.1, 1.1, 0.9, "fenetre"), Opening("S", 2.4, 1.1, 1.1, 0.9, "fenetre"), Opening("E", 1.2, 1.0, 1.0, 0.95, "fenetre"), Opening("O", -1.2, 1.0, 1.0, 0.95, "fenetre")]
    p = house_rect(w, d, h, t, "crepi_ocre", ops, {"porte": "bois_peint_vert", "volets": "bois_peint_vert", "barreaux": True, "appui_ciment": True}, plinth_key="soubassement")
    p += roof_hip(w, d, h, 1.4, 0.5, "tole_rouille", rocks=4)
    p += veranda(w, 2.0, 2.5, -d / 2, 5, "tole_rouille")
    p += bench((-2.0, -d / 2 - 0.5, 0)) + jerrycan((3.3, -d / 2 - 1.2, 0), 0.4)
    return p


def maison_05():
    """Maison en planches, toit à un pan en tôle."""
    w, d, t = 5.0, 4.0, 0.08
    hf, hb = 2.6, 2.1
    ops = [Opening("S", 0.8, 0.85, 1.9, 0.0, "porte"), Opening("S", -1.3, 0.6, 0.6, 1.0, "fenetre"), Opening("E", 0.0, 0.6, 0.6, 1.0, "fenetre")]
    p = [floor_slab(w + 0.1, d + 0.1, "pierre")]
    wall = walls_rect(w, d, hb, t, "planches", z0=0.0)
    wall = cut_openings(wall, ops, w, d, t)
    p.append(wall)
    # poteaux d'angle
    for sx in (-1, 1):
        for sy in (-1, 1):
            p.append(box("poteau", (0.12, 0.12, hf + 0.1), (sx * (w / 2 - 0.02), sy * (d / 2 - 0.02), (hf + 0.1) / 2), "bois_brut"))
    # haut du mur avant (entre hb et hf)
    p.append(box("mur_haut", (w, t, hf - hb), (0, -d / 2 + t / 2, hb + (hf - hb) / 2), "planches"))
    p += opening_details(ops, w, d, t, {"porte": "planches", "volets": "planches", "porte_entrouverte": 0.25}, lintel_key="bois_brut")
    p += roof_lean_to(w, d, hf, hb, 0.45, "tole_rouille", gable_key="planches", rocks=5)
    p += clothesline((-3.5, -3.0, 0), (1.0, -4.2, 0))
    return p


def maison_06():
    """Boutique : murs crépis blancs avec bande peinte, devanture à rideau métallique, véranda."""
    w, d, h, t = 6.5, 5.0, 3.0, 0.25
    ops = [Opening("S", -0.8, 2.6, 2.2, 0.0, "rideau"), Opening("S", 2.2, 0.9, 2.1, 0.0, "porte"), Opening("E", 0.5, 0.8, 0.8, 1.1, "fenetre")]
    p = house_rect(w, d, h, t, "crepi_blanc", ops, {"porte": "porte_metal", "barreaux": True, "appui_ciment": True, "rideau_ouvert": 0.65}, plinth_key="soubassement")
    # bande peinte (enseigne vierge, sans marque) au-dessus de la devanture
    p.append(box("bande", (w + 0.02, 0.02, 0.5), (0, -d / 2 - 0.01, h - 0.35), "crepi_bleu"))
    p += roof_gable(w, d, h, 0.9, 0.5, "tole", gable_key="crepi_blanc", rocks=5)
    p += veranda(w, 1.8, 2.75, -d / 2, 4, "tole", rise=0.2)
    p += bench((2.0, -d / 2 - 1.4, 0), 1.4) + barrel((-3.2, -d / 2 - 0.4, 0)) + jerrycan((-2.5, -d / 2 - 0.3, 0), 0.0)
    return p


def maison_07():
    """Maison longue en briques de terre (trois logements en rangée), tôle à deux pans."""
    w, d, h, t = 11.0, 4.8, 2.5, 0.28
    ops = []
    for i, x in enumerate((-3.6, 0.0, 3.6)):
        ops += [Opening("S", x - 0.5, 0.85, 1.95, 0.0, "porte"), Opening("S", x + 0.9, 0.7, 0.8, 1.0, "fenetre")]
    ops.append(Opening("N", -2.0, 0.7, 0.8, 1.0, "fenetre"))
    ops.append(Opening("N", 2.5, 0.7, 0.8, 1.0, "fenetre"))
    p = house_rect(w, d, h, t, "adobe", ops, {"porte": "planches", "volets": "planches", "porte_entrouverte": 0.15}, plinth_key="pise_sombre")
    p += roof_gable(w, d, h, 1.0, 0.55, "tole_rouille", gable_key="adobe", rocks=10)
    p += jerrycan((-4.6, -d / 2 - 0.5, 0), 0.2) + jerrycan((-1.0, -d / 2 - 0.5, 0), -0.4) + jerrycan((2.8, -d / 2 - 0.6, 0), 0.9, "bleu_plastique")
    p += clothesline((-5.0, -4.5, 0), (-1.0, -5.0, 0))
    return p


def maison_08():
    """Maison en pisé à toit de tôle + cuisine extérieure (petite case ronde en chaume)."""
    w, d, h, t = 6.0, 4.5, 2.4, 0.3
    ops = [Opening("S", 0.5, 0.9, 1.9, 0.0, "porte"), Opening("S", -1.7, 0.6, 0.7, 1.0, "fenetre"), Opening("O", 0.5, 0.6, 0.7, 1.0, "fenetre")]
    p = house_rect(w, d, h, t, "pise", ops, {"porte": "bois_peint_bleu", "volets": "bois_peint_bleu", "porte_entrouverte": 0.7}, plinth_key="pise_sombre")
    p += roof_gable(w, d, h, 0.9, 0.5, "tole", gable_key="pise", rocks=6)
    # cuisine : petite case ronde à 5 m sur le côté
    k = []
    r, kh = 1.5, 1.8
    kops = [Opening(None, -math.pi / 2, 0.8, 1.6, 0.0, "porte")]
    kw = walls_round(r, kh, 0.22, "pise")
    kw = cut_openings(kw, kops, 0, 0, 0.22, round_r=r - 0.11)
    k.append(kw)
    k += opening_details(kops, 0, 0, 0.22, {"porte": None}, round_r=r)
    k += roof_cone(r, kh, 1.4, 0.5)
    k += three_stone_fire((0.2, 0.2, 0))
    k.append(cyl("dalle", r - 0.02, 0.7, (0, 0, -0.25), "pise_sombre", seg=24))
    for ob in k:
        ob.matrix_world = Matrix.Translation((5.3, 1.0, 0)) @ ob.matrix_world
    p += k
    p += jerrycan((-0.4, -d / 2 - 0.5, 0), 0.3)
    return p


def maison_09():
    """Maison crépie bleu passé, fenêtres à barreaux, véranda d'angle, toit à quatre pans en tôle neuve."""
    w, d, h, t = 7.0, 6.0, 2.8, 0.25
    ops = [Opening("S", -1.2, 0.95, 2.1, 0.0, "porte"), Opening("S", 1.6, 1.2, 1.1, 0.9, "fenetre"), Opening("E", -1.0, 1.0, 1.0, 0.95, "fenetre"), Opening("E", 1.6, 1.0, 1.0, 0.95, "fenetre"), Opening("O", 0.0, 1.0, 1.0, 0.95, "fenetre")]
    p = house_rect(w, d, h, t, "crepi_bleu", ops, {"porte": "porte_metal", "volets": "bois_peint_bleu", "barreaux": True, "appui_ciment": True}, plinth_key="soubassement")
    p += roof_hip(w, d, h, 1.3, 0.55, "tole_neuve")
    p += veranda(w, 1.6, 2.5, -d / 2, 4, "tole_neuve", rise=0.3)
    p += bench((1.6, -d / 2 - 0.4, 0), 1.6) + barrel((3.9, 1.5, 0))
    return p


def maison_10():
    """Maison en briques endommagée par les combats : crépi arraché, trous dans les murs, toit à moitié arraché, porte disparue, gravats."""
    w, d, h, t = 7.0, 5.0, 2.6, 0.25
    ops = [Opening("S", -0.5, 0.9, 2.0, 0.0, "porte"), Opening("S", 2.0, 1.0, 1.0, 0.95, "fenetre"), Opening("S", -2.4, 1.0, 1.0, 0.95, "fenetre"), Opening("E", 0.0, 0.8, 0.9, 1.0, "fenetre")]
    parts = [floor_slab(w - 0.05, d - 0.05)]
    wall = walls_rect(w, d, h, t, "crepi_abime")
    wall = cut_openings(wall, ops, w, d, t)
    # brèches et impacts : formes irrégulières soustraites aux murs
    cutters = []
    for (cx, cy, cz, rr) in ((3.5, -1.6, 2.1, 0.95), (-3.5, -0.8, 2.2, 0.55), (1.0, 2.5, 2.3, 0.6), (0.9, -2.5, 2.35, 0.5), (-3.3, -2.5, 0.9, 0.45)):
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=rr)
        for v in bm.verts:
            v.co *= 0.7 + 0.6 * Ctx.rng.random()
        bmesh.ops.translate(bm, vec=Vector((cx, cy, cz)), verts=bm.verts)
        cutters.append(new_obj("breche", bm, ["brique"]))
    for i in range(18):
        side = Ctx.rng.choice(("S", "E"))
        x = Ctx.rng.uniform(-2.8, 2.8)
        z = Ctx.rng.uniform(0.6, 2.3)
        loc = (x, -d / 2, z) if side == "S" else (w / 2, x * 0.6, z)
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=Ctx.rng.uniform(0.04, 0.09))
        bmesh.ops.translate(bm, vec=Vector(loc), verts=bm.verts)
        cutters.append(new_obj("impact", bm, ["brique"]))
    wall = apply_boolean(wall, cutters)
    parts.append(wall)
    pl = plinth_rect(w, d, "suie")
    pl = cut_openings(pl, ops[:1], w + 0.06, d + 0.06, 0.12)
    parts.append(pl)
    parts += opening_details(ops, w, d, t, {"porte": None, "volets": "rouille"})
    parts += roof_gable(w, d, h, 1.1, 0.5, "tole_rouille", gable_key="crepi_abime", missing=[1, 2, 5, 6])
    # une tôle tombée contre le mur, une autre par terre
    parts.append(box("tole_tombee", (0.9, 2.4, 0.02), (w / 2 + 0.7, -0.5, 1.0), "tole_rouille", rot=Matrix.Rotation(0.5, 4, "Y")))
    parts.append(box("tole_sol", (0.9, 2.2, 0.02), (-1.5, -d / 2 - 2.0, 0.05), "tole_rouille", rot=Matrix.Rotation(0.4, 4, "Z") @ Matrix.Rotation(0.06, 4, "X")))
    parts += rubble((3.6, 1.0, 0.0), 16, 0.9) + rubble((-0.5, -d / 2 - 0.8, 0.0), 10, 0.8)
    return parts


def upper_floor(w, d, h1, h2, t, wall_key, ops, style):
    """Étage : plancher en béton, murs de h1 à h1+h2, ouvertures (sill absolu), cadres et volets."""
    parts = [box("plancher", (w - 0.05, d - 0.05, 0.22), (0, 0, h1 - 0.11), "ciment")]
    wall = walls_rect(w, d, h1 + h2, t, wall_key, z0=h1 - 0.05)
    parts.append(cut_openings(wall, ops, w, d, t))
    parts += opening_details(ops, w, d, t, style)
    return parts


def balcony(w, d, depth, h1, posts=4):
    """Balcon filant en façade (y-) : dalle, garde-corps en fer rouillé, deux poteaux jusqu'au sol."""
    parts = []
    bw = w - 0.6
    y = -d / 2 - depth / 2
    parts.append(box("dalle_balcon", (bw, depth, 0.16), (0, y, h1 - 0.08), "ciment"))
    y1 = -d / 2 - depth + 0.05
    n = max(2, int(bw / 0.14))
    for i in range(n):
        x = -bw / 2 + 0.03 + i * (bw - 0.06) / (n - 1)
        parts.append(cyl("barreau", 0.012, 1.0, (x, y1, h1 + 0.5), "rouille", seg=6))
    parts.append(box("main_courante", (bw, 0.05, 0.05), (0, y1, h1 + 1.0), "rouille"))
    for sx in (-1, 1):
        parts.append(box("main_courante", (0.05, depth, 0.05), (sx * (bw / 2 - 0.03), y, h1 + 1.0), "rouille"))
        parts.append(box("poteau_balcon", (0.14, 0.14, h1 + 0.5), (sx * (bw / 2 - 0.15), y1 + 0.1, (h1 - 0.5) / 2), "bois_brut"))
    return parts


def outer_stair(x, y_start, y_end, h1, width=1.0):
    """Escalier extérieur en béton monté du sud vers le nord, palier au sommet."""
    parts = []
    n = 11
    run = (y_end - y_start) / n
    for i in range(n):
        hh = h1 * (i + 1) / n
        parts.append(box("marche", (width, run + 0.02, hh + 0.6), (x, y_start + run * (i + 0.5), -0.6 + (hh + 0.6) / 2), "ciment"))
    parts.append(box("palier", (width + 0.2, 1.1, 0.2), (x, y_end + 0.5, h1 - 0.1), "ciment"))
    return parts


def maison_11():
    """Maison à étage : crépi ocre, balcon filant et escalier extérieur, tôle rouillée."""
    w, d, h1, h2, t = 8.0, 6.0, 2.8, 2.6, 0.25
    ops = [Opening("S", 0.0, 1.0, 2.1, 0.0, "porte"), Opening("S", -2.4, 1.1, 1.1, 0.9, "fenetre"), Opening("S", 2.4, 1.1, 1.1, 0.9, "fenetre"), Opening("O", 0.0, 1.0, 1.0, 0.95, "fenetre")]
    p = house_rect(w, d, h1, t, "crepi_ocre", ops, {"porte": "bois_peint_vert", "volets": "bois_peint_vert", "barreaux": True, "appui_ciment": True}, plinth_key="soubassement")
    up = [Opening("S", 0.0, 1.0, 2.0, h1 + 0.05, "fenetre"), Opening("S", -2.4, 1.1, 1.1, h1 + 0.9, "fenetre"), Opening("S", 2.4, 1.1, 1.1, h1 + 0.9, "fenetre"), Opening("E", 0.6, 0.9, 2.0, h1 + 0.05, "fenetre"), Opening("O", 0.0, 1.0, 1.0, h1 + 0.95, "fenetre")]
    p += upper_floor(w, d, h1, h2, t, "crepi_ocre", up, {"volets": "bois_peint_vert", "appui_ciment": True})
    p += roof_hip(w, d, h1 + h2, 1.4, 0.5, "tole_rouille", rocks=5)
    p += balcony(w, d, 1.3, h1)
    p += outer_stair(w / 2 + 0.7, -d / 2 + 0.3, 0.1, h1)
    p += bench((-2.0, -d / 2 - 0.5, 0)) + jerrycan((3.3, -d / 2 - 1.0, 0), 0.4)
    return p


def maison_12():
    """Immeuble-boutique à étage : commerce au rez, logement à l'étage, façade bleue, toit presque plat en tôle."""
    w, d, h1, h2, t = 7.0, 6.0, 3.0, 2.7, 0.25
    ops = [Opening("S", -0.9, 2.6, 2.2, 0.0, "rideau"), Opening("S", 2.2, 0.9, 2.1, 0.0, "porte"), Opening("E", 0.5, 0.8, 0.8, 1.1, "fenetre")]
    p = house_rect(w, d, h1, t, "crepi_blanc", ops, {"porte": "porte_metal", "barreaux": True, "appui_ciment": True, "rideau_ouvert": 0.55}, plinth_key="soubassement")
    up = [Opening("S", -2.2, 1.0, 1.2, h1 + 0.8, "fenetre"), Opening("S", 0.0, 1.0, 1.2, h1 + 0.8, "fenetre"), Opening("S", 2.2, 1.0, 2.0, h1 + 0.05, "fenetre"), Opening("E", -0.8, 0.9, 1.1, h1 + 0.9, "fenetre"), Opening("N", 0.0, 1.0, 1.1, h1 + 0.9, "fenetre")]
    p += upper_floor(w, d, h1, h2, t, "crepi_bleu", up, {"volets": "planches", "barreaux": True, "appui_ciment": True})
    p += roof_lean_to(w, d, h1 + h2 + 0.55, h1 + h2 + 0.1, 0.4, "tole", rocks=6)
    p += balcony(w, d, 1.1, h1)
    p.append(box("bande", (w + 0.02, 0.02, 0.5), (0, -d / 2 - 0.01, h1 - 0.35), "crepi_bleu"))
    p += barrel((-3.0, -d / 2 - 0.4, 0)) + jerrycan((-2.3, -d / 2 - 0.3, 0), 0.0)
    return p


HOUSES = [
    ("maison_01_pise_chaume", maison_01),
    ("maison_02_case_ronde", maison_02),
    ("maison_03_briques_tole", maison_03),
    ("maison_04_crepie_veranda", maison_04),
    ("maison_05_planches_appentis", maison_05),
    ("maison_06_boutique", maison_06),
    ("maison_07_longue_adobe", maison_07),
    ("maison_08_cuisine_exterieure", maison_08),
    ("maison_09_peinte_barreaux", maison_09),
    ("maison_10_endommagee", maison_10),
    ("maison_11_etage_balcon", maison_11),
    ("maison_12_boutique_etage", maison_12),
]


# ---------------------------------------------------------------------------
# Scène, export, rendu
# ---------------------------------------------------------------------------
def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    Ctx.mat_cache = {}


def build_house(idx, name, fn):
    Ctx.rng = random.Random(1000 + idx)
    parts = fn()
    ob = join(parts, name)
    # nettoyage : fusion des sommets doublés, normales recalculées
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
    bm.to_mesh(ob.data)
    bm.free()
    world_uv(ob)
    for p in ob.data.polygons:
        p.use_smooth = False
    return ob


def _cleanup(ob):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
    bm.to_mesh(ob.data)
    bm.free()
    world_uv(ob)
    for p in ob.data.polygons:
        p.use_smooth = False


def build_house_split(idx, name, fn, half_x, half_y, top=1e9):
    """Comme build_house, mais range à part les pièces entièrement à l'intérieur du rectangle intérieur
    (|x| < half_x, |y| < half_y, z < top) : cloisons, mobilier, escaliers, revêtements. Retourne (coque, intérieur)
    ; l'intérieur s'appelle <name>_dedans (le jeu ne le dessine que près du joueur)."""
    Ctx.rng = random.Random(1000 + idx)
    parts = [o for o in fn() if o is not None]
    bpy.context.view_layer.update()
    shell, inside = [], []
    for o in parts:
        bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
        inn = all(abs(v.x) <= half_x + 0.02 and abs(v.y) <= half_y + 0.02 and v.z <= top for v in bb)
        (inside if inn else shell).append(o)
    sh = join(shell, name)
    _cleanup(sh)
    ins = None
    if inside:
        ins = join(inside, name + "_dedans")
        _cleanup(ins)
    return sh, ins


def export_gltf(ob, out_dir, extra=None):
    os.makedirs(out_dir, exist_ok=True)
    for o in bpy.context.scene.objects:
        o.select_set(o == ob or (extra is not None and o == extra))
    bpy.context.view_layer.objects.active = ob
    path = os.path.join(out_dir, ob.name + ".gltf")
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLTF_SEPARATE", export_texture_dir="textures",
                              use_selection=True, export_yup=True, export_apply=True, export_image_format="AUTO")
    return path


def setup_render(ob, size=(1280, 720), samples=48):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = size
    sc.render.film_transparent = False
    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - Medium High Contrast"
    except TypeError:
        pass
    sc.view_settings.exposure = -0.6
    # sol (terre rouge)
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=30)
    g = new_obj("sol", bm, [])
    gm = bpy.data.materials.new("sol")
    gm.use_nodes = True
    bs = gm.node_tree.nodes.get("Principled BSDF")
    dirt = os.path.join(Ctx.tex_dir, "..", "..", "..", "textures", "terrain", "dirt_floor", "dirt_floor_Diffuse_1k.jpg") if Ctx.tex_dir else ""
    if dirt and os.path.exists(dirt):
        im = gm.node_tree.nodes.new("ShaderNodeTexImage")
        im.image = bpy.data.images.load(dirt)
        mp = gm.node_tree.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (0.4, 0.4, 1)
        tc = gm.node_tree.nodes.new("ShaderNodeTexCoord")
        gm.node_tree.links.new(tc.outputs["Object"], mp.inputs["Vector"])
        gm.node_tree.links.new(mp.outputs["Vector"], im.inputs["Vector"])
        mix = gm.node_tree.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.blend_type = "MULTIPLY"
        mix.inputs[0].default_value = 1.0
        mix.inputs[7].default_value = (0.30, 0.15, 0.08, 1)
        gm.node_tree.links.new(im.outputs["Color"], mix.inputs[6])
        gm.node_tree.links.new(mix.outputs[2], bs.inputs["Base Color"])
    else:
        bs.inputs["Base Color"].default_value = (0.42, 0.22, 0.13, 1)
    bs.inputs["Roughness"].default_value = 1.0
    g.data.materials.append(gm)
    # ciel + soleil
    world = bpy.data.worlds.new("ciel")
    sc.world = world
    world.use_nodes = True
    sky = world.node_tree.nodes.new("ShaderNodeTexSky")
    sky.sky_type = "NISHITA"
    sky.sun_elevation = math.radians(38)
    sky.sun_rotation = math.radians(210)
    world.node_tree.links.new(sky.outputs["Color"], world.node_tree.nodes["Background"].inputs["Color"])
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.35
    sun = bpy.data.objects.new("soleil", bpy.data.lights.new("soleil", "SUN"))
    sun.data.energy = 3.5
    sun.data.angle = math.radians(1.5)
    sun.rotation_euler = (math.radians(52), 0, math.radians(30))
    sc.collection.objects.link(sun)
    # caméra 3/4 à hauteur d'homme un peu surélevée
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.lens = 28
    bb = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    mn = Vector((min(v.x for v in bb), min(v.y for v in bb), min(v.z for v in bb)))
    mx = Vector((max(v.x for v in bb), max(v.y for v in bb), max(v.z for v in bb)))
    ctr = (mn + mx) / 2
    ctr.z = max(1.2, ctr.z * 0.6)
    rad = (mx - mn).length * 0.62
    cam.location = ctr + Vector((rad * 0.7, -rad * 1.3, rad * 0.18))
    direction = ctr - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def render(path):
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser()
    ap.add_argument("--textures", default=TEXTURES_DIR)
    ap.add_argument("--out", default=OUT_DIR or os.path.join(os.getcwd(), "maisons_export"))
    ap.add_argument("--render", default="", help="dossier des rendus de contrôle (vide = pas de rendu)")
    ap.add_argument("--only", type=int, default=0, help="numéro d'une seule maison (1-12)")
    ap.add_argument("--samples", type=int, default=48)
    a, _ = ap.parse_known_args(argv)
    Ctx.tex_dir = os.path.abspath(a.textures) if a.textures else ""
    if not Ctx.tex_dir or not os.path.isdir(Ctx.tex_dir):
        print("ATTENTION : dossier de textures introuvable, couleurs unies utilisées.")
        Ctx.tex_dir = ""
    for i, (name, fn) in enumerate(HOUSES, start=1):
        if a.only and a.only != i:
            continue
        clear_scene()
        ob = build_house(i, name, fn)
        tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
        path = export_gltf(ob, a.out)
        print(f"{name}: {tris} triangles, {len(ob.data.materials)} matériaux -> {path}")
        if a.render:
            os.makedirs(a.render, exist_ok=True)
            setup_render(ob, samples=a.samples)
            render(os.path.join(os.path.abspath(a.render), name + ".png"))


if __name__ == "__main__":
    main()
