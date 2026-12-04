"""San Jorge, paso 11: la plaza entera, con los volumenes de los edificios de alrededor (sobre el paso 10).

Paso 10 sin cambios + edificios de alrededor sacados del LiDAR (ver seccion "edificios"). Guarda en un
archivo NUEVO (blender/san_jorge_entera.blend, renders/san_jorge_entera/); no toca san_jorge_fotos.blend.

Paso 10, original:

El pavimento deja de seguir los dientes del hueco LiDAR: cierre morfologico de 4 m (rellena huecos de hasta 8 m
entre paños libres, como los que dejarian las casas desaparecidas dentro de la plaza), vuelta a la componente
conectada con el centro de la plaza, apertura de 2 m (quita lenguetas de calle estrechas) y filtro de mayoria.
Sigue siendo una aproximacion: el contorno real de la plaza no esta cartografiado aqui.

Uso (desde la raiz del proyecto; antes sj04_texturas.py):
    blender -b --factory-startup -P herramientas/sj11_plaza_entera.py
Guarda blender/san_jorge_entera.blend y renders en renders/san_jorge_entera/.
"""
import math
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

RAIZ = Path(__file__).resolve().parents[1]
DESTINO = RAIZ / "blender" / "san_jorge_entera.blend"
SALIDA = RAIZ / "renders" / "san_jorge_entera"

# --- parametros (estimados) ---------------------------------------------------
ANCHO, TORRE, CUERPO = 21.3, 7.4, 6.5
ALTO_TORRE, ALTO_FRONT, ALTO_CHAPITEL = 28.2, 21.8, 3.0
PROF_TORRE, PROF_PORTADA = 7.4, 1.4
NAVE_L, NAVE_ALTO, NAVE_CUMBRERA = 38.0, 18.7, 20.8
MURO_Y = -9.0                           # plano del muro de la terraza
import numpy as np                      # noqa: E402

ORIGEN_E, ORIGEN_N, COTA_REF = 726189.9868201963, 4372743.045037453, 440.0
E_ORIGEN, N_ORIGEN, COTA_TERRAZA = 726198.05, 4372640.76, 450.8      # centro del plano de la fachada
ROT = math.radians(150.0)           # -Y del modelo -> NNE (0,5; 0,866)
_d = np.load(RAIZ / "datos" / "locales" / "casco_lidar.npz")
CUB, SUELO = _d["cubierta"].astype(float), _d["suelo"].astype(float)       # cotas menos 440
VE0, VN0, VANCHO, VALTO = _d["ventana"]


def a_mundo(x, y):
    """Coordenadas del modelo -> ETRS89 UTM29N."""
    c, sn = math.cos(ROT), math.sin(ROT)
    return E_ORIGEN + c * x - sn * y, N_ORIGEN + sn * x + c * y


def mdt(x, y):
    """Cota local del MDT02 (0 = terraza) en un punto del modelo, bilinear sobre la rejilla de 2 m."""
    e, n = a_mundo(x, y)
    f = min(max((VN0 + VALTO - n) / 2.0, 0), SUELO.shape[0] - 1.0001)
    c = min(max((e - VE0) / 2.0, 0), SUELO.shape[1] - 1.0001)
    i, j = int(f), int(c)
    u, v = c - j, f - i
    z = ((SUELO[i, j] * (1 - u) + SUELO[i, j + 1] * u) * (1 - v)
         + (SUELO[i + 1, j] * (1 - u) + SUELO[i + 1, j + 1] * u) * v)
    return float(z) + COTA_REF - COTA_TERRAZA


PLAZA = round(mdt(0.0, -16.5), 2)       # cota de la plaza al pie de la escalera, medida en el MDT
print("PLAZA", PLAZA)

bpy.ops.wm.read_factory_settings(use_empty=True)
escena = bpy.context.scene


TEX = RAIZ / "texturas" / "san_jorge"


def material(nombre, rgb, rug=0.9, metal=0.0):
    m = bpy.data.materials.new(nombre)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*rgb, 1)
    bsdf.inputs["Roughness"].default_value = rug
    bsdf.inputs["Metallic"].default_value = metal
    return m


