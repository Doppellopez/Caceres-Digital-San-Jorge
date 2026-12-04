"""San Jorge, paso 14: vídeo de vuelo desde la pared norte (a unos 20 m de altura) hasta delante de la estatuilla.

Abre blender/san_jorge_entera.blend, anima una cámara y renderiza fotogramas JPEG en renders/video_san_jorge/.
Luego se montan con ffmpeg (ver el final del CHANGELOG). Norte = -Y del modelo (el eje -Y apunta al NNE).
Uso (desde la raíz del proyecto):
    blender -b --factory-startup -P herramientas/sj14_video.py
Opciones por variables de entorno: SJ_FPS (12), SJ_SEG (10), SJ_ANCHO (1280), SJ_ALTO (720), SJ_MUESTRAS (6).
"""
import math
import os
from pathlib import Path

import bpy
from mathutils import Vector

RAIZ = Path(__file__).resolve().parents[1]
SALIDA = RAIZ / "renders" / "video_san_jorge"
SALIDA.mkdir(parents=True, exist_ok=True)
FPS = int(os.environ.get("SJ_FPS", 12))
SEG = float(os.environ.get("SJ_SEG", 10))
N = int(FPS * SEG)

bpy.ops.wm.open_mainfile(filepath=str(RAIZ / "blender" / "san_jorge_entera.blend"))
esc = bpy.context.scene
raiz = bpy.data.objects["SJ_iglesia_San_Francisco_Javier"]
PLAZA, MURO_Y = -6.73, -9.0                  # cotas del paso 10 (plaza al pie de la escalera y plano del muro)
RELLANO = PLAZA + 2.4


def mundo(p):
    return raiz.matrix_world @ Vector(p)


# trayectoria en coordenadas del modelo: bezier cubica de la pared norte a la hornacina
P0 = Vector((0.0, -42.0, PLAZA + 20.0))      # sobre la pared norte, a ~20 m del suelo de la plaza
P1 = Vector((1.0, -34.0, PLAZA + 17.0))
P2 = Vector((2.5, -18.0, RELLANO + 3.0))
P3 = Vector((0.3, MURO_Y - 2.8, RELLANO + 1.3))   # delante de la estatuilla
M0 = Vector((0.0, 0.0, 6.0))                 # al principio mira a la iglesia
M1 = Vector((0.0, MURO_Y, RELLANO + 1.15))   # al final, al centro de la estatuilla


def bezier(t):
    u = 1 - t
    return u ** 3 * P0 + 3 * u * u * t * P1 + 3 * u * t * t * P2 + t ** 3 * P3


def suave(t):
    return t * t * (3 - 2 * t)


cam_d = bpy.data.cameras.new("CAM_video")
cam = bpy.data.objects.new("CAM_video", cam_d)
esc.collection.objects.link(cam)
esc.camera = cam
esc.render.engine = "CYCLES"
esc.cycles.device = "CPU"
esc.cycles.samples = int(os.environ.get("SJ_MUESTRAS", 6))
esc.cycles.use_denoising = True
esc.render.use_persistent_data = True
esc.render.resolution_x = int(os.environ.get("SJ_ANCHO", 1280))
esc.render.resolution_y = int(os.environ.get("SJ_ALTO", 720))
esc.render.resolution_percentage = 100
esc.render.image_settings.file_format = "JPEG"
esc.render.image_settings.quality = 92
for k in range(N + 1):
    t = suave(k / N)
    pos = mundo(bezier(t))
    mira = mundo(M0.lerp(M1, suave(min(1.0, t * 1.15))))
    cam.location = pos
    cam.rotation_euler = (mira - pos).to_track_quat("-Z", "Y").to_euler()
    cam_d.lens = 24 + 16 * t                 # de gran angular a 40 mm al llegar
    destino = SALIDA / f"f{k:04d}.jpg"
    if destino.exists():
        continue                             # permite reanudar
    esc.render.filepath = str(destino)
    bpy.ops.render.render(write_still=True)
    print("FOTOGRAMA", k, "de", N, flush=True)
print("OK", SALIDA)
