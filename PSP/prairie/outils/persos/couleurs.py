"""Matières Blender : couleur (relevée sur l'image de dev), grain, image éventuelle. Couleurs sRGB 0..255."""
import os
import bpy
from commun import TRAV
UNI = dict(
    olive=(100, 100, 64), olive_sangle=(80, 80, 50), olive_sombre=(70, 70, 44), vert_brun=(92, 90, 58), vert_brun_sangle=(66, 62, 44), gilet_m23=(88, 88, 56), gilet_m23_sangle=(54, 52, 42), noir=(42, 40, 39), noir_sangle=(28, 27, 27),
    charbon=(66, 60, 56), charbon_sangle=(40, 37, 36), brun_piece=(112, 86, 58), brun_piece_sangle=(76, 58, 42), kaki=(146, 118, 76), kaki_sombre=(120, 96, 62), chemise_t2=(98, 95, 58), chemise_t3=(64, 58, 56), tshirt=(62, 70, 46), tshirt_noir=(44, 42, 42),
    cuir_noir=(46, 43, 41), cuir_noir_sombre=(26, 24, 24), cuir_brun=(98, 76, 58), cuir_brun_sombre=(58, 44, 34), semelle=(34, 32, 31), lacet=(62, 57, 50), metal=(120, 112, 96), metal_noir=(52, 50, 48), plastique=(38, 38, 36), couture=(52, 48, 34),
    beret_noir=(40, 43, 48), beret_bleu=(22, 108, 178), beret_rouge=(150, 36, 42), beret_vert=(50, 78, 46), bandeau=(24, 23, 23), casquette=(150, 128, 90), casquette_sombre=(124, 104, 72), cagoule=(38, 37, 38), verre=(14, 15, 18), monture=(18, 18, 19), rouge=(182, 40, 34), vert=(36, 104, 56), insigne_bleu=(28, 120, 190), insigne_vert=(40, 112, 70), laiton=(196, 160, 82), blanc=(224, 220, 210))
IMG = dict(casquette_usee=('casquette_usee', .55), camo_fardc=('camo_fardc', (.80, .98)), camo_m23=('camo_m23', (.80, .90)), camo_t2=('camo_t2', .72), olive_m23=('olive_m23', .72), keffieh_noir=('keffieh_noir', .60), keffieh_rouge=('keffieh_rouge', .52), texte_FARDC=('texte_FARDC', 1), texte_M23=('texte_M23', 1), drapeau=('drapeau', 1), ecu_fardc=('ecu_fardc', 1), ecu_m23=('ecu_m23', 1))
RUG = dict(cuir_noir=.42, cuir_brun=.5, verre=.08, monture=.25, metal=.4, metal_noir=.4, plastique=.5, semelle=.7)
GRAIN = dict(cuir_noir=(60, .10), cuir_brun=(60, .16), beret_noir=(420, .16), beret_bleu=(420, .12), beret_rouge=(420, .13), beret_vert=(420, .14), cagoule=(300, .12), verre=(1, 0), monture=(1, 0))
def lin(c): return tuple((v / 255 / 12.92 if v / 255 <= .04045 else ((v / 255 + .055) / 1.055) ** 2.4) for v in c) + (1,)


def matiere(nom):
    """matière par son nom ; la couleur finale passe par un noeud nommé « teinte » (repris pour cuire la couleur seule)"""
    m = bpy.data.materials.get(nom)
    if m: return m
    m = bpy.data.materials.new(nom); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = RUG.get(nom, .92)
    if nom.startswith('peau:'):      # peau peinte : image entière, coordonnées propres
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(nom[5:], check_existing=True); u = nt.nodes.new('ShaderNodeUVMap'); u.uv_map = 'motif'; nt.links.new(u.outputs[0], t.inputs[0]); nt.links.new(t.outputs[0], b.inputs['Base Color']); b.inputs['Roughness'].default_value = .62; r = nt.nodes.new('NodeReroute'); r.name = 'teinte'; nt.links.new(t.outputs[0], r.inputs[0]); nt.links.new(r.outputs[0], b.inputs['Base Color']); return m
    if nom in IMG:
        f, taille = IMG[nom]; t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(TRAV + '/mat/' + f + '.png', check_existing=True); u = nt.nodes.new('ShaderNodeUVMap'); u.uv_map = 'motif'
        if taille != 1: s = nt.nodes.new('ShaderNodeMapping'); tx, ty = taille if isinstance(taille, tuple) else (taille, taille); s.inputs['Scale'].default_value = (1 / tx, 1 / ty, 1); nt.links.new(u.outputs[0], s.inputs[0]); nt.links.new(s.outputs[0], t.inputs[0])
        else: t.extension = 'EXTEND'; nt.links.new(u.outputs[0], t.inputs[0])
        src = t.outputs[0]
    else: c = nt.nodes.new('ShaderNodeRGB'); c.outputs[0].default_value = lin(UNI[nom]); src = c.outputs[0]
    # grain fin et taches larges : le tissu n'est jamais uni
    f, a = GRAIN.get(nom, (260, .13)); g = nt.nodes.new('ShaderNodeTexCoord'); mul = None
    if a:
        n1 = nt.nodes.new('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value = f; n1.inputs['Detail'].default_value = 3; n2 = nt.nodes.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 14; n2.inputs['Detail'].default_value = 4; nt.links.new(g.outputs['Object'], n1.inputs[0]); nt.links.new(g.outputs['Object'], n2.inputs[0])
        def math(op, x, y): q = nt.nodes.new('ShaderNodeMath'); q.operation = op; [nt.links.new(v, q.inputs[i]) if not isinstance(v, (int, float)) else setattr(q.inputs[i], 'default_value', v) for i, v in enumerate((x, y))]; return q.outputs[0]
        k = math('ADD', math('MULTIPLY', math('SUBTRACT', n1.outputs[0], .5), a * 2.4), math('ADD', math('MULTIPLY', math('SUBTRACT', n2.outputs[0], .5), a * 4.4), 1.0)); v = nt.nodes.new('ShaderNodeVectorMath'); v.operation = 'SCALE'; nt.links.new(src, v.inputs[0]); nt.links.new(k, v.inputs['Scale']); src = v.outputs[0]
    if nom not in ('verre', 'monture'):      # usure : arêtes plus claires, creux plus sombres
        ge = nt.nodes.new('ShaderNodeNewGeometry'); mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = .43; mr.inputs['From Max'].default_value = .57; mr.inputs['To Min'].default_value = .62; mr.inputs['To Max'].default_value = 1.38; nt.links.new(ge.outputs['Pointiness'], mr.inputs[0]); v = nt.nodes.new('ShaderNodeVectorMath'); v.operation = 'SCALE'; nt.links.new(src, v.inputs[0]); nt.links.new(mr.outputs[0], v.inputs['Scale']); src = v.outputs[0]
    r = nt.nodes.new('NodeReroute'); r.name = 'teinte'; nt.links.new(src, r.inputs[0]); nt.links.new(r.outputs[0], b.inputs['Base Color']); return m


def objet(nom, P, F, mat, uv=None, lisse=True):
    me = bpy.data.meshes.new(nom); me.from_pydata(P.tolist(), [], F.tolist()); me.polygons.foreach_set('use_smooth', [lisse] * len(me.polygons))
    if uv is not None: l = me.uv_layers.new(name='motif'); l.data.foreach_set('uv', uv.reshape(-1).astype('f4'))
    me.materials.append(matiere(mat)); me.update(); o = bpy.data.objects.new(nom, me); bpy.context.scene.collection.objects.link(o); return o