def material_tex(nombre, archivo, escala_m, rug=0.9, relieve=0.35):
    """Imagen en proyeccion de caja sobre coordenadas de objeto; el lado de la imagen mide escala_m."""
    m = bpy.data.materials.new(nombre)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = rug
    coord = nt.nodes.new("ShaderNodeTexCoord")
    mapa = nt.nodes.new("ShaderNodeMapping")
    mapa.inputs["Scale"].default_value = (1 / escala_m,) * 3
    tex = nt.nodes.new("ShaderNodeTexImage")
    img = bpy.data.images.load(str(TEX / archivo))
    tex.image, tex.projection, tex.projection_blend = img, "BOX", 0.15
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = relieve
    bump.inputs["Distance"].default_value = 0.03
    nt.links.new(coord.outputs["Object"], mapa.inputs["Vector"])
    nt.links.new(mapa.outputs["Vector"], tex.inputs["Vector"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex.outputs["Color"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return m


M = {
    "cal": material_tex("SJ_cal_blanca", "cal_color.png", 2.5, 0.95, 0.15),
    "piedra": material_tex("SJ_silleria", "silleria_color.png", 3.0, 0.85, 0.5),
    "mamp": material_tex("SJ_mamposteria", "mamposteria_color.png", 3.0, 0.95, 0.8),
    "teja": material_tex("SJ_teja", "teja_color.png", 2.0, 0.8, 0.8),
    "pizarra": material("SJ_chapitel", (0.22, 0.20, 0.19), 0.6),
    "madera": material_tex("SJ_puerta", "madera_color.png", 2.0, 0.7, 0.3),
    "suelo": material_tex("SJ_granito_plaza", "granito_plaza_color.png", 3.0, 0.8, 0.4),
    "tierra": material("SJ_terreno_seco", (0.27, 0.22, 0.16), 1.0),
    "vidrio": material("SJ_vidrio_oscuro", (0.03, 0.04, 0.05), 0.1),
    "hierro": material("SJ_hierro", (0.02, 0.02, 0.02), 0.5, 0.8),
    "bronce": material("SJ_bronce", (0.07, 0.075, 0.06), 0.5, 0.45),
}


def objeto(nombre, bm, mat):
    me = bpy.data.meshes.new(nombre)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(M[mat])
    o = bpy.data.objects.new(nombre, me)
    escena.collection.objects.link(o)
    return o


def cajas(nombre, lista, mat):
    """lista de (x0,x1,y0,y1,z0,z1)."""
    bm = bmesh.new()
    for x0, x1, y0, y1, z0, z1 in lista:
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(
            ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)) @ Matrix.Diagonal(
            (x1 - x0, y1 - y0, z1 - z0, 1)))
    return objeto(nombre, bm, mat)


def prisma_gable(nombre, x0, x1, y0, y1, zb, zc, mat):
    """Tejado a dos aguas con cumbrera paralela a Y."""
    bm = bmesh.new()
    xm = (x0 + x1) / 2
    v = [bm.verts.new(p) for p in ((x0, y0, zb), (x1, y0, zb), (x1, y1, zb), (x0, y1, zb),
                                   (xm, y0, zc), (xm, y1, zc))]
    for c in ((0, 1, 4), (3, 5, 2), (0, 4, 5, 3), (1, 2, 5, 4), (0, 3, 2, 1)):
        bm.faces.new([v[i] for i in c])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return objeto(nombre, bm, mat)


def piramide(nombre, cx, cy, lado, zb, zc, mat):
    bm = bmesh.new()
    h = lado / 2
    base = [bm.verts.new((cx + sx * h, cy + sy * h, zb)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    cima = bm.verts.new((cx, cy, zc))
    bm.faces.new(base[::-1])
    for i in range(4):
        bm.faces.new((base[i], base[(i + 1) % 4], cima))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return objeto(nombre, bm, mat)


def frontispicio(nombre, x0, x1, y0, y1, zb, zc, mat):
    return prisma_gable(nombre, x0, x1, y0, y1, zb, zc, mat)


# --- plaza y terraza ----------------------------------------------------------
cajas("SJ_terraza", [(-24, 24, MURO_Y + 1.0, 3, PLAZA, 0.0)], "suelo")
cajas("SJ_muro_terraza", [(-24, 24, MURO_Y, MURO_Y + 1.0, PLAZA, 0.0)], "mamp")
# escalera central (12 peldanos de 0,2 m) hasta un rellano, y muro con hornacina hasta la terraza
RELLANO = PLAZA + 2.4
cajas("SJ_escalera_central", [(-7.0, 7.0, MURO_Y - 6.6 + k * 0.3, MURO_Y - 3.0, PLAZA, PLAZA + 0.2 * (k + 1))
                              for k in range(12)], "piedra")
cajas("SJ_rellano", [(-7.0, 7.0, MURO_Y - 3.0, MURO_Y + 0.5, PLAZA, RELLANO)], "piedra")
cajas("SJ_hornacina", [(-1.0, 1.0, MURO_Y - 0.15, MURO_Y + 0.5, RELLANO + 0.35, RELLANO + 2.5)], "piedra")
# escaleras laterales (rectas, paralelas a la fachada) del rellano a la terraza, peldanos de 0,17 m
lat = []
NLAT = int(math.ceil(-RELLANO / 0.17))
CONTRA = -RELLANO / NLAT
for lado in (-1, 1):
    for k in range(NLAT):
        x0 = lado * (7.0 + k * 0.5)
        lat.append((min(x0, x0 + lado * 0.5), max(x0, x0 + lado * 0.5),
                    MURO_Y - 2.5, MURO_Y, PLAZA, RELLANO + CONTRA * (k + 1)))
cajas("SJ_escaleras_laterales", lat, "piedra")
# balaustrada de la terraza: pretil, pilares con bola y barandilla de hierro (se rellena mas abajo, tras definir los ayudantes)
BAL_Y = MURO_Y + 0.65

# --- fachada ------------------------------------------------------------------
xi, xd = -ANCHO / 2, ANCHO / 2
torres = [(xi, xi + TORRE, 0, PROF_TORRE, -8.0, ALTO_TORRE), (xd - TORRE, xd, 0, PROF_TORRE, -8.0, ALTO_TORRE)]
cajas("SJ_torres", torres, "cal")
cajas("SJ_cuerpo_central", [(-CUERPO / 2, CUERPO / 2, 0, PROF_TORRE, -8.0, ALTO_FRONT - 2.0)], "piedra")
Y1, Y2, Y3 = -1.4, -1.0, -0.7                     # caras de los tres cuerpos
ZC1, ZC2, ZC3 = 6.1, 11.6, ALTO_FRONT - 3.0         # techos de los cuerpos 1, 2 y 3
cajas("SJ_portada", [(-CUERPO / 2, CUERPO / 2, Y1, 0, 0.0, ZC1),
                     (-CUERPO / 2 + 0.5, CUERPO / 2 - 0.5, Y2, 0, ZC1, ZC2),
                     (-CUERPO / 2 + 1.0, CUERPO / 2 - 1.0, Y3, 0, ZC2, ZC3)], "piedra")
frontispicio("SJ_frontispicio", -CUERPO / 2 + 0.7, CUERPO / 2 - 0.7, Y3, 0.6, ZC3, ALTO_FRONT, "piedra")
for lado, cx in (("O", xi + TORRE / 2), ("E", xd - TORRE / 2)):
    piramide(f"SJ_chapitel_{lado}", cx, PROF_TORRE / 2, TORRE + 0.4, ALTO_TORRE,
             ALTO_TORRE + ALTO_CHAPITEL, "pizarra")
# esquinales de piedra a tizon y soga: frente en los cuatro cantos y, en los dos exteriores, tambien en el lateral
esq = []
for xs in (xi, xi + TORRE, xd - TORRE, xd):
    for k in range(int(ALTO_TORRE / 0.6)):
        largo = 0.9 if k % 2 == 0 else 0.5
        esq.append((xs - largo / 2, xs + largo / 2, -0.05, 0.15, k * 0.6, k * 0.6 + 0.5))
for xs, ox in ((xi, -1), (xd, 1)):
    for k in range(int(ALTO_TORRE / 0.6)):
        largo = 0.5 if k % 2 == 0 else 0.9
        esq.append((min(xs, xs + ox * 0.15), max(xs, xs + ox * 0.15), -0.05, -0.05 + largo, k * 0.6, k * 0.6 + 0.5))
cajas("SJ_esquinales", esq, "piedra")
# --- vanos y detalles --------------------------------------------------------
def caja_bm(bm, x0, x1, y0, y1, z0, z1):
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(
        ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)) @ Matrix.Diagonal((x1 - x0, y1 - y0, z1 - z0, 1)))


def cil_bm(bm, eje, c, r, largo, seg=32):
    rot = {"z": Matrix.Identity(4), "y": Matrix.Rotation(math.pi / 2, 4, "X"),
           "x": Matrix.Rotation(math.pi / 2, 4, "Y")}[eje]
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r, radius2=r,
                          depth=largo, matrix=Matrix.Translation(c) @ rot)


