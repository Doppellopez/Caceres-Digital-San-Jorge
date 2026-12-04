"""San Jorge, paso 1: iglesia candidata aislada (volumetria LiDAR) sobre el relieve de la plaza.

PROVISIONAL. La iglesia de San Francisco Javier (plaza de San Jorge) no esta identificada con
certeza en el LiDAR: el candidato es el cuerpo alargado que contiene SEMILLA (E, N ETRS89 UTM29).
Se segmenta por continuidad de cota (salto <= SALTO) dentro de CAJA y se descartan los vecinos.
Cubierta y muros salen del LiDAR PNOA 2018 (clase 6) sin fachadas; terreno del MDT02.
Sin fotos: sin vanos, portada ni escalinata.

Requiere datos/locales/casco_lidar.npz. Guarda blender/san_jorge.blend y renders en renders/san_jorge/.
Uso (desde la raiz del proyecto):
    blender -b --factory-startup -P herramientas/sj01_iglesia_lidar.py
"""
import json
import math
from collections import deque
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

RAIZ = Path(__file__).resolve().parents[1]
DATOS = RAIZ / "datos" / "locales" / "casco_lidar.npz"
DESTINO = RAIZ / "blender" / "san_jorge.blend"
SALIDA = RAIZ / "renders" / "san_jorge"
ORIGEN_E, ORIGEN_N = 726189.9868201963, 4372743.045037453   # el mismo origen que Santa Maria
SEMILLA = (726241.0, 4372669.0)
CAJA = (726208.0, 726274.0, 4372650.0, 4372688.0)           # E min, E max, N min, N max
SALTO = 1.2
TERRENO = (726170.0, 726330.0, 4372590.0, 4372750.0)         # recorte de relieve de la plaza

d = np.load(DATOS)
cubierta, suelo = d["cubierta"].astype(float), d["suelo"].astype(float)
e0, n0, ancho, alto = d["ventana"]
celda, celda_s = d["celdas"]
filas, cols = cubierta.shape
x0, y1 = e0 - ORIGEN_E, n0 + alto - ORIGEN_N                # esquina NO en coordenadas locales


def celda_de(e, n):
    return int((n0 + alto - n) / celda), int((e - e0) / celda)


# --- segmentacion del candidato ----------------------------------------------
i0, j0 = celda_de(*SEMILLA)
ia, ja = celda_de(CAJA[0], CAJA[3])
ib, jb = celda_de(CAJA[1], CAJA[2])
assert not np.isnan(cubierta[i0, j0]), "la semilla no cae sobre un tejado"
hay = np.zeros(cubierta.shape, bool)
cola = deque([(i0, j0)])
hay[i0, j0] = True
while cola:
    i, j = cola.popleft()
    for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        a, b = i + di, j + dj
        if (ja <= b <= jb and ia <= a <= ib and not hay[a, b] and not np.isnan(cubierta[a, b])
                and abs(cubierta[a, b] - cubierta[i, j]) <= SALTO):
            hay[a, b] = True
            cola.append((a, b))
ii, jj = np.nonzero(hay)
informe = {
    "semilla_epsg25829": SEMILLA, "caja": CAJA, "celdas": int(hay.sum()),
    "area_m2": float(hay.sum() * celda * celda),
    "E": [float(e0 + jj.min() * celda), float(e0 + (jj.max() + 1) * celda)],
    "N": [float(n0 + alto - (ii.max() + 1) * celda), float(n0 + alto - ii.min() * celda)],
    "cota_cubierta_m_sobre_440": [round(float(np.nanmin(cubierta[hay])), 2),
                                  round(float(np.nanmax(cubierta[hay])), 2)],
    "toca_el_borde_de_la_caja": bool(ii.min() == ia or ii.max() == ib or jj.min() == ja or jj.max() == jb),
}


def cota_suelo(x, y):
    f = np.clip((y1 - y) / celda_s, 0, suelo.shape[0] - 1.000001)
    c = np.clip((x - x0) / celda_s, 0, suelo.shape[1] - 1.000001)
    i, j = int(f), int(c)
    u, v = c - j, f - i
    return float((suelo[i, j] * (1 - u) + suelo[i, j + 1] * u) * (1 - v)
                 + (suelo[i + 1, j] * (1 - u) + suelo[i + 1, j + 1] * u) * v)


bpy.ops.wm.read_factory_settings(use_empty=True)
escena = bpy.context.scene


def material(nombre, rgb, rugosidad=0.92):
    m = bpy.data.materials.new(nombre)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1.0)
    b.inputs["Roughness"].default_value = rugosidad
    return m


mat_cub = material("SJ_cubierta_LiDAR", (0.42, 0.20, 0.14))
mat_muro = material("SJ_muro_LiDAR", (0.62, 0.55, 0.43))
mat_suelo = material("SJ_suelo_MDT", (0.38, 0.35, 0.30))


def crear(nombre, verts, caras, mats, indices):
    me = bpy.data.meshes.new(nombre)
    me.from_pydata(verts, [], caras)
    for m in mats:
        me.materials.append(m)
    me.polygons.foreach_set("material_index", np.array(indices, np.int32))
    me.update()
    o = bpy.data.objects.new(nombre, me)
    escena.collection.objects.link(o)
    return o


# --- terreno de la plaza (MDT02, malla cada 2 m) ------------------------------
nf, nc = suelo.shape
tj0, tj1 = int((TERRENO[0] - e0) / celda_s), int((TERRENO[1] - e0) / celda_s)
ti0, ti1 = int((n0 + alto - TERRENO[3]) / celda_s), int((n0 + alto - TERRENO[2]) / celda_s)
verts, caras = [], []
for i in range(ti0, ti1 + 1):
    for j in range(tj0, tj1 + 1):
        verts.append((x0 + j * celda_s, y1 - i * celda_s, float(suelo[i, j])))
