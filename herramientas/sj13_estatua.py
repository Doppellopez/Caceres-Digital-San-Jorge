"""Estatuilla de San Jorge con metabolas (paso 13, la usa sj13_plaza_entera.py). Coordenadas en pixeles de la foto de Commons
Estatua_de_San_Jorge_en_Caceres.jpg (Qazrix99, CC BY-SA 4.0) reducida a 900 x 1200 px. No se copian pixeles."""
import math
import bmesh
import bpy
from mathutils import Matrix, Vector

K = 1.1 / 635.0           # m/px: el hueco de la hornacina (1,1 m) mide 635 px en la foto reducida
CX, BASE = 572.0, 880.0   # eje del hueco y cara superior del zocalo en la foto


def construir(escena, origen, mat_bronce, mat_hierro, nombre="SJ_san_jorge_estatuilla"):
    """origen: Vector del punto (eje del hueco, fondo de la estatuilla, cara superior del zocalo).
    w = profundidad hacia el espectador (-Y del modelo), en metros."""
    def P(px, py, w=0.0):
        return origen + Vector(((px - CX) * K, -w, (BASE - py) * K))

    mb = bpy.data.metaballs.new(nombre + "_mb")
    mb.resolution = mb.render_resolution = 0.006
    mb.threshold = 0.6

    def bola(c, r, w=0.0, esc=(1, 1, 1), stiff=2.0):
        e = mb.elements.new(type="ELLIPSOID" if esc != (1, 1, 1) else "BALL")
        e.co = P(*c, w) - origen
        e.radius = r * K * 1.32 + 0.004
        e.stiffness = stiff
        if esc != (1, 1, 1):
            e.size_x, e.size_y, e.size_z = esc
        return e

    def tubo(p0, p1, r0, r1=None, w0=0.0, w1=None):
        r1 = r0 if r1 is None else r1
        w1 = w0 if w1 is None else w1
        A, B = Vector((p0[0], p0[1])), Vector((p1[0], p1[1]))
        n = max(2, int((B - A).length / (min(r0, r1) * 0.45)) + 1)
        for i in range(n):
            t = i / (n - 1)
            c = A.lerp(B, t)
            bola((c.x, c.y), r0 + (r1 - r0) * t, w0 + (w1 - w0) * t)

    # --- caballo encabritado mirando a la izquierda -----------------------------------------------
    tubo((455, 565), (715, 632), 78, 74)                       # tronco
    bola((728, 640), 70)                                        # grupa
    bola((462, 562), 66, 0.0)                                   # pecho
    tubo((470, 525), (452, 410), 52, 38)                        # cuello
    tubo((470, 480), (470, 400), 26, 20, -0.04)                 # crin
    tubo((448, 395), (400, 412), 32, 22)                        # cabeza
    bola((392, 413), 18)                                        # morro
    tubo((470, 372), (478, 350), 9, 6, 0.02)                    # orejas
    tubo((465, 372), (466, 350), 9, 6, -0.03)
    # patas delanteras levantadas
    tubo((440, 590), (345, 600), 24, 18, 0.05)                  # brazo delantero cercano
    tubo((345, 600), (322, 662), 16, 13, 0.05)
    bola((318, 676), 16, 0.05)                                  # casco
    tubo((462, 605), (390, 640), 22, 16, -0.06)                 # la otra
    tubo((390, 640), (362, 700), 14, 12, -0.06)
    bola((356, 712), 14, -0.06)
    # patas traseras apoyadas en el zocalo
    tubo((720, 680), (752, 752), 36, 18, 0.06)                  # muslo y corvejon cercano
    tubo((752, 752), (700, 835), 15, 12, 0.06)
    bola((695, 848), 16, 0.06)
    tubo((690, 685), (668, 765), 32, 16, -0.07)                 # trasera lejana
    tubo((668, 765), (680, 838), 14, 12, -0.07)
    bola((683, 850), 15, -0.07)
    tubo((775, 625), (800, 690), 14, 16)                        # cola
    tubo((800, 690), (790, 745), 16, 12)
    bola((788, 752), 13)
    # --- jinete con armadura, yelmo y capa -------------------------------------------------------
    tubo((572, 560), (578, 445), 44, 50, 0.03)                  # torso
    bola((545, 440), 28, 0.06)                                  # hombrera derecha
    bola((616, 445), 30, 0.02)                                  # hombrera izquierda
    tubo((578, 415), (579, 392), 20, 20, 0.03)                  # cuello
    bola((580, 356), 34, 0.03)                 # cabeza con yelmo
    tubo((575, 330), (608, 370), 20, 14, 0.0)                  # cubrenuca del yelmo
    tubo((545, 440), (528, 360), 18, 14, 0.07)                  # brazo derecho alzado
    tubo((528, 360), (515, 300), 14, 12, 0.08)
    bola((515, 292), 13, 0.09)                                  # mano con la lanza
    tubo((618, 455), (640, 515), 18, 14, 0.02)                  # brazo izquierdo
    tubo((640, 515), (575, 525), 13, 11, 0.06)
    tubo((625, 445), (700, 560), 20, 12, -0.06)                 # capa
    tubo((660, 470), (725, 575), 16, 10, -0.08)
    tubo((565, 585), (548, 648), 32, 24, 0.12)                  # muslo
    tubo((548, 648), (535, 730), 22, 17, 0.13)                  # pierna
    tubo((535, 748), (498, 760), 15, 11, 0.14)                  # pie con la espuela
    tubo((470, 545), (750, 610), 10, 10, 0.07)                  # gualdrapa (borde decorado)
    # --- dragon tendido con la cabeza alzada hacia el caballo ------------------------------------
    tubo((370, 838), (610, 842), 36, 28, 0.0)                   # cuerpo
    tubo((440, 812), (610, 818), 22, 14, -0.03)                 # ala plegada
    tubo((610, 845), (690, 862), 20, 9, 0.02)                   # cola
    tubo((355, 840), (302, 790), 30, 26, 0.04)                  # cuello
    tubo((302, 790), (318, 745), 26, 20, 0.04)                  # cabeza
    tubo((318, 742), (350, 710), 12, 7, 0.05)                   # mandibula superior abierta
    tubo((318, 760), (362, 742), 10, 6, 0.06)                   # mandibula inferior
    bola((272, 800), 14, 0.02)                                  # cresta
    tubo((420, 860), (470, 868), 10, 8, 0.08)                   # garras
    obj_mb = bpy.data.objects.new(nombre + "_mb", mb)
    escena.collection.objects.link(obj_mb)
    obj_mb.location = origen
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(obj_mb.evaluated_get(dg))
    me.name = nombre
    bpy.data.objects.remove(obj_mb)
    bpy.data.metaballs.remove(mb)
    me.materials.append(mat_bronce)
    for pol in me.polygons:
        pol.use_smooth = True
    est = bpy.data.objects.new(nombre, me)
    escena.collection.objects.link(est)
    est.location = origen
    # lanza y riendas
    b = bmesh.new()
    A, B = P(522, 238, 0.10), P(350, 718, 0.10)
    d = B - A
    rot = Vector((0, 0, 1)).rotation_difference(d.normalized()).to_matrix().to_4x4()
    bmesh.ops.create_cone(b, cap_ends=True, cap_tris=False, segments=12, radius1=0.008, radius2=0.008,
                          depth=d.length, matrix=Matrix.Translation((A + B) / 2) @ rot)
    pt = B + d.normalized() * 0.05
    bmesh.ops.create_cone(b, cap_ends=True, cap_tris=False, segments=12, radius1=0.016, radius2=0.0,
                          depth=0.1, matrix=Matrix.Translation(pt) @ rot)
    for p0, p1 in (((572, 528, 0.07), (420, 405, 0.03)),):
        A2, B2 = P(*p0), P(*p1)
        d2 = B2 - A2
        bmesh.ops.create_cone(b, cap_ends=True, cap_tris=False, segments=8, radius1=0.004, radius2=0.004,
                              depth=d2.length, matrix=Matrix.Translation((A2 + B2) / 2)
                              @ Vector((0, 0, 1)).rotation_difference(d2.normalized()).to_matrix().to_4x4())
    me2 = bpy.data.meshes.new(nombre + "_lanza")
    b.to_mesh(me2)
    b.free()
    me2.materials.append(mat_bronce)
    o2 = bpy.data.objects.new(nombre + "_lanza", me2)
    escena.collection.objects.link(o2)
    return est, o2


def material_patina(nombre="SJ_bronce_patina"):
    """Bronce oscuro con manchas de verdete (ruido procedural; colores a ojo sobre la foto)."""
    m = bpy.data.materials.new(nombre)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    ruido = nt.nodes.new("ShaderNodeTexNoise")
    ruido.inputs["Scale"].default_value = 18.0
    ruido.inputs["Detail"].default_value = 6.0
    rampa = nt.nodes.new("ShaderNodeValToRGB")
    rampa.color_ramp.elements[0].position = 0.55
    rampa.color_ramp.elements[0].color = (0.10, 0.11, 0.09, 1)
    rampa.color_ramp.elements[1].position = 0.85
    rampa.color_ramp.elements[1].color = (0.16, 0.27, 0.21, 1)
    nt.links.new(ruido.outputs["Fac"], rampa.inputs["Fac"])
    nt.links.new(rampa.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = 0.55
    bsdf.inputs["Roughness"].default_value = 0.45
    return m