def arco_bm(bm, eje, c, w, z0, zs, p0, p1):
    """Hueco con medio punto: lateral centrado en c, de z0 a zs mas el semicirculo; p0..p1 en la normal."""
    if eje == "y":
        caja_bm(bm, c - w / 2, c + w / 2, p0, p1, z0, zs)
        cil_bm(bm, "y", (c, (p0 + p1) / 2, zs), w / 2, p1 - p0)
    else:
        caja_bm(bm, p0, p1, c - w / 2, c + w / 2, z0, zs)
        cil_bm(bm, "x", ((p0 + p1) / 2, c, zs), w / 2, p1 - p0)


def cortar(nombre_obj, bm_cut):
    obj = bpy.data.objects[nombre_obj]
    me = bpy.data.meshes.new("corte")
    bm_cut.to_mesh(me)
    bm_cut.free()
    cut = bpy.data.objects.new("corte", me)
    escena.collection.objects.link(cut)
    mod = obj.modifiers.new("hueco", "BOOLEAN")
    mod.operation, mod.solver, mod.object = "DIFFERENCE", "EXACT", cut
    mod.use_self = True                      # el cortador junta varios solidos que se solapan
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.modifier_apply(modifier="hueco")
    obj.select_set(False)
    bpy.data.objects.remove(cut)
    bpy.data.meshes.remove(me)


def solido(nombre, mat, f):
    bm = bmesh.new()
    f(bm)
    return objeto(nombre, bm, mat)


def lado_x(xs, sx, prof):
    """Intervalo en X de un hueco de profundidad prof en la cara lateral x=xs (sx=+1 si mira a +X)."""
    return (xs - prof, xs + 0.1) if sx > 0 else (xs - 0.1, xs + prof)


CX = (-(ANCHO - TORRE) / 2, (ANCHO - TORRE) / 2)             # ejes de las torres
YT = PROF_TORRE / 2
ZV = (10.0, 14.0, 18.0)                                       # cotas de las ventanillas
bm = bmesh.new()
for cx in CX:
    for z in ZV:
        caja_bm(bm, cx - 0.25, cx + 0.25, -0.1, 0.5, z, z + 0.8)                      # frente
        for sx in (-1, 1):
            x0_, x1_ = lado_x(cx + sx * TORRE / 2, sx, 0.5)
            caja_bm(bm, x0_, x1_, YT - 0.25, YT + 0.25, z, z + 0.8)                   # laterales
    caja_bm(bm, cx - TORRE / 2 + 1.0, cx + TORRE / 2 - 1.0, 1.0, PROF_TORRE - 1.0, 22.0, 27.0)   # camara
    arco_bm(bm, "y", cx, 1.6, 22.8, 25.4, -0.1, 1.2)                                     # arco frontal
    for sx in (-1, 1):
        x0_, x1_ = lado_x(cx + sx * TORRE / 2, sx, 1.2)
        arco_bm(bm, "x", YT, 1.6, 22.8, 25.4, x0_, x1_)                                  # arcos laterales
cortar("SJ_torres", bm)
solido("SJ_campanas", "bronce", lambda b: [caja_bm(b, cx - 0.35, cx + 0.35, YT - 0.35, YT + 0.35, 23.0, 24.2)
                                             for cx in CX])
solido("SJ_vidrios_torres", "vidrio", lambda b: [caja_bm(b, cx - 0.25, cx + 0.25, 0.45, 0.5, z, z + 0.8)
                                                   for cx in CX for z in ZV])

# portada: puerta en arco, hornacina del santo, ventana del coro y ojo de buey del frontispicio
bm = bmesh.new()
arco_bm(bm, "y", 0.0, 2.6, 0.0, 3.9, Y1 - 0.1, Y1 + 0.6)                  # puerta de 2,6 x 5,2 m
arco_bm(bm, "y", 0.0, 1.2, 7.4, 9.0, Y2 - 0.1, Y2 + 0.45)                 # hornacina del santo
caja_bm(bm, -0.65, 0.65, Y3 - 0.1, Y3 + 0.5, 12.8, 15.4)                  # ventana del coro
cortar("SJ_portada", bm)
bm = bmesh.new()
cil_bm(bm, "y", (0.0, 0.05, 20.0), 0.55, 1.5)                             # ojo de buey
cortar("SJ_frontispicio", bm)
solido("SJ_puerta", "madera", lambda b: arco_bm(b, "y", 0.0, 2.6, 0.0, 3.9, Y1 + 0.5, Y1 + 0.58))
solido("SJ_santo", "piedra", lambda b: caja_bm(b, -0.3, 0.3, Y2 + 0.05, Y2 + 0.3, 7.4, 9.1))
solido("SJ_vidrio_coro", "vidrio", lambda b: caja_bm(b, -0.6, 0.6, Y3 + 0.45, Y3 + 0.5, 12.85, 15.35))
solido("SJ_vidrio_ojo", "vidrio", lambda b: cil_bm(b, "y", (0.0, 0.0, 20.0), 0.5, 0.05))


