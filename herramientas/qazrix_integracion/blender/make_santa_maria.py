"""Concatedral de Santa Maria (Caceres) para Qazrix: FBX, texturas, materiales y planta para despejar el solar.

Abre la maqueta maestra de Design/Caceres_Digital_Santa_Maria (blender/santa_maria.blend, intervenciones 1 a 30; NO la
guarda) y exporta solo la iglesia (objetos visibles que empiezan por «Concatedral»; sin los edificios vecinos ni el
terreno de la maqueta, que en Qazrix ya existen). Escribe:
  Assets/_Qazrix/Art/Environment/SantaMaria/SantaMaria.fbx          iglesia en su sistema local (origen de la maqueta)
  Assets/_Qazrix/Art/Environment/SantaMaria/Textures/*.png          texturas de los materiales
  Assets/_Qazrix/Art/Environment/SantaMaria/materiales.json         materiales (color, rugosidad, texturas, repeticion)
  Assets/_Qazrix/Data/Zones/Z01/z01_santa_maria.json                colocacion en Z01 y contorno que despeja el solar
Sistema de la maqueta: X este, Y norte, Z arriba; origen E 726189,987 N 4372743,045 (ETRS89 UTM 29N), cota 440 m, igual
que la referencia vertical de Z01; en Z01 el origen cae en (95,987; 0; 11,045). Como en la exportacion probada
(h4_exportar_unity.py) se gira media vuelta en Z solo en la copia exportada y se vuelven hacia arriba las cubiertas v0.3
que miran hacia abajo. Los materiales por color de vertice de v0.3 se sustituyen por tres colores planos provisionales.

PROVISIONAL: intervenciones 7 a 30 sin revisar por Jorge; teja y sillería generadas por codigo o con grano de fotos propias;
fachadas sin foto (SE, cabecera, NE) con detalle inventado o estimado (ver Design/.../CHANGELOG.md).

Uso (desde la raiz de Qazrix):
    "C:\\Program Files\\Blender Foundation\\Blender 5.2\\blender.exe" -b --factory-startup -P Tools/Art/santa_maria/make_santa_maria.py
"""
import json
import math
import shutil
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

QAZRIX = Path(__file__).resolve().parents[3]
DISENO = QAZRIX / "Design" / "Caceres_Digital_Santa_Maria"
BLEND = DISENO / "blender" / "santa_maria.blend"
ARTE = QAZRIX / "Assets" / "_Qazrix" / "Art" / "Environment" / "SantaMaria"
DATOS_ZONA = QAZRIX / "Assets" / "_Qazrix" / "Data" / "Zones" / "Z01"
ORIGEN_E, ORIGEN_N = 726189.9868201963, 4372743.045037453
Z01_OESTE_E, Z01_NORTE_N, Z01_X_OESTE, Z01_Z_NORTE = 726000.0, 4372996.0, -94.0, 264.0
CUBIERTAS_V03 = ("Concatedral_nave", "Concatedral_ala_norte", "Concatedral_ala_sur", "Concatedral_abside")

bpy.ops.wm.open_mainfile(filepath=str(BLEND))
escena = bpy.context.scene
ARTE.mkdir(parents=True, exist_ok=True)
(ARTE / "Textures").mkdir(exist_ok=True)

mallas = [o for o in escena.objects if o.type == "MESH" and not o.hide_render and o.name.startswith("Concatedral")]
ocultos = sorted(o.name for o in escena.objects if o.type == "MESH" and o.hide_render and o.name.startswith("Concatedral"))
assert mallas, "no hay piezas de la concatedral"

# cubiertas v0.3 con la cara hacia abajo: Unity no las dibujaria desde arriba
volteadas = {}
for nombre in CUBIERTAS_V03:
    o = bpy.data.objects.get(nombre)
    if o is None or o not in mallas:
        continue
    normal_m = o.matrix_world.to_3x3().inverted_safe().transposed()
    abajo = [p for p in o.data.polygons if (normal_m @ p.normal).z < -1e-6]
    for p in abajo:
        p.flip()
    o.data.update()
    volteadas[nombre] = len(abajo)

# ranuras de material sin caras: Unity no las importa
for o in mallas:
    usadas = {p.material_index for p in o.data.polygons}
    for i in reversed(range(len(o.data.materials))):
        if i not in usadas:
            o.data.materials.pop(index=i)


def categoria(o, material):
    if material and not material.name.startswith("DefaultMaterial"):
        return None
    if any(c in o.name for c in ("cubierta", "nave", "ala_", "abside")):
        return "Provisional_cubierta"
    return "Provisional_fachada_v03"


sumas = {}
for o in mallas:
    cats = {categoria(o, m) for m in (o.data.materials or [None])} - {None}
    for cat in cats if o.data.color_attributes else ():
        capa = o.data.color_attributes[0]
        total = sumas.setdefault(cat, [Vector((0, 0, 0)), 0])
        for d in capa.data:
            total[0] += Vector(d.color[:3])
            total[1] += 1
