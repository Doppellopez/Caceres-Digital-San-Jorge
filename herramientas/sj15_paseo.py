"""San Jorge, paso 15: vídeo recorriendo a pie la plaza (cámara a 1,65 m del suelo, paso tranquilo).

Abre blender/san_jorge_entera.blend, mueve la cámara por un recorrido a pie y renderiza fotogramas JPEG en
renders/video_paseo/. Se montan con ffmpeg (ver el CHANGELOG). Ejes del modelo: -Y = NNE, +X = ONO.
Recorrido: entra por el norte mirando a la iglesia, cruza hacia los bancos y la casa-torre, se da la vuelta y
acaba al pie de la escalinata mirando a la estatuilla de San Jorge.
Uso (desde la raíz del proyecto):
    blender -b --factory-startup -P herramientas/sj15_paseo.py
Variables de entorno: SJ_FPS (10), SJ_ANCHO (1280), SJ_ALTO (720), SJ_MUESTRAS (5), SJ_VEL (1,6 m/s).
"""
import math
import os
from pathlib import Path

import bpy
from mathutils import Vector

RAIZ = Path(__file__).resolve().parents[1]
SALIDA = RAIZ / "renders" / "video_paseo"
SALIDA.mkdir(parents=True, exist_ok=True)
FPS = int(os.environ.get("SJ_FPS", 10))
VEL = float(os.environ.get("SJ_VEL", 1.6))
OJO = 1.65

bpy.ops.wm.open_mainfile(filepath=str(RAIZ / "blender" / "san_jorge_entera.blend"))
esc = bpy.context.scene
raiz = bpy.data.objects["SJ_iglesia_San_Francisco_Javier"]
PLAZA, MURO_Y = -6.73, -9.0
RELLANO = PLAZA + 2.4

# (punto de paso en el suelo de la plaza, punto al que se mira); coordenadas del modelo
RUTA = [
    ((-1.0, -36.5), (0.0, 0.0, 8.0)),               # entra por el norte mirando a la iglesia
    ((-3.0, -26.0), (0.0, 0.0, 6.0)),
    ((3.0, -22.0), (10.0, -26.0, PLAZA + 1.5)),     # gira hacia los bancos
    ((5.0, -30.0), (8.0, -44.0, PLAZA + 7.0)),      # camina junto a los bancos mirando a la casa-torre
    ((3.0, -36.0), (8.0, -44.0, PLAZA + 10.0)),
    ((-2.0, -32.0), (0.0, MURO_Y, RELLANO + 2.0)),  # se da la vuelta hacia la escalinata
    ((0.0, -17.5), (0.0, MURO_Y, RELLANO + 1.15)),  # al pie de la escalinata, mirando a San Jorge
]


def catmull(p0, p1, p2, p3, t):
    t2, t3 = t * t, t * t * t
    return 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3)


pts = [Vector((x, y, PLAZA + OJO)) for (x, y), _ in RUTA]
mir = [Vector(m) for _, m in RUTA]
# muestreo fino de la curva para repartir los fotogramas a velocidad constante
fino = []
for i in range(len(pts) - 1):
    p0, p3 = pts[max(i - 1, 0)], pts[min(i + 2, len(pts) - 1)]
    m0, m3 = mir[max(i - 1, 0)], mir[min(i + 2, len(mir) - 1)]
    for k in range(60):
        t = k / 60
        fino.append((catmull(p0, pts[i], pts[i + 1], p3, t), catmull(m0, mir[i], mir[i + 1], m3, t)))
fino.append((pts[-1], mir[-1]))
acum = [0.0]
for a, b in zip(fino[:-1], fino[1:]):
    acum.append(acum[-1] + (b[0] - a[0]).length)
LARGO = acum[-1]
N = int(LARGO / VEL * FPS)
print("RECORRIDO m", round(LARGO, 1), "fotogramas", N, "segundos", round(N / FPS, 1))


def en(s):
    """Posicion y mirada a la distancia s del recorrido (interpolacion lineal entre muestras)."""
    j = max(i for i in range(len(acum)) if acum[i] <= s) if s < LARGO else len(acum) - 2
    j = min(j, len(acum) - 2)
    f = (s - acum[j]) / max(acum[j + 1] - acum[j], 1e-9)
    return fino[j][0].lerp(fino[j + 1][0], f), fino[j][1].lerp(fino[j + 1][1], f)


cam_d = bpy.data.cameras.new("CAM_paseo")
cam_d.lens = 26
cam = bpy.data.objects.new("CAM_paseo", cam_d)
esc.collection.objects.link(cam)
esc.camera = cam
esc.render.engine = "CYCLES"
esc.cycles.device = "CPU"
esc.cycles.samples = int(os.environ.get("SJ_MUESTRAS", 5))
esc.cycles.use_denoising = True
esc.render.use_persistent_data = True
esc.render.resolution_x = int(os.environ.get("SJ_ANCHO", 1280))
esc.render.resolution_y = int(os.environ.get("SJ_ALTO", 720))
esc.render.resolution_percentage = 100
esc.render.image_settings.file_format = "JPEG"
esc.render.image_settings.quality = 92
for k in range(N + 1):
    u = k / N
    s = LARGO * (u * u * (3 - 2 * u) * 0.25 + u * 0.75)        # arranca y se para suave
    p, m = en(s)
    p = p + Vector((0, 0, 0.025 * math.sin(s / 0.75 * math.pi)))   # leve balanceo del paso (~0,75 m)
    pos, mira = raiz.matrix_world @ p, raiz.matrix_world @ m
    cam.location = pos
    cam.rotation_euler = (mira - pos).to_track_quat("-Z", "Y").to_euler()
    destino = SALIDA / f"f{k:04d}.jpg"
    if destino.exists():
        continue
    esc.render.filepath = str(destino)
    bpy.ops.render.render(write_still=True)
    print("FOTOGRAMA", k, "de", N, flush=True)
print("OK", SALIDA)