ncol = tj1 - tj0 + 1
for i in range(ti1 - ti0):
    for j in range(tj1 - tj0):
        a = i * ncol + j
        caras.append((a, a + ncol, a + ncol + 1, a + 1))
crear("SJ_terreno_MDT02", verts, caras, [mat_suelo], [0] * len(caras))

# --- iglesia: cubierta por celda y muros hasta el suelo -----------------------
verts, caras, indices = [], [], []
esquina, bases = {}, {}


def vertice(p):
    verts.append(p)
    return len(verts) - 1


for ci in range(filas + 1):
    for cj in range(cols + 1):
        vec = [(float(cubierta[i, j]), i, j) for i in (ci - 1, ci) for j in (cj - 1, cj)
               if 0 <= i < filas and 0 <= j < cols and hay[i, j]]
        if not vec:
            continue
        vec.sort()
        grupos = [[vec[0]]]
        for v in vec[1:]:
            if v[0] - grupos[-1][-1][0] > SALTO:
                grupos.append([])
            grupos[-1].append(v)
        for g in grupos:
            n = vertice((x0 + cj * celda, y1 - ci * celda, sum(v[0] for v in g) / len(g)))
            for _, i, j in g:
                esquina[i, j, ci, cj] = n


def base(ci, cj):
    if (ci, cj) not in bases:
        x, y = x0 + cj * celda, y1 - ci * celda
        bases[ci, cj] = vertice((x, y, cota_suelo(x, y) - 0.4))
    return bases[ci, cj]


def muro(a, b, c, e):
    cara = []
    for v in (a, b, c, e):
        if v not in cara:
            cara.append(v)
    if len(cara) > 2:
        caras.append(tuple(cara))
        indices.append(1)


for i, j in zip(*np.nonzero(hay)):
    i, j = int(i), int(j)
    nw, sw = esquina[i, j, i, j], esquina[i, j, i + 1, j]
    se, ne = esquina[i, j, i + 1, j + 1], esquina[i, j, i, j + 1]
    caras.append((nw, sw, se, ne))
    indices.append(0)
    for (vi, vj), p, q in (((i, j - 1), (i, j), (i + 1, j)), ((i + 1, j), (i + 1, j), (i + 1, j + 1)),
                           ((i, j + 1), (i + 1, j + 1), (i, j + 1)), ((i - 1, j), (i, j + 1), (i, j))):
        a, b = esquina[i, j, p[0], p[1]], esquina[i, j, q[0], q[1]]
        if 0 <= vi < filas and 0 <= vj < cols and hay[vi, vj]:
            c, e = esquina[vi, vj, p[0], p[1]], esquina[vi, vj, q[0], q[1]]
            if verts[a][2] + verts[b][2] > verts[c][2] + verts[e][2]:
                muro(a, c, e, b)
        else:
            muro(a, base(*p), base(*q), b)
iglesia = crear("SJ_iglesia_LiDAR", verts, caras, [mat_cub, mat_muro], indices)
informe["triangulos_aprox"] = len(caras) * 2

# --- escena -------------------------------------------------------------------
centro = Vector((SEMILLA[0] - ORIGEN_E, SEMILLA[1] - ORIGEN_N, 0.0))
centro.z = cota_suelo(centro.x, centro.y)
escena.render.engine = "CYCLES"
escena.cycles.device = "CPU"
escena.cycles.samples = 24
escena.render.resolution_x, escena.render.resolution_y = 1600, 1000
sol_d = bpy.data.lights.new("Sol_SJ", "SUN")
sol_d.energy = 3.5
sol = bpy.data.objects.new("Sol_SJ", sol_d)
sol.rotation_euler = (math.radians(50), 0, math.radians(-35))
escena.collection.objects.link(sol)
mundo = bpy.data.worlds.new("Cielo_SJ")
mundo.use_nodes = True
mundo.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.68, 0.85, 1)
mundo.node_tree.nodes["Background"].inputs[1].default_value = 1.0
escena.world = mundo
cd = bpy.data.cameras.new("CAM_SJ")
cam = bpy.data.objects.new("CAM_SJ", cd)
escena.collection.objects.link(cam)
escena.camera = cam


def mirar(desde, hacia):
    cam.location = desde
    cam.rotation_euler = (hacia - desde).to_track_quat("-Z", "Y").to_euler()


SALIDA.mkdir(parents=True, exist_ok=True)
vistas = {
    "aerea_SO": centro + Vector((-45, -55, 55)),
    "aerea_NE": centro + Vector((45, 55, 55)),
    "aerea_SE": centro + Vector((55, -45, 55)),
}
cd.lens = 28
for nombre, p in vistas.items():
    mirar(p, centro + Vector((0, 0, 8)))
    escena.render.filepath = str(SALIDA / f"{nombre}.png")
    bpy.ops.render.render(write_still=True)
cd.type, cd.ortho_scale, cd.clip_end = "ORTHO", 110.0, 1000.0
cam.location, cam.rotation_euler = centro + Vector((0, 0, 200)), (0, 0, 0)
escena.render.resolution_x, escena.render.resolution_y = 1200, 1200
escena.render.filepath = str(SALIDA / "cenital.png")
bpy.ops.render.render(write_still=True)

bpy.ops.wm.save_as_mainfile(filepath=str(DESTINO), compress=True, relative_remap=False)
(SALIDA / "informe.json").write_text(json.dumps(informe, indent=2), encoding="utf-8")
print("INFORME", json.dumps(informe))