planos = {}
for cat, (suma, n) in sumas.items():
    color = suma / n
    m = bpy.data.materials.new(cat)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1.0)
    b.inputs["Roughness"].default_value = 0.9
    planos[cat] = m
for o in mallas:
    if not o.data.materials:
        o.data.materials.append(None)
    for i, m in enumerate(o.data.materials):
        cat = categoria(o, m)
        if cat:
            o.data.materials[i] = planos[cat]

# texturas y manifiesto de materiales
for antigua in (ARTE / "Textures").glob("*.png"):
    antigua.unlink()
materiales = {}
for m in (m for o in mallas for m in o.data.materials):
    if m is None or m.name in materiales:
        continue
    b = m.node_tree.nodes["Principled BSDF"]
    datos = {"nombre": m.name,
             "color": [round(float(x), 5) for x in b.inputs["Base Color"].default_value[:3]],
             "rugosidad": round(b.inputs["Roughness"].default_value, 3),
             "metalico": round(b.inputs["Metallic"].default_value, 3),
             "texturaColor": "", "texturaNormal": "", "sinRepetir": False}
    for nodo in m.node_tree.nodes:
        if nodo.type == "TEX_IMAGE" and nodo.image is not None:
            origen = Path(bpy.path.abspath(nodo.image.filepath))
            shutil.copy2(origen, ARTE / "Textures" / origen.name)
            if "normal" in origen.name:
                datos["texturaNormal"] = origen.name
            else:
                datos["texturaColor"] = origen.name
            datos["sinRepetir"] = nodo.extension == "EXTEND"
    materiales[m.name] = datos
(ARTE / "materiales.json").write_text(json.dumps({"materiales": [materiales[k] for k in sorted(materiales)]},
                                                  ensure_ascii=False, indent=1), encoding="utf-8")

# planta: casco convexo de la iglesia en el sistema de la maqueta (antes de girar), con 0,5 m de margen
puntos = []
for o in mallas:
    for v in o.data.vertices:
        w = o.matrix_world @ v.co
        puntos.append((w.x, w.y))
puntos = sorted(set((round(x, 2), round(y, 2)) for x, y in puntos))


def cruz(o, a, b):
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


bajo, alto = [], []
for p in puntos:
    while len(bajo) >= 2 and cruz(bajo[-2], bajo[-1], p) <= 0:
        bajo.pop()
    bajo.append(p)
for p in reversed(puntos):
    while len(alto) >= 2 and cruz(alto[-2], alto[-1], p) <= 0:
        alto.pop()
    alto.append(p)
casco = bajo[:-1] + alto[:-1]
cx = sum(p[0] for p in casco) / len(casco)
cy = sum(p[1] for p in casco) / len(casco)
margen = []
for x, y in casco:
    d = math.hypot(x - cx, y - cy)
    margen.append((x + (x - cx) / d * 0.5, y + (y - cy) / d * 0.5))

# exportacion: media vuelta en Z solo en la copia en memoria (Unity deshace los ejes declarados en el FBX)
bpy.ops.object.select_all(action="DESELECT")
for o in mallas:
    o.hide_set(False)
    o.select_set(True)
bpy.context.view_layer.objects.active = mallas[0]
media_vuelta = Matrix.Rotation(math.pi, 4, "Z")
for o in mallas:
    o.matrix_world = media_vuelta @ o.matrix_world
bpy.ops.object.make_single_user(type="SELECTED_OBJECTS", object=True, obdata=True)   # las gargolas comparten malla
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
bpy.ops.export_scene.fbx(
    filepath=str(ARTE / "SantaMaria.fbx"), use_selection=True, object_types={"MESH"},
    apply_unit_scale=True, apply_scale_options="FBX_SCALE_UNITS", global_scale=1.0,
    axis_forward="-Z", axis_up="Y", use_space_transform=True, bake_space_transform=True,
    mesh_smooth_type="FACE", use_tspace=False, path_mode="STRIP", embed_textures=False,
    add_leaf_bones=False, bake_anim=False, use_custom_props=False)

datos = {
    "descripcion": "Concatedral de Santa Maria: colocacion en Z01 y contorno que despeja el solar (make_santa_maria.py)",
    "localX": round(ORIGEN_E - Z01_OESTE_E + Z01_X_OESTE, 3), "localZ": round(ORIGEN_N - Z01_NORTE_N + Z01_Z_NORTE, 3),
    "baseY": 0.0, "yawDegrees": 0.0,
    "polygons": [{"name": "planta_concatedral", "points": [round(c, 3) for p in margen for c in p]}],
}
(DATOS_ZONA / "z01_santa_maria.json").write_text(json.dumps(datos, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
tri = sum(len(p.vertices) - 2 for o in mallas for p in o.data.polygons)
print("OK FBX", ARTE / "SantaMaria.fbx", "mallas", len(mallas), "triangulos", tri, "ocultos", len(ocultos),
      "materiales", len(materiales), "volteadas", volteadas, "planta", len(margen), "vertices")
