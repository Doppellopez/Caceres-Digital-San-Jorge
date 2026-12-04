"""San Jorge, paso 2: iglesia de San Francisco Javier modelada a partir de fotos, SIN georreferenciar.

PROVISIONAL. Sin ortofoto no se ha localizado la iglesia en el LiDAR (ver sj01), asi que se
modela aislada, con la fachada a -Y, el centro de la fachada en x=0,y=0 y la terraza en z=0.
Las medidas son ESTIMACIONES sobre las fotos de Jorge (`Qazrix/Photos`, origen y licencia sin
comprobar; no se usan sus pixeles), con escala humana (~1,7 m) y la anchura de fachada supuesta:
  fachada 18 m (torres 5 m, cuerpo central 8 m); torres 21 m con chapitel; frontispicio 16 m;
  puerta 4,3 m; muro de la terraza 5 m sobre la plaza; nave 18 x 34 m, cumbrera 14 m.
Sin vanos reales de la nave, sin cuerpo trasero, sin edificios vecinos.

Uso (desde la raiz del proyecto):
    blender -b --factory-startup -P herramientas/sj02_iglesia_fotos.py
Guarda blender/san_jorge_fotos.blend y renders en renders/san_jorge_fotos/.
"""
import math
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

RAIZ = Path(__file__).resolve().parents[1]
DESTINO = RAIZ / "blender" / "san_jorge_fotos.blend"
SALIDA = RAIZ / "renders" / "san_jorge_fotos"

# --- parametros (estimados) ---------------------------------------------------
ANCHO, TORRE, CUERPO = 18.0, 5.0, 8.0
ALTO_TORRE, ALTO_FRONT, ALTO_CHAPITEL = 18.5, 16.0, 2.6
PROF_TORRE, PROF_PORTADA = 5.0, 1.4
NAVE_L, NAVE_ALTO, NAVE_CUMBRERA = 34.0, 11.0, 14.5
PLAZA, MURO_Y = -5.0, -10.0            # cota de la plaza y plano del muro de la terraza

bpy.ops.wm.read_factory_settings(use_empty=True)
escena = bpy.context.scene


def material(nombre, rgb, rug=0.9):
    m = bpy.data.materials.new(nombre)
    m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*rgb, 1)
    m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = rug
    return m