def decoracion(b):
    for sg in (-1, 1):
        for x in (1.7, 2.5):                                                                     # columnas pareadas
            caja_bm(b, sg * x - 0.3, sg * x + 0.3, Y1 - 0.45, Y1 + 0.05, 0.0, 0.5)             # basa
            cil_bm(b, "z", (sg * x, Y1 - 0.2, 2.9), 0.2, 4.8)                                   # fuste
            caja_bm(b, sg * x - 0.28, sg * x + 0.28, Y1 - 0.45, Y1 + 0.05, 5.3, 5.6)           # capitel
        cil_bm(b, "z", (sg * 0.95, Y2 - 0.2, 8.6), 0.14, 3.2)                                    # columnas del santo
        caja_bm(b, sg * 0.95 - 0.2, sg * 0.95 + 0.2, Y2 - 0.35, Y2 + 0.05, 6.9, 7.1)
        # volutas sobre las repisas: cuña y rollo
        caja_bm(b, sg * 2.75 - (0.0 if sg > 0 else 0.7), sg * 2.75 + (0.7 if sg > 0 else 0.0), -0.75, -0.45,
                ZC1, ZC1 + 0.45)
        cil_bm(b, "y", (sg * 3.0, -0.6, ZC1 + 0.7), 0.4, 0.3)
        caja_bm(b, sg * 2.25 - (0.0 if sg > 0 else 0.5), sg * 2.25 + (0.5 if sg > 0 else 0.0), -0.5, -0.25,
                ZC2, ZC2 + 0.35)
        cil_bm(b, "y", (sg * 2.5, -0.38, ZC2 + 0.55), 0.3, 0.25)
        caja_bm(b, sg * 0.85 - 0.1, sg * 0.85 + 0.1, Y3 - 0.12, Y3 + 0.05, 12.8, 15.4)           # jambas de la ventana
    caja_bm(b, -3.45, 3.45, Y1 - 0.55, Y1 + 0.05, 5.6, ZC1)                                       # cornisa baja
    caja_bm(b, -1.25, 1.25, Y2 - 0.4, Y2 + 0.05, 10.2, 10.5)                                      # dintel del santo
    caja_bm(b, -3.0, 3.0, Y2 - 0.5, Y2 + 0.05, ZC2, ZC2 + 0.4)                                    # cornisa del coro
    caja_bm(b, -1.0, 1.0, Y3 - 0.15, Y3 + 0.05, 15.4, 15.7)                                       # dintel de la ventana
    caja_bm(b, -0.9, 0.9, Y2 - 0.25, Y2 + 0.05, 7.2, 7.4)                                         # repisa del santo
    caja_bm(b, -0.08, 0.08, -0.35, -0.2, ALTO_FRONT, ALTO_FRONT + 1.3)                            # cruz
    caja_bm(b, -0.4, 0.4, -0.35, -0.2, ALTO_FRONT + 0.8, ALTO_FRONT + 0.95)


solido("SJ_portada_decoracion", "piedra", decoracion)

# terraza: balaustrada
cajas("SJ_pretil_terraza", [(-23.0, 23.0, BAL_Y - 0.2, BAL_Y + 0.2, 0.0, 0.45)], "piedra")
XP = [x for x in range(-22, 23, 3)]
cajas("SJ_pilares_terraza", [(x - 0.17, x + 0.17, BAL_Y - 0.17, BAL_Y + 0.17, 0.0, 0.85) for x in XP], "piedra")


def remate(b):
    for x in XP:
        bmesh.ops.create_cone(b, cap_ends=True, cap_tris=False, segments=4, radius1=0.26, radius2=0.12, depth=0.22,
                              matrix=Matrix.Translation((x, BAL_Y, 0.96)) @ Matrix.Rotation(math.pi / 4, 4, "Z"))
        bmesh.ops.create_icosphere(b, subdivisions=3, radius=0.17, matrix=Matrix.Translation((x, BAL_Y, 1.2)))


solido("SJ_remates_pilares", "piedra", remate)


def barandilla(b):
    for x0, x1 in zip(XP[:-1], XP[1:]):
        for z in (0.5, 1.0):
            caja_bm(b, x0 + 0.17, x1 - 0.17, BAL_Y - 0.02, BAL_Y + 0.02, z, z + 0.04)
        n = int((x1 - x0 - 0.34) / 0.13)
        for k in range(n + 1):
            xb = x0 + 0.17 + k * (x1 - x0 - 0.34) / n
            caja_bm(b, xb - 0.012, xb + 0.012, BAL_Y - 0.012, BAL_Y + 0.012, 0.45, 1.04)


solido("SJ_barandilla", "hierro", barandilla)
# hornacina del muro: hueco de 1,1 x 1,7 m en el marco y en el muro, zocalo de granito y estatuilla
bm = bmesh.new()
caja_bm(bm, -0.55, 0.55, MURO_Y - 0.25, MURO_Y + 0.45, RELLANO + 0.5, RELLANO + 2.2)
cortar("SJ_hornacina", bm)
bm = bmesh.new()
caja_bm(bm, -0.55, 0.55, MURO_Y - 0.25, MURO_Y + 0.45, RELLANO + 0.5, RELLANO + 2.2)
cortar("SJ_muro_terraza", bm)
solido("SJ_hornacina_zocalo", "piedra", lambda b: caja_bm(b, -0.43, 0.43, MURO_Y - 0.05, MURO_Y + 0.4,
                                                           RELLANO + 0.5, RELLANO + 0.6))

K = 0.001                                   # metros por pixel de la foto (supuesto)
X0, YC, ZB = 0.0, MURO_Y + 0.22, RELLANO + 0.6


def P(px, py, w=0.0):
    """Pixel de la foto (px, py) y profundidad w (hacia el espectador) -> coordenadas del modelo."""
    return Vector((X0 + (px - 920) * K, YC - w, ZB + (1370 - py) * K))


