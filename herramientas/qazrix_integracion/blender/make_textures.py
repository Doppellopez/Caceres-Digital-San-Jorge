"""San Jorge, paso 4: texturas generadas por codigo (sin fotografias ni pixeles de terceros).

Todas son teselables. Escala fisica (lado de la imagen): cal 2,5 m; mamposteria 3 m; silleria 3 m;
teja 2 m; granito de la plaza 3 m; madera 2 m. Los colores son aproximados, ajustados a ojo
mirando las fotos de Jorge.

Uso (con el Python de QGIS, desde la raiz del proyecto):
    "C:\\Program Files\\QGIS 3.44.15\\bin\\python-qgis-ltr.bat" Tools\\Art\\san_jorge\\make_textures.py
"""
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.spatial import cKDTree

QAZRIX = Path(__file__).resolve().parents[3]
SALIDA = QAZRIX / "Assets" / "_Qazrix" / "Art" / "Environment" / "SanJorge" / "Textures"
SALIDA.mkdir(parents=True, exist_ok=True)
rng = np.random.default_rng(1229)


def ruido(n, celdas, amplitud=1.0):
    """Ruido de valor suave y teselable, en [-amplitud, amplitud]."""
    g = rng.uniform(-1, 1, (celdas, celdas))
    tres = np.tile(g, (3, 3))
    im = Image.fromarray(tres.astype(np.float32), mode="F").resize((3 * n, 3 * n), Image.BICUBIC)
    return np.asarray(im)[n:2 * n, n:2 * n] * amplitud


def guardar(nombre, rgb):
    Image.fromarray(np.clip(rgb * 255, 0, 255).astype(np.uint8)).save(SALIDA / f"{nombre}.png")


def mezcla(base, variacion):
    return np.clip(base[None, None, :] * (1 + variacion[..., None]), 0, 1)


# --- cal blanca (2,5 m, 512 px) ----------------------------------------------
n = 512
v = ruido(n, 6, 0.04) + ruido(n, 24, 0.025) + ruido(n, 120, 0.012)
manchas = np.clip(ruido(n, 5, 1.0) - 0.45, 0, 1) * 0.06
cal = mezcla(np.array([0.86, 0.84, 0.78]), v - manchas)
guardar("cal_color", cal)

# --- mamposteria: piedras irregulares con mortero (3 m, 1024 px) --------------
n = 1024
pts = rng.uniform(0, 1, (280, 2))
rep = np.concatenate([pts + (dx, dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)])
idx = np.concatenate([np.arange(len(pts))] * 9)
yy, xx = np.mgrid[0:n, 0:n]
q = np.stack([xx.ravel() / n, yy.ravel() / n], 1)
d, i = cKDTree(rep).query(q, k=2)
borde = (d[:, 1] - d[:, 0]).reshape(n, n)
celda = idx[i[:, 0]].reshape(n, n)
paleta = np.array([[0.50, 0.41, 0.31], [0.44, 0.37, 0.29], [0.55, 0.45, 0.33],
                   [0.38, 0.34, 0.30], [0.52, 0.42, 0.30], [0.46, 0.42, 0.37]])
color_piedra = paleta[rng.integers(0, len(paleta), len(pts))] * (1 + rng.uniform(-0.12, 0.12, (len(pts), 1)))
mp = color_piedra[celda]
mp *= (1 + ruido(n, 40, 0.10) + ruido(n, 160, 0.06))[..., None]
mp *= (0.82 + 0.18 * np.clip(borde / 0.03, 0, 1))[..., None]          # bordes sombreados
mortero = np.array([0.30, 0.26, 0.21]) * (1 + ruido(n, 80, 0.15))[..., None]
mp = np.where((borde < 0.009)[..., None], mortero, mp)
guardar("mamposteria_color", mp)

# --- silleria de granito: hiladas de 0,3 m, sillares de 0,4-0,9 m (3 m, 1024 px) -
alto_h = n // 10
sil = np.zeros((n, n, 3))
base = np.array([0.63, 0.55, 0.42])
for h in range(10):
    x = 0
    anchos = []
    resto = n
    while resto > 0:
        w = int(rng.uniform(0.4, 0.9) / 3 * n)
        w = resto if resto - w < 0.3 / 3 * n else w
        anchos.append(w)
        resto -= w
    for w in anchos:
        tono = 1 + rng.uniform(-0.10, 0.10)
        sil[h * alto_h:(h + 1) * alto_h, x:x + w] = base * tono
        sil[h * alto_h:(h + 1) * alto_h, x:x + 3] = (0.30, 0.26, 0.21)        # junta vertical
        x += w
    sil[h * alto_h:h * alto_h + 3, :] = (0.30, 0.26, 0.21)                     # junta horizontal
grano = ruido(n, 50, 0.07) + ruido(n, 200, 0.06) + ruido(n, 8, 0.05)
sil = np.clip(sil * (1 + grano[..., None]), 0, 1)
guardar("silleria_color", sil)

# --- teja arabe: canales y cobijas con solape cada 0,4 m (2 m, 1024 px) -------
n = 1024
x = np.arange(n) / n
perfil = 0.5 + 0.5 * np.cos(2 * np.pi * x * 10)          # 10 canales en 2 m
fila = (np.arange(n)[:, None] / n * 5) % 1.0               # solape cada 0,4 m
sombra = 0.75 + 0.25 * perfil[None, :] - 0.20 * (fila ** 3)
tejas = np.array([0.55, 0.24, 0.15])
variacion = np.repeat(np.repeat(rng.uniform(-0.18, 0.18, (5, 20)), n // 5 + 1, 0), n // 20 + 1, 1)[:n, :n]
tj = mezcla(tejas, variacion + ruido(n, 60, 0.08)) * sombra[..., None]
guardar("teja_color", tj)

# --- granito de la plaza: losas de ~0,9 x 0,6 m (3 m, 1024 px) -----------------
n = 1024
alto_h = int(0.6 / 3 * n)
gr = np.zeros((n, n, 3))
y = 0
fila_i = 0
while y < n:
    h = min(alto_h, n - y)
    x = int(rng.uniform(0, 0.7) / 3 * n)
    xs = []
    while x < n + 400:
        w = int(rng.uniform(0.6, 1.3) / 3 * n)
        xs.append((x, w))
        x += w
    for x0, w in xs:
        tono = 1 + rng.uniform(-0.09, 0.09)
        for xx_ in range(x0, x0 + w):
            gr[y:y + h, xx_ % n] = np.array([0.56, 0.52, 0.46]) * tono
        gr[y:y + h, x0 % n:(x0 % n) + 3] = (0.22, 0.20, 0.17)
    gr[y:y + 3, :] = (0.22, 0.20, 0.17)
    y += h
    fila_i += 1
gr = np.clip(gr * (1 + ruido(n, 60, 0.07) + ruido(n, 200, 0.05))[..., None], 0, 1)
guardar("granito_plaza_color", gr)

# --- madera de la puerta: tablones verticales (2 m, 512 px) -------------------
n = 512
xs_ = np.arange(n)
tab = (xs_ // 64)[None, :].repeat(n, 0)
tono = rng.uniform(0.8, 1.15, 8)[tab]
vetas = 1 + ruido(n, 4, 0.12) * 0 + (ruido(n, 128, 0.12)[:, :1] * np.ones((1, n)))
mad = np.array([0.24, 0.10, 0.07])[None, None, :] * (tono * vetas)[..., None]
mad[:, ::64] = (0.07, 0.03, 0.02)
guardar("madera_color", np.clip(mad, 0, 1))
print("OK", sorted(p.name for p in SALIDA.glob("*.png")))