M = {
    "cal": material("SJ_cal_blanca", (0.80, 0.78, 0.72)),
    "piedra": material("SJ_piedra", (0.55, 0.47, 0.35)),
    "mamp": material("SJ_mamposteria", (0.42, 0.34, 0.26)),
    "teja": material("SJ_teja", (0.45, 0.20, 0.13)),
    "pizarra": material("SJ_chapitel", (0.22, 0.20, 0.19)),
    "madera": material("SJ_puerta", (0.20, 0.07, 0.06)),
    "suelo": material("SJ_granito_plaza", (0.50, 0.46, 0.40)),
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
cajas("SJ_plaza", [(-45, 45, -60, MURO_Y - 9, PLAZA - 0.4, PLAZA)], "suelo")
cajas("SJ_terraza", [(-24, 24, MURO_Y + 1.0, 3, PLAZA, 0.0)], "suelo")
cajas("SJ_muro_terraza", [(-24, 24, MURO_Y, MURO_Y + 1.0, PLAZA, 0.0)], "mamp")
# escalera central en 8 escalones hasta un rellano y muro con hornacina
escalones = []
for k in range(8):
    escalones.append((-7.0, 7.0, MURO_Y - 9 + k * 0.8, MURO_Y - 6, PLAZA, PLAZA + 0.18 * (k + 1)))
cajas("SJ_escalera_central", escalones, "piedra")
cajas("SJ_rellano", [(-7.0, 7.0, MURO_Y - 6, MURO_Y + 0.5, PLAZA, PLAZA + 1.5)], "piedra")
cajas("SJ_hornacina", [(-1.6, 1.6, MURO_Y - 0.1, MURO_Y + 0.5, PLAZA + 1.5, PLAZA + 4.4)], "piedra")
# escaleras laterales (rectas, paralelas a la fachada) del rellano a la terraza
lat = []
for lado in (-1, 1):
    for k in range(14):
        x0 = lado * (7.0 + k * 0.9)
        lat.append((min(x0, x0 + lado * 0.9), max(x0, x0 + lado * 0.9),
                    MURO_Y - 2.0, MURO_Y + 0.0, PLAZA, PLAZA + 1.5 + k * 0.25))
cajas("SJ_escaleras_laterales", lat, "piedra")
# balaustres de remate de la terraza (pilares de granito)
pil = [(x - 0.2, x + 0.2, MURO_Y + 0.4, MURO_Y + 0.8, 0.0, 1.1) for x in range(-23, 24, 3)]
cajas("SJ_pilares_terraza", pil, "piedra")

# --- fachada ------------------------------------------------------------------
xi, xd = -ANCHO / 2, ANCHO / 2
torres = [(xi, xi + TORRE, 0, PROF_TORRE, 0.0, ALTO_TORRE), (xd - TORRE, xd, 0, PROF_TORRE, 0.0, ALTO_TORRE)]
cajas("SJ_torres", torres, "cal")
cajas("SJ_cuerpo_central", [(-CUERPO / 2, CUERPO / 2, 0, PROF_TORRE, 0.0, ALTO_FRONT - 2.0)], "piedra")
cajas("SJ_portada", [(-CUERPO / 2, CUERPO / 2, -PROF_PORTADA, 0, 0.0, ALTO_FRONT - 3.0)], "piedra")
frontispicio("SJ_frontispicio", -CUERPO / 2 - 0.3, CUERPO / 2 + 0.3, -PROF_PORTADA, 0.6, ALTO_FRONT - 3.0,
             ALTO_FRONT, "piedra")
for lado, cx in (("O", xi + TORRE / 2), ("E", xd - TORRE / 2)):
    piramide(f"SJ_chapitel_{lado}", cx, PROF_TORRE / 2, TORRE + 0.4, ALTO_TORRE,
             ALTO_TORRE + ALTO_CHAPITEL, "pizarra")
# esquinales de piedra (a tizon y soga) en los cuatro cantos frontales de las torres
esq = []
for xs in (xi, xi + TORRE, xd - TORRE, xd):
    for k in range(int(ALTO_TORRE / 0.6)):
        largo = 0.9 if k % 2 == 0 else 0.5
        x0 = xs - 0.45 if xs in (xi, xi + TORRE) and xs == xi else xs - largo / 2
        esq.append((xs - largo / 2, xs + largo / 2, -0.05, 0.25, k * 0.6, k * 0.6 + 0.5))
cajas("SJ_esquinales", esq, "piedra")
# puerta, hornacina superior, ventana y ojo de buey (huecos pintados con cajas oscuras)
cajas("SJ_puerta", [(-1.1, 1.1, -PROF_PORTADA - 0.05, -PROF_PORTADA + 0.1, 0.0, 4.3)], "madera")
cajas("SJ_ventana_coro", [(-0.6, 0.6, -PROF_PORTADA - 0.05, -PROF_PORTADA + 0.1, 9.6, 11.4)], "madera")
cajas("SJ_hornacina_santo", [(-0.4, 0.4, -PROF_PORTADA - 0.05, -PROF_PORTADA + 0.1, 6.3, 7.7)], "mamp")
cajas("SJ_columnas", [(x - 0.25, x + 0.25, -PROF_PORTADA - 0.35, -PROF_PORTADA + 0.05, 0.0, 5.0)
                      for x in (-2.6, -1.9, 1.9, 2.6)], "piedra")
cajas("SJ_vanos_torres", [(cx - 0.4, cx + 0.4, -0.05, 0.1, z, z + 0.9)
                          for cx in (xi + TORRE / 2, xd - TORRE / 2) for z in (8.0, 11.0, 14.0)]
      + [(cx - 0.5, cx + 0.5, -0.05, 0.1, 16.0, 17.8) for cx in (xi + TORRE / 2, xd - TORRE / 2)], "madera")

# --- nave ---------------------------------------------------------------------
cajas("SJ_nave_muros", [(-ANCHO / 2 + TORRE - 0.01, ANCHO / 2 - TORRE + 0.01, PROF_TORRE - 0.02, NAVE_L, 0.0, NAVE_ALTO),
                        (-ANCHO / 2, -ANCHO / 2 + TORRE, PROF_TORRE - 0.02, NAVE_L, 0.0, NAVE_ALTO),
                        (ANCHO / 2 - TORRE, ANCHO / 2, PROF_TORRE - 0.02, NAVE_L, 0.0, NAVE_ALTO)], "cal")
prisma_gable("SJ_nave_tejado", -ANCHO / 2 - 0.3, ANCHO / 2 + 0.3, PROF_TORRE, NAVE_L + 0.3,
             NAVE_ALTO, NAVE_CUMBRERA, "teja")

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


foto("pie_frente", (0, -34, PLAZA + 1.7), (0, 0, 8))
foto("pie_diagonal", (-24, -30, PLAZA + 1.7), (0, 0, 8))
foto("aerea_NE", (45, 40, 45), (0, 12, 4))
foto("aerea_SO", (-38, -50, 30), (0, 8, 4))
bpy.ops.wm.save_as_mainfile(filepath=str(DESTINO), compress=True, relative_remap=False)
print("OK", DESTINO)