def capsula(b, p0, p1, r0, r1=None, w0=0.0, w1=None, seg=12):
    r1 = r0 if r1 is None else r1
    w1 = w0 if w1 is None else w1
    A, B = P(*p0, w0), P(*p1, w1)
    d = B - A
    if d.length > 1e-6:
        rot = Vector((0, 0, 1)).rotation_difference(d.normalized()).to_matrix().to_4x4()
        bmesh.ops.create_cone(b, cap_ends=True, cap_tris=False, segments=seg, radius1=r0 * K, radius2=r1 * K,
                              depth=d.length, matrix=Matrix.Translation((A + B) / 2) @ rot)
    for C, r in ((A, r0), (B, r1)):
        bmesh.ops.create_icosphere(b, subdivisions=2, radius=r * K, matrix=Matrix.Translation(C))


def elipsoide(b, c, rx, ry, rz, w=0.0, giro=0.0):
    m = Matrix.Translation(P(*c, w)) @ Matrix.Rotation(giro, 4, "Y") @ Matrix.Diagonal((rx * K, ry * K, rz * K, 1))
    bmesh.ops.create_icosphere(b, subdivisions=3, radius=1.0, matrix=m)


def estatuilla(b):
    # caballo: grupa, tronco, cuello, cabeza, cuatro patas y cola
    elipsoide(b, (1230, 1000), 170, 150, 170)
    capsula(b, (1230, 1000), (850, 820), 150, 130)
    capsula(b, (840, 800), (800, 520), 95, 70)
    capsula(b, (810, 520), (690, 535), 62, 38)                                     # cabeza
    capsula(b, (760, 480), (790, 440), 30, 18)                                     # orejas
    capsula(b, (780, 840), (570, 825), 42, 34, 0.05)                               # brazo alzado delantero
    capsula(b, (570, 825), (560, 1000), 34, 28, 0.05)
    elipsoide(b, (565, 1020), 34, 30, 30, 0.05)                                    # casco
    capsula(b, (820, 870), (680, 900), 36, 30, -0.07)                              # otra pata delantera
    capsula(b, (680, 900), (655, 1070), 30, 25, -0.07)
    capsula(b, (1250, 1050), (1230, 1170), 55, 40, 0.06)                           # patas traseras
    capsula(b, (1230, 1170), (1165, 1300), 40, 26, 0.06)
    capsula(b, (1300, 1020), (1290, 1140), 50, 36, -0.07)
    capsula(b, (1290, 1140), (1240, 1290), 36, 24, -0.07)
    capsula(b, (1330, 900), (1365, 990), 30, 24)                                   # cola
    capsula(b, (1365, 990), (1340, 1080), 24, 20)
    capsula(b, (1340, 1080), (1385, 1110), 20, 26)
    # jinete: tronco, yelmo, brazo con la espada rota, otro brazo, capa y piernas
    capsula(b, (990, 640), (960, 800), 78, 70)
    elipsoide(b, (990, 435), 68, 72, 70)
    capsula(b, (950, 580), (885, 345), 30, 26)
    elipsoide(b, (880, 345), 32, 32, 32)
    capsula(b, (880, 335), (905, 265), 10, 7)
    capsula(b, (1060, 650), (1050, 760), 42, 34, 0.04)
    capsula(b, (1050, 760), (960, 740), 32, 28, 0.04)
    capsula(b, (1070, 620), (1230, 850), 38, 26, -0.06)                            # capa
    capsula(b, (960, 820), (900, 900), 58, 46)                                      # muslo
    capsula(b, (900, 900), (905, 1110), 44, 34)                                     # pierna
    capsula(b, (905, 1120), (835, 1150), 30, 22)                                    # pie
    capsula(b, (1100, 880), (960, 830), 46, 40, -0.03)                              # silla
    # dragon tumbado: cuerpo, cola, cuello, cabeza con fauces y lanza clavada
    capsula(b, (1100, 1300), (700, 1280), 58, 50)
    capsula(b, (1100, 1300), (1190, 1320), 48, 30)
    capsula(b, (700, 1280), (545, 1245), 48, 40)
    capsula(b, (550, 1250), (470, 1245), 46, 34)
    capsula(b, (545, 1225), (470, 1150), 28, 14)
    capsula(b, (640, 1200), (655, 1100), 7, 5)
    caja_bm(b, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0) if False else None


est = solido("SJ_san_jorge_estatuilla", "bronce", estatuilla)
for pol in est.data.polygons:
    pol.use_smooth = True
# sin subdivision: sobre capsulas solapadas da un aspecto de globos

# --- nave ---------------------------------------------------------------------
cajas("SJ_nave_muros", [(-ANCHO / 2 + TORRE - 0.01, ANCHO / 2 - TORRE + 0.01, PROF_TORRE - 0.02, NAVE_L, -8.0, NAVE_ALTO),
                        (-ANCHO / 2, -ANCHO / 2 + TORRE, PROF_TORRE - 0.02, NAVE_L, -8.0, NAVE_ALTO),
                        (ANCHO / 2 - TORRE, ANCHO / 2, PROF_TORRE - 0.02, NAVE_L, -8.0, NAVE_ALTO)], "cal")
prisma_gable("SJ_nave_tejado", -ANCHO / 2 - 0.3, ANCHO / 2 + 0.3, PROF_TORRE, NAVE_L + 0.3,
             NAVE_ALTO, NAVE_CUMBRERA, "teja")

# crucero (cubierta a 475 m) y linterna (478 m), a unos 18 m de la fachada, segun el LiDAR
yc = PROF_TORRE + 14.0
cajas("SJ_crucero", [(-5.5, 5.5, yc - 4.5, yc + 4.5, NAVE_CUMBRERA - 1.0, 24.2)], "cal")
cajas("SJ_linterna", [(-1.6, 1.6, yc - 1.6, yc + 1.6, 24.2, 27.2)], "cal")

# --- terreno y pavimento de la plaza (sin edificios) -------------------------------
def suave(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


XS = np.arange(-60, 61)
YS = np.arange(-75, 46)
ancho_x = len(XS)
zt = np.zeros((len(YS), ancho_x))
for iy, y in enumerate(YS):
    for ix, x in enumerate(XS):
        zm = mdt(float(x), float(y))
        dist = math.hypot(max(abs(x) - 30.0, 0.0), max(y + 14.0, 0.0, -50.0 - y))
        z = PLAZA + (zm - PLAZA) * suave(dist / 14.0)
        if abs(x) < 24.5 and MURO_Y + 1.0 > y > MURO_Y - 1.0 or abs(x) < 24.5 and -8.0 < y < 3.5:
            z = min(z, -0.4)               # bajo la terraza de la iglesia
        zt[iy, ix] = z

# zona abierta (sin cubierta LiDAR) conectada con la plaza
nf, nc = len(YS) - 1, ancho_x - 1
libre = np.zeros((nf, nc), bool)
for iy in range(nf):
    for ix in range(nc):
        e, n = a_mundo(XS[ix] + 0.5, YS[iy] + 0.5)
        i, j = int(VN0 + VALTO - n), int(e - VE0)
        libre[iy, ix] = not (0 <= i < CUB.shape[0] and 0 <= j < CUB.shape[1]) or np.isnan(CUB[i, j])
from collections import deque       # noqa: E402
pav = np.zeros_like(libre)
ini = (int(-30 - YS[0]), int(0 - XS[0]))
cola = deque([ini])
pav[ini] = True
while cola:
    iy, ix = cola.popleft()
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        a, b = iy + dy, ix + dx
        if 0 <= a < nf and 0 <= b < nc and libre[a, b] and not pav[a, b]:
            pav[a, b] = True
            cola.append((a, b))
for _ in range(4):                  # filtro de mayoria 5x5: bordes limpios, sin dientes de 1 m
    q = np.pad(pav.astype(int), 2)
    suma = sum(q[2 + dy:2 + dy + nf, 2 + dx:2 + dx + nc] for dy in range(-2, 3) for dx in range(-2, 3))
    pav = suma >= 13
def dilata(m, r):
    q = np.pad(m, r)
    out = np.zeros_like(m)
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            out |= q[r + dy:r + dy + m.shape[0], r + dx:r + dx + m.shape[1]]
    return out


def erosiona(m, r):
    return ~dilata(~m, r)


pav = erosiona(dilata(pav, 4), 4) & ~(~libre & ~pav & False)      # cierre de 4 celdas
pav = dilata(erosiona(pav, 2), 2)                                   # apertura de 2 celdas
comp = np.zeros_like(pav)                                           # solo la componente del centro
if pav[ini]:
    cola = deque([ini])
    comp[ini] = True
    while cola:
        iy, ix = cola.popleft()
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            a_, b_ = iy + dy, ix + dx
            if 0 <= a_ < nf and 0 <= b_ < nc and pav[a_, b_] and not comp[a_, b_]:
                comp[a_, b_] = True
                cola.append((a_, b_))
    pav = comp
print("PAVIMENTO m2", int(pav.sum()), "de", nf * nc, "(libre", int(libre.sum()), ")")

verts = [(float(x), float(y), float(zt[iy, ix])) for iy, y in enumerate(YS) for ix, x in enumerate(XS)]
caras, mats = [], []
for iy in range(nf):
    for ix in range(nc):
        a = iy * ancho_x + ix
        caras.append((a, a + 1, a + ancho_x + 1, a + ancho_x))
        mats.append(0 if pav[iy, ix] else 1)
# faldon de 4 m alrededor, para que el borde no quede en el aire
borde = ([(iy * ancho_x) for iy in range(len(YS))][::-1] + [(len(YS) - 1) * ancho_x + ix for ix in range(ancho_x)]
         + [iy * ancho_x + ancho_x - 1 for iy in range(len(YS) - 1, -1, -1)] + [ix for ix in range(ancho_x - 1, -1, -1)])
base_i = len(verts)
for v in borde:
    verts.append((verts[v][0], verts[v][1], verts[v][2] - 4.0))
for k in range(len(borde)):
    k2 = (k + 1) % len(borde)
    caras.append((borde[k], borde[k2], base_i + k2, base_i + k))
    mats.append(1)
me = bpy.data.meshes.new("SJ_terreno_MDT02")
me.from_pydata(verts, [], caras)
me.materials.append(M["suelo"])
me.materials.append(M["tierra"])
me.update()
me.polygons.foreach_set("material_index", np.array(mats, np.int32))
bmt = bmesh.new()
bmt.from_mesh(me)
bmesh.ops.recalc_face_normals(bmt, faces=bmt.faces)
bmt.to_mesh(me)
bmt.free()
terr = bpy.data.objects.new("SJ_terreno_MDT02", me)
escena.collection.objects.link(terr)

# --- edificios alrededor de la plaza: volumenes del LiDAR PNOA (paso 11) ---------------------------------
# Cada celda de 1 m con cubierta LiDAR a >= 2,5 m sobre el MDT es edificio. La cubierta se suaviza con una
# mediana 3x3 (quita chimeneas y ruido) y se modela como superficie continua dentro de cada bloque; donde dos
# celdas vecinas difieren mas de 1,5 m se levanta un muro entre ellas. Muros hasta 0,6 m bajo el terreno.
# Sin fachadas, vanos ni aleros: VOLUMEN, no arquitectura. La iglesia (sj03-sj10) se excluye del LiDAR.
from scipy.ndimage import median_filter     # noqa: E402

cub_f = median_filter(np.nan_to_num(CUB, nan=-999.0), size=3)
cub_f[np.isnan(CUB)] = np.nan


def cub_modelo(x, y):
    """Cota de cubierta (sistema del modelo, 0 = terraza) en la celda LiDAR bajo el punto, o None."""
    e, n = a_mundo(x, y)
    i, j = int(VN0 + VALTO - n), int(e - VE0)
    if not (0 <= i < cub_f.shape[0] and 0 <= j < cub_f.shape[1]) or np.isnan(cub_f[i, j]):
        return None
    return float(cub_f[i, j]) + COTA_REF - COTA_TERRAZA


def en_iglesia(x, y):
    return abs(x) < 12.0 and -1.5 < y < 40.0


techo = np.full((nf, nc), np.nan)
for iy in range(nf):
    for ix in range(nc):
        x, y = XS[ix] + 0.5, YS[iy] + 0.5
        if pav[iy, ix] or en_iglesia(x, y):
            continue
        z = cub_modelo(x, y)
        suelo_c = min(zt[iy, ix], zt[iy + 1, ix + 1], zt[iy, ix + 1], zt[iy + 1, ix])
        if z is not None and z - mdt(x, y) >= 2.5:
            techo[iy, ix] = max(z, suelo_c + 2.5)
edif = ~np.isnan(techo)
SALTO = 1.5


def esquina(iy, ix, ref):
    """Cota de la esquina inferior-izquierda de la celda (iy, ix) vista desde una celda de techo ref."""
    vals = [techo[a, b] for a in (iy - 1, iy) for b in (ix - 1, ix)
            if 0 <= a < nf and 0 <= b < nc and edif[a, b] and abs(techo[a, b] - ref) <= SALTO]
    return sum(vals) / len(vals) if vals else ref


bm = bmesh.new()
bm_tejado = bmesh.new()


def quad(b, pts):
    vs = [b.verts.new(p) for p in pts]
    b.faces.new(vs)


for iy in range(nf):
    for ix in range(nc):
        if not edif[iy, ix]:
            continue
        t = techo[iy, ix]
        x0, x1, y0, y1 = float(XS[ix]), float(XS[ix] + 1), float(YS[iy]), float(YS[iy] + 1)
        z00, z10 = esquina(iy, ix, t), esquina(iy, ix + 1, t)
        z01, z11 = esquina(iy + 1, ix, t), esquina(iy + 1, ix + 1, t)
        quad(bm_tejado, ((x0, y0, z00), (x1, y0, z10), (x1, y1, z11), (x0, y1, z01)))
        # muros en los cuatro lados: hacia celda sin edificio (hasta el terreno) o hacia un salto de cubierta
        for (dy, dx), (pa, pb) in (((-1, 0), ((x0, y0, z00), (x1, y0, z10))), ((0, 1), ((x1, y0, z10), (x1, y1, z11))),
                                   ((1, 0), ((x1, y1, z11), (x0, y1, z01))), ((0, -1), ((x0, y1, z01), (x0, y0, z00)))):
            a, b_ = iy + dy, ix + dx
            vecino = 0 <= a < nf and 0 <= b_ < nc and edif[a, b_]
            if vecino and abs(techo[a, b_] - t) <= SALTO:
                continue
            if vecino and techo[a, b_] > t:
                continue                        # el muro lo pone la celda mas alta
            if vecino:
                za = zb = techo[a, b_]
                za = min(za, pa[2]); zb = min(zb, pb[2])
            else:
                za = zb = min(zt[iy, ix], zt[iy + 1, ix + 1], zt[iy, ix + 1], zt[iy + 1, ix]) - 0.6
            quad(bm, (pa, pb, (pb[0], pb[1], zb), (pa[0], pa[1], za)))
for b in (bm, bm_tejado):
    bmesh.ops.remove_doubles(b, verts=b.verts, dist=0.02)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
print("EDIFICIOS celdas", int(edif.sum()), "m2; altura media sobre terreno",
      round(float(np.nanmean(techo - zt[:-1, :-1])), 1))
objeto("SJ_edificios_muros", bm, "mamp")
objeto("SJ_edificios_cubiertas", bm_tejado, "teja")

# --- hilera de bancos y balaustrada en el borde este del pavimento (posicion NO verificada) -----------------
mejor = None
for ix in range(nc - 1):
    run = []
    for iy in range(nf):
        x, y = XS[ix] + 1.0, YS[iy] + 0.5
        borde_ = pav[iy, ix] and not pav[iy, ix + 1] and 3.0 < x < 45.0 and -58.0 < y < -17.0
        if borde_:
            run.append(iy)
        else:
            if len(run) >= 6 and (mejor is None or len(run) > len(mejor[1])):
                mejor = (ix, run)
            run = []
    if len(run) >= 6 and (mejor is None or len(run) > len(mejor[1])):
        mejor = (ix, run)
bancos, postes, vallas = [], [], []
if mejor:
    ix, run = mejor
    xb = XS[ix] + 1.0 - 0.9
    y_a, y_b = YS[run[0]] + 1.5, YS[run[-1]] + 0.0
    yb = y_a
    while yb + 1.9 <= y_b:
        zc = float(zt[int(yb + 1.0 - YS[0]), int(xb - XS[0])])
        bancos.append((xb - 0.25, xb + 0.25, yb, yb + 1.9, zc - 0.2, zc + 0.45))
        yb += 2.2
    xr = XS[ix] + 1.0 - 0.15
    yp = y_a - 0.4
    while yp <= y_b + 0.4:
        zc = float(zt[int(yp - YS[0]), int(xr - XS[0])])
        postes.append((xr, yp, zc))
        yp += 3.0
    print("BANCOS", len(bancos), "en x=%.1f" % xb, "y", y_a, y_b)
    cajas("SJ_bancos_granito", bancos, "suelo")
    cajas("SJ_pilares_borde", [(x - 0.17, x + 0.17, y - 0.17, y + 0.17, z - 0.2, z + 0.85) for x, y, z in postes], "piedra")

    def remates_borde(b):
        for x, y, z in postes:
            bmesh.ops.create_cone(b, cap_ends=True, cap_tris=False, segments=4, radius1=0.26, radius2=0.12, depth=0.22,
                                  matrix=Matrix.Translation((x, y, z + 0.96)) @ Matrix.Rotation(math.pi / 4, 4, "Z"))
            bmesh.ops.create_icosphere(b, subdivisions=3, radius=0.17, matrix=Matrix.Translation((x, y, z + 1.2)))
    solido("SJ_remates_borde", "piedra", remates_borde)

    def vallas_borde(b):
        for (x0_, y0_, z0_), (x1_, y1_, z1_) in zip(postes[:-1], postes[1:]):
            for dz in (0.5, 1.0):
                n = int((y1_ - y0_ - 0.34) / 0.13)
                zm = (z0_ + z1_) / 2
                caja_bm(b, x0_ - 0.02, x0_ + 0.02, y0_ + 0.17, y1_ - 0.17, zm + dz, zm + dz + 0.04)
            for k in range(n + 1):
                yv = y0_ + 0.17 + k * (y1_ - y0_ - 0.34) / n
                caja_bm(b, x0_ - 0.012, x0_ + 0.012, yv - 0.012, yv + 0.012, zm + 0.45, zm + 1.04)
    solido("SJ_barandilla_borde", "hierro", vallas_borde)

# --- georreferencia: mismo sistema local que santa_maria.blend ----------------
raiz = bpy.data.objects.new("SJ_iglesia_San_Francisco_Javier", None)
escena.collection.objects.link(raiz)
raiz.location = (E_ORIGEN - ORIGEN_E, N_ORIGEN - ORIGEN_N, COTA_TERRAZA - COTA_REF)
raiz.rotation_euler = (0, 0, ROT)
for o in list(escena.objects):
    if o is not raiz:
        o.parent = raiz

# --- escena -------------------------------------------------------------------
escena.render.engine = "CYCLES"
escena.cycles.device, escena.cycles.samples = "CPU", 24
escena.render.resolution_x, escena.render.resolution_y = 1600, 1000
sol_d = bpy.data.lights.new("Sol_SJ", "SUN")
sol_d.energy = 4.0
sol = bpy.data.objects.new("Sol_SJ", sol_d)
sol.rotation_euler = (math.radians(55), 0, math.radians(35))
escena.collection.objects.link(sol)
mundo = bpy.data.worlds.new("Cielo_SJ")
mundo.use_nodes = True
mundo.node_tree.nodes["Background"].inputs[0].default_value = (0.45, 0.62, 0.9, 1)
escena.world = mundo
cd = bpy.data.cameras.new("CAM_SJ")
cam = bpy.data.objects.new("CAM_SJ", cd)
escena.collection.objects.link(cam)
escena.camera = cam
cd.lens = 28
SALIDA.mkdir(parents=True, exist_ok=True)


def foto(nombre, desde, hacia):
    d, h = Vector(desde), Vector(hacia)
    cam.location = d
    cam.rotation_euler = (h - d).to_track_quat("-Z", "Y").to_euler()
    escena.render.filepath = str(SALIDA / f"{nombre}.png")
    bpy.ops.render.render(write_still=True)


bpy.context.view_layer.update()
R = Matrix.Rotation(ROT, 4, "Z")


def mundo_(p):
    return raiz.matrix_world @ Vector(p)


foto("pie_frente", mundo_((0, -40, PLAZA + 1.7)), mundo_((0, 0, 12)))
foto("pie_diagonal", mundo_((-28, -34, PLAZA + 1.7)), mundo_((0, 0, 12)))
foto("plaza_pie", mundo_((22, -58, PLAZA + 1.7)), mundo_((-4, -10, 4)))
foto("desde_escalinata", mundo_((0, MURO_Y + 1.5, 1.7)), mundo_((0, -50, PLAZA + 3)))
foto("aerea_NE", mundo_((70, -60, 55)), mundo_((0, -5, 0)))
foto("aerea_SO", mundo_((-55, 75, 60)), mundo_((0, -10, 0)))
foto("plaza_aerea", mundo_((-75, -95, 50)), mundo_((0, -25, 0)))
cd.type, cd.ortho_scale, cd.clip_end = "ORTHO", 130.0, 1000.0
cam.location = mundo_((0, -25, 120))
cam.rotation_euler = (0, 0, ROT)
escena.render.resolution_x, escena.render.resolution_y = 1300, 1300
escena.render.filepath = str(SALIDA / "plaza_cenital.png")
bpy.ops.render.render(write_still=True)
cd.type = "PERSP"
escena.render.resolution_x, escena.render.resolution_y = 1600, 1000

# --- comprobacion contra el LiDAR: cota de cubierta del modelo en cada celda dentro de la planta
import numpy as np
dg = bpy.context.evaluated_depsgraph_get()
d = np.load(RAIZ / "datos" / "locales" / "casco_lidar.npz")
cub = d["cubierta"].astype(float)
e0, n0, _, alto = d["ventana"]
difs = []
inv = raiz.matrix_world.inverted()
for i in range(cub.shape[0]):
    for j in range(cub.shape[1]):
        if np.isnan(cub[i, j]):
            continue
        x, y = e0 + j + 0.5 - ORIGEN_E, n0 + alto - i - 0.5 - ORIGEN_N
        q = inv @ Vector((x, y, 0.0))
        if -9.5 < q.x < 9.5 and 1.0 < q.y < 34.0:          # dentro de la nave
            ok, p, _, _, ob, _ = escena.ray_cast(dg, Vector((x, y, 80.0)), Vector((0, 0, -1)))
            if ok and ob.name.startswith(("SJ_nave", "SJ_crucero", "SJ_linterna", "SJ_torres", "SJ_chapitel")):
                difs.append(p.z - cub[i, j])
difs = np.array(difs)
print("COMPARACION_LIDAR celdas", len(difs), "mediana", round(float(np.median(difs)), 2),
      "abs_mediana", round(float(np.median(np.abs(difs))), 2), "p10/p90",
      round(float(np.percentile(difs, 10)), 2), round(float(np.percentile(difs, 90)), 2))
bpy.ops.wm.save_as_mainfile(filepath=str(DESTINO), compress=True)
bpy.ops.file.make_paths_relative()                      # texturas relativas al .blend
bpy.ops.wm.save_as_mainfile(filepath=str(DESTINO), compress=True)
print("OK", DESTINO)
